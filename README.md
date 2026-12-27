<div align="center">

# 🟠 Customer Support System

### AI-powered support with intelligent ticket management.

![Python](https://img.shields.io/badge/Python-3.11+-ea580c?style=for-the-badge&logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-000000?style=for-the-badge&logo=fastapi&logoColor=white)
![LangGraph](https://img.shields.io/badge/LangGraph-ea580c?style=for-the-badge)
![React](https://img.shields.io/badge/React-000000?style=for-the-badge&logo=react&logoColor=white)
![Supabase](https://img.shields.io/badge/Supabase-ea580c?style=for-the-badge&logo=supabase&logoColor=white)
![RabbitMQ](https://img.shields.io/badge/RabbitMQ-000000?style=for-the-badge&logo=rabbitmq&logoColor=white)

[About](#-about) · [Features](#-features) · [Screens](#%EF%B8%8F-screens) · [Architecture](#-architecture) · [API](#-api-reference) · [Security](#-security) · [Quick start](#-quick-start) · [Configuration](#%EF%B8%8F-configuration) · [Testing](#-testing) · [Troubleshooting](#-troubleshooting)

</div>

---

## 📖 About

**Customer Support System** is a customer support system. It answers common questions automatically and passes problems that need a person to your team.

Each message, from web chat or email, goes through five LangGraph steps:

| Step | What it does |
|---|---|
| 🔍 **Triage** | Works out the issue, department and priority |
| 🗃️ **Context** | Finds matching FAQs, recent messages and, for signed-in customers, their order |
| 🧩 **Resolution** | Decides whether to answer, ask for more detail or raise a ticket |
| ✍️ **Response** | Writes the reply |
| ✅ **Quality check** | Blocks certain false promises and unsupported numbers |

> 💡 “How do I reset my password?” gets an answer, while “I was charged twice” normally becomes a Billing ticket.

## ✨ Features

| 👤 Customers | 🎧 Support team | 🤖 Automation |
|---|---|---|
| Web chat and email | Ticket search and department queues | FAQ-based answers |
| Ticket status | Replies, internal notes, assignment | AI reply drafts to accept or rewrite |
| Past conversations when signed in | FAQ management | Gmail listener with threaded replies |
| Star ratings | Test chat with live agent log | Duplicate-ticket protection |
| Light and dark mode | Light and dark mode | Reply checks before sending |

## 🖥️ Screens

| Screen | What’s on it |
|---|---|
| 💬 **Customer chat** | Three quick questions, typing indicator, ticket status badges, sign-in, past conversations, star rating with comment |
| 📊 **Overview** | Ticket counts, department queues, recent tickets, average rating and comments |
| 🎫 **Tickets** | Search, department and status filters |
| 🗨️ **Ticket detail** | That ticket’s messages, reply or internal note, status and assignee dropdowns, history |
| ✨ **AI draft** | **Accept and send**, **Rewrite** or **New draft**, with a warning for unsupported claims. Never sent automatically |
| 🧪 **Test chat** | Sample-question dropdown, New chat, animated agent steps and live log |
| 📚 **FAQ** | Search, add and edit (saving is admin only) |
| 📧 **Email** | Start/stop listener, send a test email, live log (admin controls) |
| 🧾 **Activity log** | Ticket and FAQ changes, with who made them |

## 🧭 Architecture

<p align="center">
  <img src="docs/architecture.png" alt="Architecture: customer interface, ticket management, LangGraph agents, decision router and database" width="480">
</p>

| Block in the diagram | Where it lives |
|---|---|
| Customer interface | `static/`, `frontend/`, `app/main.py`, `app/mail.py` |
| Ticket management layer | `app/intake.py` (validation, input type); tickets are created by the router in `app/graph.py` |
| Orchestrator and five agents | `app/graph.py` |
| Auto resolution / human escalation | Decision router and staff console |
| Database, logs, monitoring | PostgreSQL, Redis (`app/cache.py`), LangSmith, audit logs, `/health` |

The quality agent’s accuracy, policy and tone checks are rule-based. RabbitMQ, not shown in the diagram, delivers tickets to department queues.

**Queues:** `technical_support` · `billing_payments` · `delivery_logistics` · `returns_refunds` · `account_management` · `dead_letter`

## 🧰 Technology stack

| Area | Technology |
|---|---|
| Backend API | Python, FastAPI |
| AI workflow | LangGraph, LangChain, Groq (`openai/gpt-oss-120b`) |
| Database | Supabase PostgreSQL, SQLAlchemy, Alembic |
| Queues | RabbitMQ with a dead-letter queue |
| Cache and tracing | Redis, LangSmith |
| Staff console | React, Vite, Tailwind CSS |
| Customer chat | HTML, CSS, JavaScript |
| Testing | Pytest, mock AI, SQLite |

## 🚀 Quick start

You need a **Supabase** project and a **Groq** API key. Gmail is only needed for email.

```bash
cp .env.example .env     # then fill it in
```

<details open>
<summary><b>🐳 Option A: Docker</b></summary>

```bash
docker compose up --build
docker compose run --rm api python -m app.auth you@example.com admin
```
</details>

<details>
<summary><b>⚡ Option B: uv (no Docker; Node.js 20+ required)</b></summary>

```bash
uv venv --python 3.12
uv pip install -r requirements.txt
cd frontend && npm ci && npm run build && cd ..
uv run --env-file .env python -m app.db
uv run --env-file .env python -m app.auth you@example.com admin
uv run --env-file .env python -m uvicorn app.main:app
```

Optional queue worker (needs RabbitMQ and `RABBITMQ_URL`), in a second terminal:

```bash
uv run --env-file .env python -m app.worker
```
</details>

> [!IMPORTANT]
> **Protect your Supabase tables** after the first setup and before adding real data. Run this in the SQL Editor, on a project used only for this app:
> ```sql
> do $$ declare t record; begin
>   for t in select tablename from pg_tables where schemaname = 'public' loop
>     execute format('alter table public.%I enable row level security', t.tablename);
>   end loop;
> end $$;
> ```

| Page | Address |
|---|---|
| 💬 Customer chat | http://localhost:8000 |
| 🖥️ Staff console | http://localhost:8000/console |
| 📘 API docs | http://localhost:8000/docs |

## 📧 Email flow

1. The listener checks unread Gmail every 15 seconds, for allowed senders only.
2. It skips automatic replies, mailing lists and no-reply addresses.
3. The message goes through the same workflow as web chat.
4. The reply is sent in the same email thread.
5. A failed send is retried up to 5 times while the app is running, then flagged in the Email log for a manual reply.

## 🛡️ Safeguards

- If a resolved question’s draft fails the quality check, the approved FAQ answer is sent instead.
- Follow-ups stay on the open ticket, so duplicates are avoided.
- While staff own a ticket, general FAQ questions are still answered.
- Tickets are saved before queueing, so a RabbitMQ outage doesn’t block chat.
- A queue message that fails twice moves to `dead_letter`.

## ⚙️ Configuration

| Variable | Purpose |
|---|---|
| `DATABASE_URL` | Supabase **Session pooler** string, starting `postgresql+psycopg://` |
| `GROQ_API_KEY` | Groq key |
| `GROQ_MODEL` | Default `openai/gpt-oss-120b` |
| `SECRET_KEY` | At least 32 random characters, used to sign logins |
| `GMAIL_ADDRESS` | Support inbox |
| `GMAIL_APP_PASSWORD` | Gmail app password (not your normal password) |
| `MAIL_ALLOWED_SENDERS` | Who gets auto-replies: comma-separated, `*` for everyone, empty for nobody |
| `REDIS_URL` | Rate limits and agent log; memory is used if unset |
| `LANGSMITH_TRACING`, `LANGSMITH_API_KEY` | Optional tracing. Sends customer messages to LangSmith |
| `RABBITMQ_URL` | Worker only; Docker sets it for you |

## 👥 Roles

| Role | Can do |
|---|---|
| 🔴 `admin` | Everything, including email controls and FAQ changes |
| 🟠 `agent` | Tickets, drafts, test chat and logs |
| ⚫ `customer` | Own conversations and orders |

Create any of them with `python -m app.auth EMAIL ROLE`.

## 🎫 Tickets

`Open` → `Assigned` → `In Progress` ⇄ `Pending Customer` / `Pending Internal Team` → `Resolved` → `Closed`

- General questions are answered without a ticket.
- Follow-ups join the open ticket. A clearly different problem gets its own.
- A repeat of a resolved issue in the same conversation reopens it.

| Department | Typical issues | Queue |
|---|---|---|
| Technical Support | Errors and crashes | `technical_support` |
| Billing & Payments | Duplicate or failed charges | `billing_payments` |
| Delivery & Logistics | Tracking and missing packages | `delivery_logistics` |
| Returns & Refunds | Refunds and damaged products | `returns_refunds` |
| Account Management | Passwords, locked accounts, subscriptions | `account_management` |

Greetings and thank-you messages are answered directly, without the AI steps.

## 📚 Knowledge and prompts

- **FAQs:** loaded from `data/faq_knowledge_base.xlsx` only when the table is empty. Edit them in the console afterwards.
- **Prompts:** `app/prompts/` (`triage.txt`, `response.txt`, `draft.txt`). Restart after editing.
- **Orders:** add rows to the `orders` table. Only the signed-in owner can see them.

## 📊 FAQ data

The workbook holds **16 FAQ entries** (question, answer, category, priority, tags) and **5 categories** (description, default priority, escalation team).

To try order lookup, add an order, create a `customer` account with the same email, sign in and ask about `A1001`:

```sql
insert into orders (id, customer_email, order_status, payment_status, delivery_status)
values ('A1001', 'customer@example.com', 'confirmed', 'paid', 'in transit');
```

## 🔌 API reference

| Method and path | Purpose | Access |
|---|---|---|
| `POST /login` | Sign in | Public |
| `POST /chat` | Send a customer message | Public or customer |
| `GET /conversations/{id}` | Messages and ticket status | Conversation holder |
| `POST /conversations/{id}/feedback` | Star rating | Conversation holder |
| `GET /me/conversations` | Past conversations | Signed in |
| `GET /admin/tickets`, `GET /admin/tickets/{id}` | List and view tickets | Staff |
| `POST /admin/tickets/{id}` | Reply, note, assign, change status | Staff |
| `POST /admin/tickets/{id}/draft` | AI reply draft | Staff |
| `POST /admin/chat`, `GET /admin/logs` | Test chat and agent log | Staff |
| `GET /admin/agents`, `/admin/feedback`, `/admin/audit` | Staff list, ratings, activity | Staff |
| `GET /admin/faq`, `GET /admin/mail` | FAQ list, listener status | Staff |
| `POST /admin/faq`, `PUT /admin/faq/{id}` | Add or edit FAQs | Admin |
| `POST /admin/mail/start`, `/stop`, `/admin/mail-test` | Email controls | Admin |

## 🗄️ Database tables

`users` · `conversations` · `messages` · `tickets` · `ticket_events` · `faq_entries` · `support_categories` · `orders` · `feedback` · `email_messages` · `audit_logs`

## 🔐 Security

- Passwords (8+ characters) are hashed with scrypt; logins expire after 8 hours.
- Role and conversation-ownership checks on the API.
- Per-minute limits: 15 chat messages, 5 sign-ins, 10 ratings per address.
- Order details are never sent by email, because sender addresses can be forged.
- Customer messages and FAQs are treated as data in the AI prompts.
- `.env` is excluded from Git.

## 🗂️ Project layout

```text
app/          API, agents, email listener, worker, prompts
frontend/     React staff console (Vite + Tailwind)
static/       Customer chat page
migrations/   Alembic database migrations
tests/        Automated tests
data/         FAQ workbook
```

## 🧪 Testing

Build the console first. Tests use a mock AI and SQLite.

```bash
uv run python -m pytest -q
```

## 🛠 Troubleshooting

| Problem | Check |
|---|---|
| Many questions go to the team | `GROQ_API_KEY`, `GROQ_MODEL` and the server log |
| No email replies | Listener started, sender allowed, message still unread |
| `/console` does not load | Run `npm run build` in `frontend/` |
| Sign-in fails | `SECRET_KEY` length, and that the account was created |

## ⚠️ Project status

This is a working prototype. Automated tests use a mock AI and SQLite. Before real use, test end to end with Groq, Gmail, Supabase and RabbitMQ, improve FAQ search and non-English ticket rules, add ticket notifications, strengthen fact checking, and verify LangSmith tracing with your key.