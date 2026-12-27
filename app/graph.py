import json, os, re, logging
from pathlib import Path
from typing import TypedDict, Any
from langgraph.graph import StateGraph, START, END
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from . import events
from .db import Session, FAQ, Message, Ticket, Conversation, Order, Audit, TicketEvent, uid, now

log = logging.getLogger("support")
DEPARTMENTS = ["technical_support","billing_payments","delivery_logistics","returns_refunds","account_management"]
RULES = [  # first match wins; the LLM's choice is used only when none match
    (r"charged|payment|deducted|billing", "billing_payments"),
    (r"refund|return|broken|damaged|defective|wrong item|warranty", "returns_refunds"),
    (r"deliver|track|package|shipping", "delivery_logistics"),
    (r"password|log ?in|account|2fa|two.factor|subscription", "account_management"),
    (r"error|crash|bug|website|app ", "technical_support")]
STOP = set("i a an the my is it to of do how can you for and on in me not have has was what are with".split())
BANNED = re.compile(r"(has|have) been (refunded|issued|processed|cancell?ed|shipped|reset|changed)|we(?:'|’)?ve (refunded|issued|processed|cancell?ed|shipped)|refund\w*.{0,20}immediately|refund will be issued|will be refunded|(will|we’ll|we'll|and) issue (you )?(a |the |your )?(full )?refund", re.I)

class State(TypedDict, total=False):
    customer_message: str; customer_id: str; conversation_id: str
    triage_result: dict; faq_matches: list; retrieved_context: Any
    resolution_result: str; ticket_data: dict; generated_response: str
    qa_result: str; qa_reason: str; retry_count: int; execution_status: str; verified: bool

def prompt(name):
    return (Path(__file__).parent / "prompts" / f"{name}.txt").read_text(encoding="utf-8").strip()

def ticket_messages(db, t):
    """Only the messages that belong to this ticket, not the whole chat."""
    rows = list(db.scalars(select(Message).where(Message.conversation_id == t.conversation_id).order_by(Message.created_at)))
    linked = set(db.scalars(select(TicketEvent.body).where(TicketEvent.ticket_id == t.id, TicketEvent.kind == "msg")))
    for i, m in enumerate(rows):  # tickets made before linking: the reply that quoted the ID, and its question
        if m.role == "support" and t.id in m.body: linked |= {m.id, rows[max(i - 1, 0)].id}
    return [m for m in rows if m.id in linked] or rows

def llm(system: str, user: str) -> str:
    from langchain_groq import ChatGroq
    model = ChatGroq(model=os.getenv("GROQ_MODEL", "openai/gpt-oss-120b"), temperature=0, timeout=20, max_retries=1)
    return model.invoke([("system", system), ("human", user)]).content

words = lambda t: set(re.findall(r"[a-z0-9]+", t.lower())) - STOP

def earlier(cid):
    with Session() as db:
        rows = db.scalars(select(Message.body).where(Message.conversation_id == cid, Message.role == "customer")
                          .order_by(Message.created_at.desc()).limit(3)).all()
    return [f"Earlier: {b}" for b in reversed(rows)]

def triage(s):
    system = prompt("triage")
    try:
        t = json.loads(re.search(r"\{.*\}", llm(system, "\n".join(earlier(s["conversation_id"]) + ["Latest: " + s["customer_message"]])), re.S)[0])
    except Exception:
        log.exception("triage failed"); t = {"escalation_required": True, "intent": "unclassified"}
    rule = next((d for p, d in RULES if re.search(p, s["customer_message"], re.I)), None)
    t["department"] = rule or (t.get("department") if t.get("department") in DEPARTMENTS else "technical_support")
    return {"triage_result": t}

def context(s):
    q = words(s["customer_message"])
    with Session() as db:
        scored = [(len(q & words(f.question))*3 + len(q & words(f.tags))*2 + len(q & words(f.answer))*0.5
                   + (f.category == s["triage_result"].get("category")), f) for f in db.scalars(select(FAQ))]
        history = db.scalars(select(Message).where(Message.conversation_id == s["conversation_id"])
                             .order_by(Message.created_at.desc()).limit(6)).all()
        ids = re.findall(r"\b[A-Za-z]*-?\d{3,}\b", s["customer_message"])
        orders = db.scalars(select(Order).where(Order.customer_email == s["customer_id"], Order.id.in_(ids))).all() if s.get("verified") else []
    top = [f for score, f in sorted(scored, key=lambda x: -x[0])[:3] if score >= 3]
    return {"faq_matches": [f.id for f in top],
            "retrieved_context": {"faq": [f"Q: {f.question}\nA: {f.answer}" for f in top],
                                  "history": [f"{m.role}: {m.body}" for m in reversed(history)],
                                  "orders": [f"{o.id}: order {o.order_status}, payment {o.payment_status}, delivery {o.delivery_status}" for o in orders]}}

QUESTION = re.compile(r"^\W*((hi|hello|hey)\W+)?(how|what|when|where|can|could|do|does|is|are|will)\b", re.I)
PERSONAL = re.compile(r"\b(i (was|got|am|have|never|did ?n.?t|can ?not|can.?t|haven.?t)|i.ve|my [\w ]{0,30}?(is|was|has|hasn.?t|says|arrived|never|did ?n.?t|does ?n.?t))\b|not working|crash", re.I)
HUMAN = re.compile(r"(talk|speak|chat) (to|with) (a |an )?(human|agent|person)|(raise|create|open) a ticket|^\W*(yes,? )?(please )?contact support", re.I)

def resolution(s):
    t, m, found = s["triage_result"], s["customer_message"], s["faq_matches"] or s["retrieved_context"]["orders"]
    if HUMAN.search(m): r = "ticket"
    elif QUESTION.search(m) and not PERSONAL.search(m): r = "resolved" if found else "clarify"  # questions never open tickets
    elif t.get("escalation_required") or t.get("ticket_required") or t.get("priority") == "Critical": r = "ticket"
    elif t.get("unclear") or not found or float(t.get("confidence", 0)) < 0.5: r = "clarify"
    else: r = "resolved"
    return {"resolution_result": r}

def response(s):
    if s["resolution_result"] == "clarify":
        return {"generated_response": "I’m not sure I have the right information for that. Could you tell me a bit more? If you’d like our team to check, reply “contact support”."}
    system = prompt("response").replace("{outcome}", s["resolution_result"])
    try:
        text = llm(system, json.dumps({"message": s["customer_message"], **s["retrieved_context"]}))
    except Exception:
        log.exception("response failed"); text = ""
    return {"generated_response": text}

def qa(s):
    text = s["generated_response"]
    allowed = json.dumps(s["retrieved_context"]) + s["customer_message"]
    claim = BANNED.search(text)
    body = re.sub(r"(?m)^\s*\d+[.)]\s+", "", text)  # list numbering is not a factual claim
    extra = set(re.findall(r"\d+", body)) - set(re.findall(r"\d+", allowed))
    reason = "empty reply" if not text.strip() else "unsupported promise" if claim else f"numbers not in FAQ: {sorted(extra)}" if extra else ""
    ok = not reason
    return {"qa_reason": reason, "qa_result": "pass" if ok else "fail", "retry_count": s.get("retry_count", 0) + (not ok)}

def route(s):
    text, outcome = s["generated_response"], s["resolution_result"]
    faq = s["retrieved_context"]["faq"]
    answer = faq[0].split("\nA: ", 1)[1] if faq else ""
    if s["qa_result"] == "fail" and outcome == "resolved" and answer and not BANNED.search(answer):
        text = answer  # the approved FAQ text is safer than handing a simple question to a person
    elif s["qa_result"] == "fail":
        text, outcome = "Thanks for your message. I’d like a member of our team to check this for you.", "ticket"
    rule = next((d for p, d in RULES if re.search(p, s["customer_message"], re.I)), None)
    with Session.begin() as db:
        held = db.scalars(select(Ticket).where(Ticket.conversation_id == s["conversation_id"],
                          Ticket.status.not_in(["Resolved", "Closed"])).order_by(Ticket.created_at.desc())).first()
        m = s["customer_message"]
        same = rule in (None, held and held.department) or (held and held.department == "billing_payments" and rule == "returns_refunds" and "refund" in m.lower())
        general = QUESTION.search(m) and not PERSONAL.search(m) and not re.search(r"\b(my|ticket|update)\b", m, re.I)
        if held and (held.status == "Pending Customer" or (outcome != "resolved" and same and not general)):
            if held.status == "Pending Customer": held.status = "In Progress"
            return {"generated_response": f"Thanks, I’ve added that to your ticket {held.id[:8]}. Our team will reply here.",
                    "ticket_data": {"ticket_id": held.id, "department": held.department}, "execution_status": "human"}
    if outcome != "ticket":
        return {"generated_response": text, "execution_status": outcome}
    t = s["triage_result"]
    order = (t.get("extracted_entities") or {}).get("order_id") or s["conversation_id"]
    key = f"{s['customer_id'].lower()}:{t['department']}:{t.get('category', 'other')}:{order}"[:200]
    tid = uid()
    before, earlier_ids = [], []
    if HUMAN.search(s["customer_message"]):
        with Session() as db:
            last = db.scalars(select(Message).where(Message.conversation_id == s["conversation_id"])
                              .order_by(Message.created_at.desc()).limit(2)).all()
        before, earlier_ids = [x.body for x in last if x.role == "customer"], [x.id for x in last]
    event = dict(ticket_id=tid, customer_id=s["customer_id"], department=t["department"], category=t.get("category", "other"),
                 priority=t.get("priority", "Medium"), subject=str(t.get("intent", "Support request"))[:100],
                 issue_summary=" / ".join(before + [s["customer_message"]])[:500], conversation_id=s["conversation_id"], created_at=now().isoformat())
    try:
        with Session.begin() as db:
            db.add(Ticket(id=tid, dedupe_key=key, conversation_id=s["conversation_id"], department=t["department"], event=event))
            db.add(Audit(actor="ai", action="ticket created", target=tid))
            for mid in earlier_ids: db.add(TicketEvent(ticket_id=tid, kind="msg", body=mid))
    except IntegrityError:
        with Session.begin() as db:
            old = db.scalars(select(Ticket).where(Ticket.dedupe_key == key)).one()
            tid = old.id
            if old.status == "Resolved":
                old.status, old.published = "Open", False  # back into the department queue
                db.add(Audit(actor="ai", action="ticket reopened", target=tid))
    return {"generated_response": f"{text}\n\nYour ticket ID is {tid}. Our team will follow up with you.",
            "ticket_data": {"ticket_id": tid, "department": t["department"]}, "execution_status": "escalated"}

g = StateGraph(State)
for f in (triage, context, resolution, response, qa, route): g.add_node(f.__name__, f)
g.add_edge(START, "triage"); g.add_edge("triage", "context"); g.add_edge("context", "resolution")
g.add_edge("resolution", "response"); g.add_edge("response", "qa")
g.add_conditional_edges("qa", lambda s: "response" if s["qa_result"] == "fail" and s["retry_count"] < 2 else "route", ["response", "route"])
g.add_edge("route", END)
workflow = g.compile()

CLOSING = re.compile(r"^\W*((ok(ay)?|no( need)?|nothing( else)?|that.?s (all|it)|great|cool|fine|got it|thank ?(s|you|u)?|so much|very much|a lot|bye)\b\W*)+$", re.I)

GREETING = re.compile(r"^\W*(hi+|hello|hey|good (morning|afternoon|evening))( there)?\W*$", re.I)

def handle(message: str, customer_id: str, conversation_id: str | None = None, verified: bool = False) -> dict:
    """Single entry point for chat now and email later."""
    cid = conversation_id or uid()
    with Session.begin() as db:
        conv = db.get(Conversation, cid)
        if not conv: db.add(Conversation(id=cid, owner=customer_id))
        elif conv.owner != customer_id: raise PermissionError("Not your conversation")
    with Session() as db:
        waiting = db.scalars(select(Ticket.id).where(Ticket.conversation_id == cid, Ticket.status == "Pending Customer")).first()
    small = GREETING.search(message) or (CLOSING.search(message) and not waiting)
    if small:
        reply = "Hi! How can I help you today?" if GREETING.search(message) else "You’re welcome! Send a message any time if you need more help."
        with Session.begin() as db:
            db.add(Message(conversation_id=cid, role="customer", body=message, created_at=now()))
            db.add(Message(conversation_id=cid, role="support", body=reply, created_at=now()))
        events.add(cid, "received", "Greeting or thanks, no action needed")
        return {"conversation_id": cid, "reply": reply, "status": "resolved", "ticket": None}
    out = {"customer_message": message, "customer_id": customer_id, "conversation_id": cid, "verified": verified}
    events.add(cid, "received", "New message")
    for step in workflow.stream(dict(out), stream_mode="updates"):
        for name, update in step.items():
            out.update(update or {})
            events.add(cid, name, events.describe(name, out))
    with Session.begin() as db:
        for role, body in (("customer", message), ("support", out["generated_response"])):
            mid = uid()
            db.add(Message(id=mid, conversation_id=cid, role=role, body=body, created_at=now()))
            if out.get("ticket_data"): db.add(TicketEvent(ticket_id=out["ticket_data"]["ticket_id"], kind="msg", body=mid))
    return {"conversation_id": cid, "reply": out["generated_response"], "status": out["execution_status"],
            "ticket": out.get("ticket_data")}

drafts = {}  # (ticket, message count) -> draft

def draft(ticket_id, messages):
    """A suggested reply for staff to review. Never sent automatically."""
    asked = " ".join(m.body for m in messages if m.role == "customer")[-2000:]
    faq = context({"customer_message": asked, "triage_result": {}, "conversation_id": "", "customer_id": ""})["retrieved_context"]["faq"]
    thread = [f"{m.role}: {m.body}" for m in messages][-8:]
    text = llm(prompt("draft"), json.dumps({"faq": faq, "conversation": thread})).strip()
    check = qa({"generated_response": text, "retrieved_context": {"faq": faq, "thread": thread}, "customer_message": asked})
    return {"draft": text, "warning": check["qa_reason"]}
