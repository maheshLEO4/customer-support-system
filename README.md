 <div align="center">

# 🟠 Customer Support System

### AI-powered support with intelligent ticket management.

![Python](https://img.shields.io/badge/Python-3.11+-ea580c?style=for-the-badge&logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-000000?style=for-the-badge&logo=fastapi&logoColor=white)
![LangGraph](https://img.shields.io/badge/LangGraph-ea580c?style=for-the-badge)
![React](https://img.shields.io/badge/React-000000?style=for-the-badge&logo=react&logoColor=white)
![Supabase](https://img.shields.io/badge/Supabase-ea580c?style=for-the-badge&logo=supabase&logoColor=white)
![RabbitMQ](https://img.shields.io/badge/RabbitMQ-000000?style=for-the-badge&logo=rabbitmq&logoColor=white)

[About](#-about) · [Features](#-features) · [Architecture](#-architecture) · [Quick Start](#-quick-start) · [Configuration](#️-configuration) · [Testing](#-testing) · [Troubleshooting](#-troubleshooting)

</div>

---

## 📖 About

**Customer Support System** is an AI-assisted customer support platform that answers common questions from a FAQ knowledge base and routes issues requiring human attention into department-based tickets. Customers can use web chat or email, while support agents manage tickets and review AI-generated reply drafts through a staff console.

It combines automated response generation, ticket routing, quality checks, and human-in-the-loop support in one workflow.

## ✨ Features

| 👤 Customer Experience | 🎧 Staff Console | 🤖 AI & Automation |
|---|---|---|
| Web chat and email support | Department ticket queues | FAQ-based automatic answers |
| View ticket status and past conversations | Ticket search, history, assignment and internal notes | Intent, category, department and priority triage |
| Submit star ratings | AI reply drafts for agent review | Context retrieval from FAQs and recent messages |
| Light and dark mode | FAQ editor and test chat with agent logs | Response quality checks and duplicate-ticket protection |
| Account-based access to order details | Email controls and activity logs | Gmail listener with threaded replies to allowed senders |

## 🧭 Architecture

```mermaid
flowchart TD
    A([Web Chat / Email]):::dark --> B[FastAPI]:::dark
    B --> C[Triage]:::agent --> D[Context]:::agent --> E[Resolution]:::agent --> F[Response]:::agent --> G[Quality Check]:::agent
    G --> H{Decision}:::router
    H -->|Answered| I([Reply to Customer]):::ok
    H -->|Needs a Person| J([Ticket]):::router
    J --> K[(PostgreSQL)]:::dark
    K --> L[Worker] --> M[[RabbitMQ Department Queues]]:::dark

    classDef dark fill:#111,stroke:#ea580c,color:#fff
    classDef agent fill:#fff7ed,stroke:#ea580c,color:#111
    classDef router fill:#ea580c,stroke:#111,color:#fff
    classDef ok fill:#166534,stroke:#111,color:#fff
```

**Queues:** `technical_support` · `billing_payments` · `delivery_logistics` · `returns_refunds` · `account_management` · `dead_letter`

## 🧠 Message Workflow

1. **Triage** — identify intent, issue category, department and priority.
2. **Context retrieval** — find relevant FAQs and recent messages; retrieve order details only for authenticated customers.
3. **Resolution** — answer the question, ask for clarification, or create/update a ticket.
4. **Response generation** — prepare a customer-facing reply.
5. **Quality check** — check for unsupported numbers and certain false promises; retry once if needed.
6. **Routing** — send the reply or route the issue to the appropriate ticket queue.

Greetings and thank-you messages are handled directly without invoking the AI workflow.

## 🎫 Ticket Lifecycle

`Open` → `Assigned` → `In Progress` ⇄ `Pending Customer` / `Pending Internal Team` → `Resolved` → `Closed`

- General questions are answered without creating tickets.
- Follow-up messages are attached to an existing open ticket.
- A clearly different issue creates a separate ticket.
- A resolved issue repeated in the same conversation can reopen its ticket.

| Department | Typical Issues |
|---|---|
| Technical Support | Errors, crashes and technical problems |
| Billing & Payments | Duplicate or failed charges |
| Delivery & Logistics | Tracking and missing packages |
| Returns & Refunds | Refund requests and damaged products |
| Account Management | Passwords, locked accounts and subscriptions |

## 🛠️ Technology Stack

| Area | Technology |
|---|---|
| Backend API | Python, FastAPI |
| AI workflow | LangGraph, LangChain, Groq (`openai/gpt-oss-120b`) |
| Database | Supabase PostgreSQL, SQLAlchemy, Alembic |
| Messaging queues | RabbitMQ with dead-letter queue |
| Staff console | React, Vite, Tailwind CSS |
| Customer chat | HTML, CSS, JavaScript |
| Testing | Pytest, mock AI, SQLite |

## 🚀 Quick Start

### Prerequisites

- A Supabase project
- A Groq API key
- Docker Compose **or** `uv` and Node.js 20+
- Gmail credentials only if email support is required

Create your environment file and configure the required values:

```bash
cp .env.example .env
```

### 🐳 Option A: Docker

```bash
docker compose up --build
docker compose run --rm api python -m app.auth you@example.com admin
```

### ⚡ Option B: Local Setup with uv

```bash
uv venv --python 3.12
uv pip install -r requirements.txt
cd frontend && npm ci && npm run build && cd ..
uv run --env-file .env python -m app.db
uv run --env-file .env python -m app.auth you@example.com admin
uv run --env-file .env python -m uvicorn app.main:app
```

### Optional Queue Worker

Start this in a separate terminal when RabbitMQ is configured:

```bash
uv run --env-file .env python -m app.worker
```

### Application URLs

| Page | URL |
|---|---|
| Customer chat | http://localhost:8000 |
| Staff console | http://localhost:8000/console |
| API documentation | http://localhost:8000/docs |

> [!IMPORTANT]
> **Enable Row Level Security (RLS) on your Supabase tables before adding real customer data.** Use the SQL Editor in a Supabase project dedicated to this application and review the required access policies. Enabling RLS alone does not create policies that grant the intended access.

## ⚙️ Configuration

| Variable | Purpose |
|---|---|
| `DATABASE_URL` | Supabase Session Pooler URL using `postgresql+psycopg://` |
| `GROQ_API_KEY` | API key for the Groq model provider |
| `GROQ_MODEL` | Model name; defaults to `openai/gpt-oss-120b` |
| `SECRET_KEY` | At least 32 random characters for signing login tokens |
| `GMAIL_ADDRESS` | Support inbox address |
| `GMAIL_APP_PASSWORD` | Gmail app password, not your normal account password |
| `MAIL_ALLOWED_SENDERS` | Comma-separated allowed senders; `*` allows everyone, empty allows nobody |
| `RABBITMQ_URL` | RabbitMQ connection URL for the queue worker; Docker configures it automatically |

## 👥 Roles

| Role | Permissions |
|---|---|
| `admin` | All staff actions, FAQ management and email controls |
| `agent` | Ticket management, reply drafts, test chat and logs |
| `customer` | Own conversations and authorized order information |

Create a user with:

```bash
python -m app.auth EMAIL ROLE
```

## 📚 Knowledge Base & Prompts

- **FAQs:** initially loaded from `data/faq_knowledge_base.xlsx` when the FAQ table is empty; edit them later through the staff console.
- **Prompts:** stored in `app/prompts/` (`triage.txt`, `response.txt`, `draft.txt`). Restart the app after changing them.
- **Orders:** add records to the `orders` table. Order details are available only to the authenticated customer who owns them and are not exposed through email.

## 🗂️ Project Structure

```text
app/          API, AI workflow, email listener, worker and prompts
frontend/     React staff console (Vite + Tailwind)
static/       Customer chat interface
migrations/   Alembic database migrations
tests/        Automated tests
data/         FAQ knowledge base workbook
```

## 🧪 Testing

Build the staff console before running the tests. The test suite uses a mock AI and SQLite, so it does not verify live Groq, Gmail, Supabase or RabbitMQ integrations.

```bash
uv run python -m pytest -q
```

## 🛠️ Troubleshooting

| Problem | What to Check |
|---|---|
| Many questions are escalated to staff | Verify `GROQ_API_KEY`, `GROQ_MODEL` and server logs |
| Email replies are not sent | Confirm the listener is running, the sender is allowed and the message is unread |
| Staff console does not load | Run `npm run build` inside `frontend/` |
| Sign-in fails | Check `SECRET_KEY` and confirm the user account exists |
| Tickets remain queued | Confirm RabbitMQ and the worker are running; current workers may only log queued tickets |

## ⚠️ Customer Support System Status

Customer Support System is a working prototype. Before real-world deployment, complete end-to-end testing with Groq, Gmail, Supabase and RabbitMQ; improve FAQ retrieval and multilingual ticket rules; add ticket notifications; strengthen fact checking; and make logs and rate limits persistent across restarts.

---

<div align="center">

**Built to automate routine support while keeping people in control of complex cases.**

</div>
