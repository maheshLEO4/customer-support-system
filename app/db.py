import os, uuid, sys
from datetime import datetime, timezone
from openpyxl import load_workbook
from sqlalchemy import create_engine, String, Text, JSON, DateTime, Boolean
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker

engine = create_engine(os.getenv("DATABASE_URL", "sqlite:///support.db"), pool_pre_ping=True)
Session = sessionmaker(engine, expire_on_commit=False)
uid = lambda: str(uuid.uuid4())
now = lambda: datetime.now(timezone.utc)

class Base(DeclarativeBase): pass
class FAQ(Base):
    __tablename__ = "faq_entries"
    id: Mapped[int] = mapped_column(primary_key=True)
    category: Mapped[str] = mapped_column(String(50), index=True)
    priority: Mapped[str] = mapped_column(String(10))
    question: Mapped[str] = mapped_column(Text)
    answer: Mapped[str] = mapped_column(Text)
    tags: Mapped[str] = mapped_column(Text)
class Category(Base):
    __tablename__ = "support_categories"
    name: Mapped[str] = mapped_column("category", String(50), primary_key=True)
    description: Mapped[str] = mapped_column(Text)
    default_priority: Mapped[str] = mapped_column(String(10))
    escalate_to: Mapped[str] = mapped_column(String(50))
class Message(Base):
    __tablename__ = "messages"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    conversation_id: Mapped[str] = mapped_column(String(36), index=True)
    role: Mapped[str] = mapped_column(String(10))
    body: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
class Ticket(Base):
    __tablename__ = "tickets"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    dedupe_key: Mapped[str] = mapped_column(String(200), unique=True)  # clear on close
    conversation_id: Mapped[str] = mapped_column(String(36), index=True)
    status: Mapped[str] = mapped_column(String(30), default="Open", index=True)
    department: Mapped[str] = mapped_column(String(40), index=True)
    event: Mapped[dict] = mapped_column(JSON)
    published: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)

class TicketEvent(Base):
    __tablename__ = "ticket_events"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    ticket_id: Mapped[str] = mapped_column(String(36), index=True)
    kind: Mapped[str] = mapped_column(String(10))  # reply, note, status, assign
    body: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
class EmailThread(Base):
    __tablename__ = "email_messages"
    message_id: Mapped[str] = mapped_column(String(500), primary_key=True)
    conversation_id: Mapped[str] = mapped_column(String(36))

class User(Base):
    __tablename__ = "users"
    email: Mapped[str] = mapped_column(String(200), primary_key=True)
    password_hash: Mapped[str] = mapped_column(String(300))
    role: Mapped[str] = mapped_column(String(10))  # admin, agent, customer
class Conversation(Base):
    __tablename__ = "conversations"
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    owner: Mapped[str] = mapped_column(String(200), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
class Order(Base):
    __tablename__ = "orders"
    id: Mapped[str] = mapped_column(String(40), primary_key=True)
    customer_email: Mapped[str] = mapped_column(String(200), index=True)
    order_status: Mapped[str] = mapped_column(String(40))
    payment_status: Mapped[str] = mapped_column(String(40))
    delivery_status: Mapped[str] = mapped_column(String(40))
class Audit(Base):
    __tablename__ = "audit_logs"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    actor: Mapped[str] = mapped_column(String(200))
    action: Mapped[str] = mapped_column(Text)
    target: Mapped[str] = mapped_column(String(200), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)

class Feedback(Base):
    __tablename__ = "feedback"
    conversation_id: Mapped[str] = mapped_column(String(36), primary_key=True)
    stars: Mapped[int]
    comment: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)

def import_faq(path="data/faq_knowledge_base.xlsx"):
    """Upsert the workbook. Re-run after editing it."""
    wb = load_workbook(path, read_only=True)
    with Session.begin() as s:
        for r in [] if s.query(FAQ).first() else list(wb["FAQ"].values)[1:]:
            s.merge(FAQ(**dict(zip(["id","category","priority","question","answer","tags"], r))))
        for r in list(wb["Categories"].values)[1:]:
            s.merge(Category(**dict(zip(["name","description","default_priority","escalate_to"], r))))

if __name__ == "__main__":
    from alembic.config import main as alembic
    alembic(argv=["upgrade", "head"]); import_faq(*sys.argv[1:]); print("Imported")
