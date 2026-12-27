import os, time
from collections import defaultdict
from fastapi import FastAPI, APIRouter, Header, HTTPException, Depends, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, EmailStr
from sqlalchemy import select, func
from . import events, mail
from .db import Session, Ticket, TicketEvent, Message, EmailThread, Conversation, Audit, FAQ, Category, Feedback, User, uid
from .graph import handle, draft, drafts, ticket_messages
from .auth import require, current, login_user

app = FastAPI(title="Support API")
app.mount("/static", StaticFiles(directory="static"), name="static")
staff = require("admin", "agent")
admin = APIRouter(prefix="/admin", dependencies=[Depends(staff)])
hits = defaultdict(list)

class Chat(BaseModel):
    message: str = Field(min_length=1, max_length=4000)
    conversation_id: str | None = Field(None, min_length=36, max_length=36)
class Update(BaseModel):
    status: str | None = None
    assignee: str | None = Field(None, max_length=100)
    note: str | None = Field(None, max_length=4000)
    reply: str | None = Field(None, max_length=4000)
class Login(BaseModel):
    email: EmailStr
    password: str = Field(max_length=200)
class Rating(BaseModel):
    stars: int = Field(ge=1, le=5)
    comment: str = Field("", max_length=500)
class Test(BaseModel):
    to: EmailStr

FLOW = {"Open": {"Assigned", "In Progress"}, "Assigned": {"In Progress"},
        "In Progress": {"Pending Customer", "Pending Internal Team", "Resolved"},
        "Pending Customer": {"In Progress", "Resolved"}, "Pending Internal Team": {"In Progress", "Resolved"},
        "Resolved": {"Closed", "In Progress"}, "Closed": set()}

@app.get("/")
def customer(): return FileResponse("static/index.html")
@app.get("/console")
def console(): return FileResponse("frontend/dist/index.html")
app.mount("/console/assets", StaticFiles(directory="frontend/dist/assets", check_dir=False))

def limit(request, bucket, n):
    k, t = (request.client.host, bucket), time.time()
    hits[k] = [x for x in hits[k] if t - x < 60] + [t]
    if len(hits[k]) > n: raise HTTPException(429, "Too many attempts. Wait a minute.")

@app.exception_handler(PermissionError)
def forbidden(request, exc): return JSONResponse({"detail": str(exc)}, 403)

@app.post("/login")
def login(body: Login, request: Request):
    limit(request, "login", 5)
    return login_user(body.email, body.password)

@app.get("/me/conversations")
def mine(user=Depends(current)):
    if not user: raise HTTPException(401)
    with Session() as db:
        return [c.id for c in db.scalars(select(Conversation).where(Conversation.owner == user["sub"]).order_by(Conversation.created_at.desc()).limit(20))]

@app.post("/chat")
def chat(body: Chat, request: Request, user=Depends(current)):
    limit(request, "chat", 15)
    cid = body.conversation_id or uid()
    if user: return handle(body.message, user["sub"], cid, verified=True)
    return handle(body.message, f"web:{cid}", cid)  # anonymous: the random ID is the access token

@app.get("/conversations/{cid}")
def conversation(cid: str, user=Depends(current)):
    with Session() as db:
        c = db.get(Conversation, cid)
        if not c or not (c.owner.startswith("web:") or (user and user["sub"] == c.owner)): raise HTTPException(404)
        msgs = db.scalars(select(Message).where(Message.conversation_id == cid).order_by(Message.created_at))
        tickets = db.scalars(select(Ticket).where(Ticket.conversation_id == cid))
        return {"messages": [{"role": m.role, "body": m.body} for m in msgs],
                "tickets": [{"id": t.id, "status": t.status} for t in tickets]}

@admin.post("/chat")
def test_chat(body: Chat):
    cid = body.conversation_id or uid()
    return handle(body.message, f"test:{cid}", cid)

@admin.get("/logs")
def logs(after: int = 0): return [e for e in list(events.LOG) if e["n"] > after]

@admin.get("/tickets")
def tickets(department: str = "", status: str = "", q: str = ""):
    with Session() as db:
        query = select(Ticket).order_by(Ticket.created_at.desc()).limit(100)
        if department: query = query.where(Ticket.department == department)
        if status: query = query.where(Ticket.status == status)
        return [{**t.event, "status": t.status} for t in db.scalars(query)
                if q.lower() in f"{t.id} {t.event}".lower()]

@admin.get("/tickets/{tid}")
def ticket(tid: str):
    with Session() as db:
        t = db.get(Ticket, tid)
        if not t: raise HTTPException(404)
        msgs = ticket_messages(db, t)
        log = db.scalars(select(TicketEvent).where(TicketEvent.ticket_id == tid, TicketEvent.kind != "msg").order_by(TicketEvent.created_at))
        return {**t.event, "status": t.status, "next": sorted(FLOW[t.status]),
                "messages": [{"role": m.role, "body": m.body, "at": m.created_at.isoformat()} for m in msgs], "history": [f"{e.kind}: {e.body}" for e in log]}

@admin.post("/tickets/{tid}/draft")
def suggest(tid: str, fresh: bool = False):
    with Session() as db:
        t = db.get(Ticket, tid)
        if not t: raise HTTPException(404)
        msgs = ticket_messages(db, t)
    key = (tid, len(msgs))
    if fresh or key not in drafts:
        try: drafts[key] = draft(tid, msgs)
        except Exception: raise HTTPException(502, "Could not draft a reply. Check the Groq settings, or write your own.")
    return drafts[key]

@admin.post("/tickets/{tid}")
def update(tid: str, body: Update, user=Depends(staff)):
    with Session.begin() as db:
        t = db.get(Ticket, tid)
        if not t: raise HTTPException(404)
        if t.status == "Closed": raise HTTPException(409, "Ticket is closed")
        def log(kind, text):
            db.add(TicketEvent(ticket_id=tid, kind=kind, body=text))
            db.add(Audit(actor=user["sub"], action=kind, target=tid))
        def move(to):
            if to not in FLOW[t.status]: raise HTTPException(409, f"Cannot go from {t.status} to {to}")
            log("status", f"{t.status} to {to}"); t.status = to
        if body.assignee:
            log("assign", body.assignee)
            if t.status == "Open": move("Assigned")
        if body.status: move(body.status)
        if body.note: log("note", body.note)
        if body.reply:
            if t.status in ("Open", "Assigned"): move("In Progress")
            log("reply", body.reply)
            mid = uid()
            db.add(Message(id=mid, conversation_id=t.conversation_id, role="support", body=body.reply))
            db.add(TicketEvent(ticket_id=tid, kind="msg", body=mid))
            to = t.event["customer_id"]
            if db.scalars(select(EmailThread).where(EmailThread.conversation_id == t.conversation_id)).first():  # email thread
                last = db.scalars(select(EmailThread.message_id).where(EmailThread.conversation_id == t.conversation_id)).first()
                sent = mail.send(to, "Re: your support request", body.reply, last)
                db.add(EmailThread(message_id=sent, conversation_id=t.conversation_id))
        if t.status == "Closed": t.dedupe_key = f"closed:{tid}"
    return {"ok": True}

@admin.post("/mail/{action}", dependencies=[Depends(require("admin"))])
def listener(action: str):
    if action not in ("start", "stop"): raise HTTPException(404)
    if action == "start" and not (os.getenv("GMAIL_ADDRESS") and os.getenv("GMAIL_APP_PASSWORD")):
        raise HTTPException(400, "Set the Gmail values in .env")
    mail.toggle(action == "start"); return {"ok": True}

@admin.post("/mail-test", dependencies=[Depends(require("admin"))])
def mail_test(body: Test):
    try: mail.send(body.to, "Support test", "Your support system can send email.")
    except Exception as e: raise HTTPException(502, f"Send failed: {type(e).__name__}")
    events.add("mail", "email", "Test email sent"); return {"ok": True}

class Entry(BaseModel):
    category: str = Field(min_length=1, max_length=50)
    priority: str = Field(pattern="^(Low|Medium|High|Critical)$")
    question: str = Field(min_length=3, max_length=500)
    answer: str = Field(min_length=3, max_length=4000)
    tags: str = Field("", max_length=300)
owner = Depends(require("admin"))

@admin.get("/faq")
def faqs():
    cols = ["id", "category", "priority", "question", "answer", "tags"]
    with Session() as db:
        return {"items": [{k: getattr(f, k) for k in cols} for f in db.scalars(select(FAQ).order_by(FAQ.id))],
                "categories": list(db.scalars(select(Category.name)))}

@admin.post("/faq")
def add_faq(body: Entry, user=owner):
    with Session.begin() as db:
        fid = (db.scalar(select(func.max(FAQ.id))) or 0) + 1  # seeded IDs do not advance a Postgres sequence
        db.add(FAQ(id=fid, **body.model_dump())); db.add(Audit(actor=user["sub"], action="faq added", target=str(fid)))
    return {"id": fid}

@admin.put("/faq/{fid}")
def edit_faq(fid: int, body: Entry, user=owner):
    with Session.begin() as db:
        if not db.get(FAQ, fid): raise HTTPException(404)
        db.merge(FAQ(id=fid, **body.model_dump())); db.add(Audit(actor=user["sub"], action="faq edited", target=str(fid)))
    return {"id": fid}

@admin.get("/mail")
def mail_status():
    return {"running": bool(mail.thread and mail.thread.is_alive() and not mail.stop.is_set()),
            "address": os.getenv("GMAIL_ADDRESS", ""), "allowed": os.getenv("MAIL_ALLOWED_SENDERS", "")}

@admin.get("/audit")
def audit():
    with Session() as db:
        return [{"at": x.created_at.isoformat(), "actor": x.actor, "action": x.action, "target": x.target}
                for x in db.scalars(select(Audit).order_by(Audit.created_at.desc()).limit(100))]

@admin.get("/agents")
def agents():
    with Session() as db: return list(db.scalars(select(User.email).where(User.role.in_(["admin", "agent"]))))

@admin.get("/feedback")
def ratings():
    with Session() as db:
        return [{"stars": f.stars, "comment": f.comment, "at": f.created_at.isoformat()}
                for f in db.scalars(select(Feedback).order_by(Feedback.created_at.desc()).limit(100))]

@app.post("/conversations/{cid}/feedback")
def rate(cid: str, body: Rating, request: Request, user=Depends(current)):
    limit(request, "feedback", 10)
    with Session.begin() as db:
        c = db.get(Conversation, cid)
        if not c or not (c.owner.startswith("web:") or (user and user["sub"] == c.owner)): raise HTTPException(404)
        db.merge(Feedback(conversation_id=cid, **body.model_dump()))
    return {"ok": True}

app.include_router(admin)
