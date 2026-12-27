<div align="center">

# 🟠 Customer Support System

### AI-powered customer support with intelligent ticket management.

![Python](https://img.shields.io/badge/Python-3.11+-ea580c?style=for-the-badge&logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-000000?style=for-the-badge&logo=fastapi&logoColor=white)
![LangGraph](https://img.shields.io/badge/LangGraph-ea580c?style=for-the-badge)
![React](https://img.shields.io/badge/React-000000?style=for-the-badge&logo=react&logoColor=white)
![Supabase](https://img.shields.io/badge/Supabase-ea580c?style=for-the-badge&logo=supabase&logoColor=white)
![RabbitMQ](https://img.shields.io/badge/RabbitMQ-000000?style=for-the-badge&logo=rabbitmq&logoColor=white)

[About](#-about) · [Features](#-features) · [Architecture](#-architecture) · [Workflow](#-message-workflow) · [Quick Start](#-quick-start) · [Configuration](#️-configuration) · [Testing](#-testing) · [Troubleshooting](#-troubleshooting)

</div>

---

## 📖 About

**Customer Support System** is an AI-assisted customer support platform that automates common customer queries using a FAQ knowledge base and routes issues requiring human attention into department-based tickets.

It uses a LangGraph multi-agent workflow for issue classification, context retrieval, resolution, response generation, and quality assurance. Customers can interact through web chat or email, while support agents manage tickets and review AI-generated reply drafts through a staff console.

The system combines automated support, intelligent ticket routing, quality checks, and human-in-the-loop resolution in one workflow.

## ✨ Features

| 👤 Customer Experience | 🎧 Staff Console | 🤖 AI & Automation |
|---|---|---|
| Web chat and email support | Department-based ticket queues | FAQ-based automatic answers |
| View ticket status and past conversations | Ticket search, history and assignment | Intent, category, department and priority triage |
| Submit star ratings | Internal notes and agent replies | LangGraph multi-agent orchestration |
| Light and dark mode | AI reply drafts for agent review | Context retrieval from FAQs and recent messages |
| Account-based access to order details | FAQ editor and test chat | Response quality checks and duplicate-ticket protection |
| Conversation history | Email controls and activity logs | Automated resolution and human escalation |

## 🧭 System Architecture

```mermaid
flowchart TD
    A([Customer Interface<br/>Web Chat · REST API · Email]):::dark
    A --> B[Ticket Management Layer<br/>Creation · Validation · Classification]:::agent

    B --> C[Multi-Agent Orchestrator<br/>LangGraph]:::orchestrator

    subgraph AGENTS["AI Agent Workflow"]
        D[Triage Agent<br/>Intent · Category · Priority]:::agent
        E[Context Agent<br/>Customer · Order Lookup]:::agent
        F[Resolution Agent<br/>Finds Suitable Solution]:::agent
        G[Response Agent<br/>Drafts Customer Reply]:::agent
        H[Quality Assurance Agent<br/>Accuracy · Policy · Tone]:::quality

        D --> E --> F --> G --> H
    end

    C --> D
    H --> I{Decision Router}:::router

    I -->|Approved| J([Auto Resolution<br/>Reply to Customer]):::ok
    I -->|Needs Human| K([Human Escalation<br/>Agent Reviews Ticket]):::router

    J --> L[(Database · Logs · Monitoring)]:::dark
    K --> L

    L --- M[PostgreSQL · Redis · LangSmith · Audit Logs]:::dark

    classDef dark fill:#111,stroke:#ea580c,color:#fff
    classDef agent fill:#fff7ed,stroke:#ea580c,color:#111
    classDef orchestrator fill:#172554,stroke:#3b82f6,color:#fff
    classDef quality fill:#422006,stroke:#f59e0b,color:#fff
    classDef router fill:#ea580c,stroke:#111,color:#fff
    classDef ok fill:#166534,stroke:#111,color:#fff

    style AGENTS fill:#080808,stroke:#3b82f6,color:#fff
```

## 🧠 Message Workflow

1. **Ticket Management** — validate incoming requests, classify issues and create or update tickets when required.
2. **Triage Agent** — identify customer intent, issue category, department and priority.
3. **Context Agent** — retrieve relevant FAQs, recent messages and authorized customer or order information.
4. **Resolution Agent** — identify a suitable solution using the retrieved context.
5. **Response Agent** — generate a customer-facing response based on the proposed resolution.
6. **Quality Assurance Agent** — check response accuracy, policy compliance and tone, including unsupported claims; retry once if needed.
7. **Decision Router** — send approved responses automatically or escalate unresolved issues to the appropriate support team.

Greetings and thank-you messages are handled directly without invoking the AI workflow.

## 🎫 Ticket Lifecycle

`Open` → `Assigned` → `In Progress` ⇄ `Pending Customer` / `Pending Internal Team` → `Resolved` → `Closed`

- General questions are answered without creating tickets.
- Follow-up messages are attached to an existing open ticket.
- A clearly different issue creates a separate ticket.
- A resolved issue repeated in the same conversation can reopen its ticket.
- Issues requiring human attention are routed to the appropriate department.

### Department Queues

| Department | Typical Issues |
|---|---|
| Technical Support | Errors, crashes and technical problems |
| Billing & Payments | Duplicate or failed charges |
| Delivery & Logistics | Tracking and missing packages |
| Returns & Refunds | Refund requests and damaged products |
| Account Management | Passwords, locked accounts and subscriptions |
| Dead Letter | Failed or unprocessable queued tasks |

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

## 📧 Email Support

The Gmail listener allows customers to receive support through email using the same AI agent workflow as web chat.

- Checks unread emails periodically and processes authorized senders.
- Ignores automatic replies, mailing lists and no-reply addresses.
- Uses email headers to link follow-up messages to existing conversations.
- Sends approved AI responses in the same email thread.
- Routes unresolved issues to tickets for staff handling.
- Supports agent replies through the staff console.

**Limitations:** Attachments are not processed, and order details are not sent through email because sender addresses can be spoofed.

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

## ⚠️ Project Status

Customer Support System is a working prototype. Before real-world deployment, complete end-to-end testing with Groq, Gmail, Supabase and RabbitMQ; improve FAQ retrieval and multilingual ticket rules; add ticket notifications; strengthen fact checking; and make logs and rate limits persistent across restarts.

---

<div align="center">

**Built to automate customer support while keeping humans in control of complex cases.**

</div>
