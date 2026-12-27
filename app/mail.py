import os, re, imaplib, smtplib, threading, email
from email.message import EmailMessage
from email.policy import default
from email.utils import parseaddr, make_msgid
from sqlalchemy.exc import IntegrityError
from . import events
from .db import Session, EmailThread, Conversation, uid
from .graph import handle

stop = threading.Event(); thread = None
failed = {}  # message id -> tries, conversation and drafted reply, for retries

def send(to, subject, body, reply_to=None, refs=""):
    me = os.environ["GMAIL_ADDRESS"]; m = EmailMessage()
    m["From"], m["To"], m["Subject"], m["Message-ID"] = me, to, subject, make_msgid()
    if reply_to:
        m["In-Reply-To"], m["References"], m["Auto-Submitted"] = reply_to, f"{refs} {reply_to}".strip(), "auto-replied"
    m.set_content(body)
    with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=30) as s:
        s.login(me, os.environ["GMAIL_APP_PASSWORD"]); s.send_message(m)
    return m["Message-ID"]

def allowed(sender):
    ok = os.getenv("MAIL_ALLOWED_SENDERS", "").lower().replace(" ", "").split(",")
    auto = re.search(r"no-?reply|mailer-daemon|postmaster", sender)
    return sender != os.environ["GMAIL_ADDRESS"].lower() and not auto and ("*" in ok or sender in ok)

def process(m):
    sender = parseaddr(m["From"] or "")[1].lower(); mid = str(m["Message-ID"] or "").strip()
    if not mid or not allowed(sender) or str(m["Auto-Submitted"] or "no") != "no" or m["Precedence"] or m["List-Id"]:
        return
    refs = str(m["References"] or ""); ids = refs.split() + str(m["In-Reply-To"] or "").split()
    with Session() as db:
        if db.get(EmailThread, mid): return
        retry = failed.setdefault(mid, {"tries": 0})
        cid = retry.get("cid") or next((r.conversation_id for i in ids if (r := db.get(EmailThread, i))), None) or uid()
        if (c := db.get(Conversation, cid)) and c.owner != sender: cid = uid()
    try:  # claim first, so a message is never answered twice
        with Session.begin() as db: db.add(EmailThread(message_id=mid, conversation_id=cid))
    except IntegrityError: return
    part = m.get_body(preferencelist=("plain",))
    text = re.split(r"\n(?:On .*wrote:|>)", part.get_content() if part else "")[0].strip()[:4000]
    if not text: return events.add(cid, "email", "Skipped: no plain text. Check the inbox.")
    events.add(cid, "email", f"Received from {sender}")
    try:
        retry["cid"] = cid
        out = retry.get("out") or handle(text, sender, cid)
        retry["out"] = out  # a failed send must not run the agents twice
        subject = str(m["Subject"] or "Your request")
        sent = send(sender, subject if subject.lower().startswith("re:") else f"Re: {subject}", out["reply"], mid, refs)
    except Exception:
        retry["tries"] += 1
        if retry["tries"] < 5:  # release the claim so the next poll tries again
            with Session.begin() as db: db.delete(db.get(EmailThread, mid))
        else:
            events.add(cid, "email", "Gave up after 5 tries. Reply to this email manually.")
        raise
    failed.pop(mid, None)
    with Session.begin() as db: db.add(EmailThread(message_id=sent, conversation_id=cid))
    events.add(cid, "email", "Reply sent")

def poll():
    seen = set()
    while not stop.is_set():
        try:
            with imaplib.IMAP4_SSL("imap.gmail.com", timeout=30) as box:
                box.login(os.environ["GMAIL_ADDRESS"], os.environ["GMAIL_APP_PASSWORD"]); box.select("INBOX")
                for num in box.uid("search", None, "UNSEEN")[1][0].split()[-20:]:
                    if num in seen: continue
                    head = email.message_from_bytes(box.uid("fetch", num, "(BODY.PEEK[HEADER])")[1][0][1], policy=default)
                    try:
                        if allowed(parseaddr(head["From"] or "")[1].lower()):
                            process(email.message_from_bytes(box.uid("fetch", num, "(BODY.PEEK[])")[1][0][1], policy=default))
                        seen.add(num)
                    except Exception as e:  # one bad message must not block the others
                        events.add("mail", "email", f"Will retry a message: {type(e).__name__}")
        except Exception as e:
            events.add("mail", "email", f"Listener error: {type(e).__name__}")
        stop.wait(15)

def toggle(on):
    global thread
    if on and not (thread and thread.is_alive()):
        stop.clear(); thread = threading.Thread(target=poll, daemon=True); thread.start()
    elif not on: stop.set()
    events.add("mail", "email", "Listener started" if on else "Listener stopped")
