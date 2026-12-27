import os, json
os.environ["DATABASE_URL"] = "sqlite:///test.db"
import pytest
from app import graph
from app.db import Base, engine, import_faq, Session, Order
from app.auth import create_user

def fake(reply="Please go to Login page and click Forgot Password.", **triage):
    base = dict(intent="x", category="account_issue", priority="Medium", confidence=0.9)
    return lambda system, user: json.dumps(base | triage) if system.startswith("Triage") else reply

@pytest.fixture(autouse=True)
def db():
    Base.metadata.drop_all(engine); Base.metadata.create_all(engine); import_faq()

def test_faq_no_ticket(monkeypatch):
    monkeypatch.setattr(graph, "llm", fake())
    r = graph.handle("How do I reset my password?", "a@x.com")
    assert r["status"] == "resolved" and r["ticket"] is None

@pytest.mark.parametrize("message,dept", [
    ("I was charged twice", "billing_payments"), ("My package is missing", "delivery_logistics"),
    ("My item arrived broken", "returns_refunds"), ("My account is locked", "account_management"),
    ("The website shows an error", "technical_support")])
def test_routing_and_no_duplicates(monkeypatch, message, dept):
    monkeypatch.setattr(graph, "llm", fake("Our team will review this.", ticket_required=True))
    a = graph.handle(message, "a@x.com")
    b = graph.handle(message, "a@x.com", a["conversation_id"])
    assert a["ticket"]["department"] == dept and a["ticket"] == b["ticket"]

def test_unsupported_claim_is_replaced(monkeypatch):
    monkeypatch.setattr(graph, "llm", fake("Your money has been refunded."))
    r = graph.handle("How do I request a refund?", "a@x.com")
    assert r["status"] == "resolved" and "has been refunded" not in r["reply"]

def test_admin_lifecycle_and_access(monkeypatch):
    from fastapi.testclient import TestClient
    from app.main import app
    monkeypatch.setenv("SECRET_KEY", "s" * 32); create_user("boss@x.com", "password123", "admin"); monkeypatch.setattr(graph, "llm", fake("Our team will review this.", ticket_required=True))
    c = TestClient(app); h = {"Authorization": "Bearer " + c.post("/login", json={"email": "boss@x.com", "password": "password123"}).json()["token"]}
    assert c.get("/admin/tickets").status_code == 401
    r = c.post("/admin/chat", json={"message": "I was charged twice"}, headers=h).json()
    url = "/admin/tickets/" + r["ticket"]["ticket_id"]
    assert c.post(url, json={"status": "Closed"}, headers=h).status_code == 409
    assert c.post(url, json={"reply": "Checking now"}, headers=h).status_code == 200
    assert c.post("/admin/chat", json={"message": "any news?", "conversation_id": r["conversation_id"]}, headers=h).json()["status"] == "human"
    assert {e["agent"] for e in c.get("/admin/logs", headers=h).json()} >= {"triage", "qa", "route"}
    assert c.get("/").status_code == 200 and c.get("/console").status_code == 200

def test_email_thread_replied_once(monkeypatch):
    from email.message import EmailMessage
    from email.policy import default
    from app import mail
    monkeypatch.setenv("GMAIL_ADDRESS", "s@x.com"); monkeypatch.setenv("MAIL_ALLOWED_SENDERS", "a@x.com")
    monkeypatch.setattr(graph, "llm", fake()); sent = []
    monkeypatch.setattr(mail, "send", lambda *a: sent.append(a) or f"<out{len(sent)}@x>")
    m = EmailMessage(policy=default); m["From"] = "a@x.com"; m["Message-ID"] = "<in@x>"; m.set_content("How do I reset my password?")
    mail.process(m); mail.process(m)
    assert len(sent) == 1

def test_orders_and_ownership(monkeypatch):
    seen = []
    def spy(system, user):
        if not system.startswith("Triage"): seen.append(user)
        return fake("Here is your order.")(system, user)
    monkeypatch.setattr(graph, "llm", spy)
    with Session.begin() as db:
        db.add(Order(id="A1001", customer_email="a@x.com", order_status="confirmed", payment_status="paid", delivery_status="in transit"))
    r = graph.handle("How do I track order A1001?", "a@x.com", verified=True)
    graph.handle("How do I track order A1001?", "b@x.com", verified=True)
    assert "in transit" in seen[0] and "in transit" not in seen[1]
    with pytest.raises(PermissionError):
        graph.handle("hello", "b@x.com", r["conversation_id"])

def test_numbered_steps_pass_qa(monkeypatch):
    monkeypatch.setattr(graph, "llm", fake("1. Go to the Login page\n2. Click Forgot Password\n3. Enter your email\n4. Check your inbox"))
    assert graph.handle("How do I reset my password?", "a@x.com")["status"] == "resolved"

@pytest.mark.parametrize("draft", ["", "The link is valid for 99 hours.", "Your password has been reset."])
def test_bad_draft_falls_back_to_faq(monkeypatch, draft):
    monkeypatch.setattr(graph, "llm", fake(draft))
    r = graph.handle("How do I reset my password?", "a@x.com")
    assert r["status"] == "resolved" and r["ticket"] is None and "Forgot Password" in r["reply"]

def test_reopen_and_ai_not_silenced(monkeypatch):
    from app.db import Ticket
    monkeypatch.setattr(graph, "llm", fake("Our team will review this.", ticket_required=True))
    a = graph.handle("I was charged twice", "a@x.com"); tid, cid = a["ticket"]["ticket_id"], a["conversation_id"]
    def status(new=None):
        with Session.begin() as db:
            t = db.get(Ticket, tid)
            if new: t.status = new
            return t.status
    status("In Progress")
    monkeypatch.setattr(graph, "llm", fake())
    assert graph.handle("How do I reset my password?", "a@x.com", cid)["status"] == "resolved"
    monkeypatch.setattr(graph, "llm", fake("Our team will review this.", ticket_required=True))
    assert graph.handle("any news?", "a@x.com", cid)["status"] == "human"
    status("Resolved")
    assert graph.handle("I was charged twice again", "a@x.com", cid)["ticket"]["ticket_id"] == tid and status() == "Open"

def test_failed_email_is_retried_once(monkeypatch):
    from email.message import EmailMessage
    from email.policy import default
    from app import mail
    monkeypatch.setenv("GMAIL_ADDRESS", "s@x.com"); monkeypatch.setenv("MAIL_ALLOWED_SENDERS", "*")
    monkeypatch.setattr(graph, "llm", fake()); sent = []
    def flaky(*a):
        sent.append(a)
        if len(sent) == 1: raise OSError
        return "<out@x>"
    monkeypatch.setattr(mail, "send", flaky)
    m = EmailMessage(policy=default); m["From"] = "a@x.com"; m["Message-ID"] = "<r@x>"; m.set_content("How do I reset my password?")
    with pytest.raises(OSError): mail.process(m)
    mail.process(m); mail.process(m)
    assert len(sent) == 2

@pytest.mark.parametrize("message,status", [
    ("How do I reset my password?", "resolved"), ("how do i track my order", "resolved"),
    ("Can I get a refund on a digital product?", "resolved"), ("Do you offer gift wrapping?", "clarify"),
    ("contact support", "escalated")])
def test_questions_do_not_open_tickets(monkeypatch, message, status):
    monkeypatch.setattr(graph, "llm", fake("Here is the information.", ticket_required=True, escalation_required=True))
    assert graph.handle(message, "a@x.com")["status"] == status

def test_draft_is_not_sent(monkeypatch):
    from fastapi.testclient import TestClient
    from app.main import app
    monkeypatch.setenv("SECRET_KEY", "s" * 32); create_user("t@x.com", "password123", "agent")
    monkeypatch.setattr(graph, "llm", fake("We are looking into the charge.", ticket_required=True))
    c = TestClient(app)
    h = {"Authorization": "Bearer " + c.post("/login", json={"email": "t@x.com", "password": "password123"}).json()["token"]}
    url = "/admin/tickets/" + graph.handle("I was charged twice", "a@x.com")["ticket"]["ticket_id"]
    before = c.get(url, headers=h).json()["messages"]
    assert c.post(url + "/draft", headers=h).json() == {"draft": "We are looking into the charge.", "warning": ""}
    assert c.get(url, headers=h).json()["messages"] == before

def test_ticket_scope_and_rating():
    from fastapi.testclient import TestClient
    from app.main import app
    from app.db import Ticket
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(graph, "llm", fake("Our team will review this.", ticket_required=True))
        a = graph.handle("I was charged twice", "web:z"); cid = a["conversation_id"]
        graph.handle("My item arrived broken", "web:z", cid)
    with Session() as db:
        bodies = [m.body for m in graph.ticket_messages(db, db.get(Ticket, a["ticket"]["ticket_id"]))]
    assert "I was charged twice" in bodies and "My item arrived broken" not in bodies
    c = TestClient(app)
    assert c.post(f"/conversations/{cid}/feedback", json={"stars": 5}).status_code == 200
    assert c.post(f"/conversations/{cid}/feedback", json={"stars": 9}).status_code == 422

def test_follow_ups_stay_on_one_ticket(monkeypatch):
    monkeypatch.setattr(graph, "llm", fake("Our team will review this.", ticket_required=True, extracted_entities={}))
    a = graph.handle("i charged twice for my order ?", "a@x.com"); cid = a["conversation_id"]
    monkeypatch.setattr(graph, "llm", fake("Our team will review this.", ticket_required=True, extracted_entities={"order_id": "ORD23"}, category="other"))
    assert graph.handle("ORD23", "a@x.com", cid)["ticket"] == a["ticket"]
    bye = graph.handle("no need thank s", "a@x.com", cid)
    assert bye["ticket"] is None and "welcome" in bye["reply"]
    assert graph.BANNED.search("Our team will review it and issue a full refund.")

def open_ticket(mp, message="i charged twice for my order"):
    mp.setattr(graph, "llm", fake("Our team will review this.", ticket_required=True))
    return graph.handle(message, "a@x.com")

@pytest.mark.parametrize("message", ["hi", "Hello there!", "thank you so much", "ok thanks a lot", "no need thank s"])
def test_small_talk_leaves_ticket_alone(monkeypatch, message):
    a = open_ticket(monkeypatch)
    assert graph.handle(message, "a@x.com", a["conversation_id"])["ticket"] is None

@pytest.mark.parametrize("message", ["Do you offer gift wrapping?", "How do I reset my password?"])
def test_unrelated_question_is_not_filed_on_ticket(monkeypatch, message):
    a = open_ticket(monkeypatch)
    assert graph.handle(message, "a@x.com", a["conversation_id"])["ticket"] is None

@pytest.mark.parametrize("message", ["any update on my ticket?", "I still have not got the refund", "my order id is ORD23"])
def test_follow_up_joins_ticket(monkeypatch, message):
    a = open_ticket(monkeypatch)
    assert graph.handle(message, "a@x.com", a["conversation_id"])["ticket"] == a["ticket"]

def test_contact_support_keeps_the_question(monkeypatch):
    monkeypatch.setattr(graph, "llm", fake())
    a = graph.handle("Do you offer gift wrapping?", "a@x.com")
    t = graph.handle("contact support", "a@x.com", a["conversation_id"])["ticket"]
    from app.db import Ticket
    with Session() as db:
        row = db.get(Ticket, t["ticket_id"])
        assert "gift wrapping" in row.event["issue_summary"]
        assert any("gift wrapping" in m.body for m in graph.ticket_messages(db, row))
