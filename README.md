<div align="center">

# 🟠 Support Desk

### Instant answers for everyday questions. Real people when it matters.

![Python](https://img.shields.io/badge/Python-3.11+-ea580c?style=for-the-badge&logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-000000?style=for-the-badge&logo=fastapi&logoColor=white)
![LangGraph](https://img.shields.io/badge/LangGraph-ea580c?style=for-the-badge)
![React](https://img.shields.io/badge/React-000000?style=for-the-badge&logo=react&logoColor=white)
![Supabase](https://img.shields.io/badge/Supabase-ea580c?style=for-the-badge&logo=supabase&logoColor=white)
![RabbitMQ](https://img.shields.io/badge/RabbitMQ-000000?style=for-the-badge&logo=rabbitmq&logoColor=white)

[About](#-about) · [Features](#-features) · [Architecture](#-architecture) · [Quick start](#-quick-start) · [Configuration](#%EF%B8%8F-configuration) · [Testing](#-testing) · [Troubleshooting](#-troubleshooting)

</div>

---

## 📖 About

**Support Desk** is a customer support system. It answers common questions automatically and passes problems that need a person to your team.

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

## 🧭 Architecture

```mermaid
flowchart TD
    A([Web chat / Email]):::dark --> B[FastAPI]:::dark
    B --> C[Triage]:::agent --> D[Context]:::agent --> E[Resolution]:::agent --> F[Response]:::agent --> G[Quality check]:::agent
    G --> H{Decision}:::router
    H -->|answered| I([Reply to customer]):::ok
    H -->|needs a person| J([Ticket]):::router
    J --> K[(PostgreSQL)]:::dark
    K --> L[Worker] --> M[[RabbitMQ department queues]]:::dark
    classDef dark fill:#111,stroke:#ea580c,color:#fff
    classDef agent fill:#fff7ed,stroke:#ea580c,color:#111
    classDef router fill:#ea580c,stroke:#111,color:#fff
    classDef ok fill:#166534,stroke:#111,color:#fff
```

**Queues:** `technical_support` · `billing_payments` · `delivery_logistics` · `returns_refunds` · `account_management` · `dead_letter`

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

## 📚 Knowledge and prompts

- **FAQs:** loaded from `data/faq_knowledge_base.xlsx` only when the table is empty. Edit them in the console afterwards.
- **Prompts:** `app/prompts/` (`triage.txt`, `response.txt`, `draft.txt`). Restart after editing.
- **Orders:** add rows to the `orders` table. Only the signed-in owner can see them.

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
