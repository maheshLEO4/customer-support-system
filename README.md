# 🟠 Customer Support System

<div align="center">

## AI-powered support with intelligent ticket management.

![Python](https://img.shields.io/badge/Python-3.11+-ea580c?style=for-the-badge&logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-000000?style=for-the-badge&logo=fastapi&logoColor=white)
![LangGraph](https://img.shields.io/badge/LangGraph-ea580c?style=for-the-badge)
![React](https://img.shields.io/badge/React-000000?style=for-the-badge&logo=react&logoColor=white)
![Supabase](https://img.shields.io/badge/Supabase-ea580c?style=for-the-badge&logo=supabase&logoColor=white)
![RabbitMQ](https://img.shields.io/badge/RabbitMQ-000000?style=for-the-badge&logo=rabbitmq&logoColor=white)

[![About](https://img.shields.io/badge/About-ea580c?style=for-the-badge)](#-about)
[![Features](https://img.shields.io/badge/Features-111827?style=for-the-badge)](#-features)
[![Screens](https://img.shields.io/badge/Screens-ea580c?style=for-the-badge)](#️-screens)
[![Architecture](https://img.shields.io/badge/Architecture-111827?style=for-the-badge)](#-architecture)
[![API](https://img.shields.io/badge/API-ea580c?style=for-the-badge)](#-api-reference)

[![Security](https://img.shields.io/badge/Security-111827?style=for-the-badge)](#-security)
[![Quick Start](https://img.shields.io/badge/Quick_Start-ea580c?style=for-the-badge)](#-quick-start)
[![Configuration](https://img.shields.io/badge/Configuration-ea580c?style=for-the-badge)](#️-configuration)
[![Testing](https://img.shields.io/badge/Testing-111827?style=for-the-badge)](#-testing)
[![Troubleshooting](https://img.shields.io/badge/Troubleshooting-ea580c?style=for-the-badge)](#-troubleshooting)

</div>

---

## 📖 About

**Customer Support System** is an AI-powered customer support platform that answers common questions automatically and routes issues requiring human attention into department-based tickets.

It combines intelligent message handling, multi-agent orchestration, automated response generation, ticket management, and human-in-the-loop support.

Each message goes through five LangGraph agents:

| Step | Responsibility |
|---|---|
| 🔍 **Triage Agent** | Identifies issue, department and priority |
| 🗃️ **Context Agent** | Retrieves relevant FAQs, conversation history and authorized order details |
| 🧩 **Resolution Agent** | Determines whether to answer, clarify or escalate |
| ✍️ **Response Agent** | Generates a customer-facing reply |
| ✅ **Quality Assurance Agent** | Checks accuracy, policy and tone |

> 💡 A password reset question can receive an automatic answer, while a duplicate payment issue is routed to the Billing team.

## ✨ Features

| 👤 Customers | 🎧 Support Team | 🤖 Automation |
|---|---|---|
| Web chat and email support | Ticket search and department queues | FAQ-based automatic answers |
| Ticket status and history | Replies, internal notes and assignment | AI-generated reply drafts |
| Past conversations | FAQ management | Gmail listener with threaded replies |
| Star ratings and feedback | Test chat and agent logs | Duplicate-ticket protection |
| Light and dark mode | Ticket activity and audit logs | Automated response quality checks |

## 🖥️ Screens

| Screen | Description |
|---|---|
| 💬 **Customer Chat** | Quick questions, typing indicator, ticket status, sign-in, past conversations and feedback |
| 📊 **Overview** | Ticket counts, department queues, recent tickets, average ratings and comments |
| 🎫 **Tickets** | Search, department filters and status filters |
| 🗨️ **Ticket Detail** | Messages, replies, internal notes, status, assignee and ticket history |
| ✨ **AI Draft** | Accept and send, rewrite or generate a new draft with unsupported-claim warnings |
| 🧪 **Test Chat** | Sample questions, agent execution steps and live logs |
| 📚 **FAQ** | Search, add and edit FAQ entries |
| 📧 **Email** | Listener controls, test email and email activity logs |
| 🧾 **Activity Log** | Ticket and FAQ changes with user attribution |

## 🧭 Architecture

<div align="center">

```mermaid
flowchart TD
    A["Customer Interface<br/><br/>Web Dashboard · REST API · Email · Chat"]
    B["Ticket Management Layer<br/><br/>Ticket creation · Validation · Classification of input"]

    subgraph ORCH["Multi-Agent Orchestrator"]
        LG["LangGraph<br/><br/>Controls execution, state, routing and retries"]

        T["1. Triage Agent<br/>Intent, category, priority"]
        C["2. Context Agent<br/>Customer and order lookup"]
        R["3. Resolution Agent<br/>Finds suitable solution"]
        RP["4. Response Agent<br/>Drafts customer reply"]
        Q["5. Quality Assurance Agent<br/>Checks accuracy, policy and tone"]

        LG --> T
        LG --> C
        LG --> R
        LG --> RP
        LG --> Q
    end

    D{"Decision Router"}

    AUTO["Auto Resolution<br/><br/>Approved response sent to customer"]
    HUMAN["Human Escalation<br/><br/>Agent reviews and resolves ticket"]

    DB["Database · Logs · Monitoring<br/><br/>PostgreSQL · Audit logs"]

    A --> B --> ORCH --> D
    D -->|Approved| AUTO
    D -->|Needs a person| HUMAN
    AUTO --> DB
    HUMAN --> DB

    classDef dark fill:#0b1020,stroke:#3b82f6,color:#ffffff
    classDef agent fill:#101827,stroke:#26354b,color:#ffffff
    classDef quality fill:#2a210e,stroke:#f3b843,color:#ffffff
    classDef router fill:#ea580c,stroke:#111111,color:#ffffff
    classDef ok fill:#0b241c,stroke:#25c878,color:#ffffff

    class A,DB dark
    class B,LG,T,C,R,RP agent
    class Q quality
    class D,HUMAN router
    class AUTO ok

    style ORCH fill:#080f1c,stroke:#4c8dff,color:#ffffff
```

</div>

| Component | Responsibility |
|---|---|
| Customer Interface | Web dashboard, REST API, email and chat |
| Ticket Management Layer | Ticket creation, input validation and classification |
| Multi-Agent Orchestrator | LangGraph execution, state management, routing and retries |
| Triage Agent | Identifies intent, category and priority |
| Context Agent | Retrieves customer and order context |
| Resolution Agent | Finds suitable solutions |
| Response Agent | Generates customer-facing replies |
| Quality Assurance Agent | Checks accuracy, policy and tone |
| Decision Router | Chooses automatic resolution or human escalation |
| Database, Logs & Monitoring | PostgreSQL and audit logs |

**Department queues:** `technical_support` · `billing_payments` · `delivery_logistics` · `returns_refunds` · `account_management` · `dead_letter`



| Component | Responsibility |
|---|---|
| Customer Interface | Web chat, dashboard, REST API and email |
| Ticket Management Layer | Input validation, classification and ticket creation |
| Multi-Agent Orchestrator | LangGraph execution, state management, routing and retries |
| Triage Agent | Intent, category and priority |
| Context Agent | FAQ, conversation and customer context |
| Resolution Agent | Identifies suitable solutions and escalation requirements |
| Response Agent | Generates customer replies |
| Quality Assurance Agent | Checks accuracy, policy and tone |
| Decision Router | Routes approved responses or escalates to human agents |
| Database and Monitoring | PostgreSQL, application logs and audit records |

The quality assurance checks are rule-based. RabbitMQ handles department ticket queues and dead-letter processing.

**Department queues:**

`technical_support` · `billing_payments` · `delivery_logistics` · `returns_refunds` · `account_management` · `dead_letter`

## 🧰 Technology Stack

| Area | Technology |
|---|---|
| Backend API | Python, FastAPI |
| AI Workflow | LangGraph, LangChain, Groq (`openai/gpt-oss-120b`) |
| Database | Supabase PostgreSQL, SQLAlchemy, Alembic |
| Messaging | RabbitMQ, Dead-Letter Queue |
| Cache and Tracing | Redis, LangSmith |
| Staff Console | React, Vite, Tailwind CSS |
| Customer Chat | HTML, CSS, JavaScript |
| Testing | Pytest, Mock AI, SQLite |

## 🚀 Quick Start

### Prerequisites

- Python 3.12
- Node.js 20+
- Supabase project
- Groq API key
- Docker Compose (optional)
- Gmail credentials (optional, for email support)

Create your environment file:

```bash
cp .env.example .env
```

Configure the required environment variables before starting the application.

### 🐳 Option A: Docker

```bash
docker compose up --build
```

Create an admin account:

```bash
docker compose run --rm api python -m app.auth you@example.com admin
```

### ⚡ Option B: Local Setup with uv

```bash
uv venv --python 3.12
uv pip install -r requirements.txt
```

Build the frontend:

```bash
cd frontend
npm ci
npm run build
cd ..
```

Initialize the database:

```bash
uv run --env-file .env python -m app.db
```

Create an admin account:

```bash
uv run --env-file .env python -m app.auth you@example.com admin
```

Start the backend:

```bash
uv run --env-file .env python -m uvicorn app.main:app
```

### Optional Queue Worker

Start the worker in a separate terminal when RabbitMQ is configured:

```bash
uv run --env-file .env python -m app.worker
```

### Application URLs

| Page | URL |
|---|---|
| 💬 Customer Chat | http://localhost:8000 |
| 🖥️ Staff Console | http://localhost:8000/console |
| 📘 API Documentation | http://localhost:8000/docs |

> [!IMPORTANT]
> Enable Row Level Security (RLS) on your Supabase tables before adding real customer data. Review the access policies carefully. Enabling RLS alone does not automatically grant the intended access.

## 📧 Email Flow

The Gmail listener allows customers to receive support through email using the same AI workflow as web chat.

1. An admin starts the email listener.
2. The listener checks unread Gmail messages periodically.
3. Allowed senders and automatic-message filters are applied.
4. The message passes through the support agents.
5. The response is sent in the original email thread.
6. Issues requiring human attention create or update tickets.

Failed email sends are retried up to five times while the application is running. Persistent failures are recorded for manual handling.

**Limitations:** Attachments are not processed. Order details are not sent through email because sender addresses can be forged.

## 🛡️ Safeguards

- Failed quality checks prevent certain unsupported claims from reaching customers.
- Follow-up messages are attached to existing tickets when appropriate.
- Duplicate-ticket protection avoids unnecessary ticket creation.
- Tickets are saved before queueing, reducing the impact of RabbitMQ outages.
- Queue messages that repeatedly fail are routed to the dead-letter queue.
- Customer order information is restricted to authenticated owners.

## ⚙️ Configuration

| Variable | Purpose |
|---|---|
| `DATABASE_URL` | Supabase Session Pooler connection string using `postgresql+psycopg://` |
| `GROQ_API_KEY` | Groq API key |
| `GROQ_MODEL` | AI model; defaults to `openai/gpt-oss-120b` |
| `SECRET_KEY` | At least 32 random characters for signing login tokens |
| `GMAIL_ADDRESS` | Support inbox address |
| `GMAIL_APP_PASSWORD` | Gmail app password |
| `MAIL_ALLOWED_SENDERS` | Comma-separated allowed senders; `*` allows everyone, empty allows nobody |
| `REDIS_URL` | Rate limits and agent logs; in-memory fallback if unset |
| `LANGSMITH_TRACING` | Optional LangSmith tracing |
| `LANGSMITH_API_KEY` | LangSmith API key |
| `RABBITMQ_URL` | RabbitMQ connection URL for the queue worker |

> [!WARNING]
> LangSmith tracing can send customer messages to an external service. Enable it only when your data-handling requirements permit this.

## 👥 Roles

| Role | Permissions |
|---|---|
| 🔴 `admin` | All staff actions, FAQ management and email controls |
| 🟠 `agent` | Ticket management, reply drafts, test chat and logs |
| ⚫ `customer` | Own conversations and authorized order information |

Create an account:

```bash
python -m app.auth EMAIL ROLE
```

## 🎫 Ticket Lifecycle

`Open` → `Assigned` → `In Progress` ⇄ `Pending Customer` / `Pending Internal Team` → `Resolved` → `Closed`

- General questions are answered without creating tickets.
- Follow-up messages are attached to an existing open ticket.
- A clearly different issue creates a separate ticket.
- A resolved issue repeated in the same conversation can reopen its ticket.

| Department | Typical Issues | Queue |
|---|---|---|
| Technical Support | Errors, crashes and technical problems | `technical_support` |
| Billing & Payments | Duplicate or failed charges | `billing_payments` |
| Delivery & Logistics | Tracking and missing packages | `delivery_logistics` |
| Returns & Refunds | Refund requests and damaged products | `returns_refunds` |
| Account Management | Passwords, locked accounts and subscriptions | `account_management` |

Greetings and thank-you messages are handled directly without invoking the AI workflow.

## 📚 Knowledge Base & Prompts

- **FAQs:** Initially loaded from `data/faq_knowledge_base.xlsx` when the FAQ table is empty. Edit them later through the staff console.
- **Prompts:** Stored in `app/prompts/` (`triage.txt`, `response.txt`, `draft.txt`). Restart the application after changing them.
- **Orders:** Add records to the `orders` table. Order details are available only to the authenticated customer who owns them.

## 📊 FAQ Data

The workbook contains:

- 16 FAQ entries
- Question and answer fields
- Category and priority fields
- Tags for classification
- 5 support categories with descriptions, default priorities and escalation teams

To test order lookup, add an order and create a customer account with the same email address.

```sql
INSERT INTO orders
(id, customer_email, order_status, payment_status, delivery_status)
VALUES
('A1001', 'customer@example.com', 'confirmed', 'paid', 'in transit');
```

## 🔌 API Reference

| Method and Path | Purpose | Access |
|---|---|---|
| `POST /login` | Sign in | Public |
| `POST /chat` | Send customer message | Public or customer |
| `GET /conversations/{id}` | Messages and ticket status | Conversation holder |
| `POST /conversations/{id}/feedback` | Submit rating | Conversation holder |
| `GET /me/conversations` | Past conversations | Signed in |
| `GET /admin/tickets` | List tickets | Staff |
| `GET /admin/tickets/{id}` | View ticket | Staff |
| `POST /admin/tickets/{id}` | Reply, note, assign or change status | Staff |
| `POST /admin/tickets/{id}/draft` | Generate AI reply draft | Staff |
| `POST /admin/chat` | Test chat | Staff |
| `GET /admin/logs` | Agent logs | Staff |
| `GET /admin/agents` | Staff list | Staff |
| `GET /admin/feedback` | Customer ratings | Staff |
| `GET /admin/audit` | Activity records | Staff |
| `GET /admin/faq` | FAQ list | Staff |
| `GET /admin/mail` | Listener status | Staff |
| `POST /admin/faq` | Add FAQ | Admin |
| `PUT /admin/faq/{id}` | Edit FAQ | Admin |
| `POST /admin/mail/start` | Start listener | Admin |
| `POST /admin/mail/stop` | Stop listener | Admin |
| `POST /admin/mail-test` | Test email | Admin |

Interactive API documentation is available at `/docs`.

## 🗄️ Database Tables

`users` · `conversations` · `messages` · `tickets` · `ticket_events` · `faq_entries` · `support_categories` · `orders` · `feedback` · `email_messages` · `audit_logs`

## 🔐 Security

- Passwords are hashed using scrypt.
- Passwords must be at least 8 characters.
- Login sessions expire after 8 hours.
- Role-based access checks protect staff endpoints.
- Conversation ownership is verified before accessing customer data.
- Rate limits restrict excessive chat, login and feedback requests.
- Order details are never sent through email.
- Customer messages and FAQs are treated as data in AI prompts.
- `.env` is excluded from Git.

## 🗂️ Project Structure

```text
app/          API, agents, email listener, worker and prompts
frontend/     React staff console (Vite + Tailwind)
static/       Customer chat interface
migrations/   Alembic database migrations
tests/        Automated tests
data/         FAQ knowledge base workbook
docs/         Architecture documentation and images
```

## 🧪 Testing

Build the staff console before running the tests.

The test suite uses a mock AI and SQLite. It does not verify live Groq, Gmail, Supabase or RabbitMQ integrations.

```bash
uv run python -m pytest -q
```

## 🛠️ Troubleshooting

| Problem | What to Check |
|---|---|
| Many questions are escalated to staff | Verify `GROQ_API_KEY`, `GROQ_MODEL` and server logs |
| Email replies are not sent | Confirm listener is running, sender is allowed and message is unread |
| Staff console does not load | Run `npm run build` inside `frontend/` |
| Sign-in fails | Check `SECRET_KEY` and confirm the account exists |
| Tickets remain queued | Confirm RabbitMQ and the worker are running |

## ⚠️ Project Status

Customer Support System is a working prototype.

Before real-world deployment:

- Complete end-to-end testing with Groq, Gmail, Supabase and RabbitMQ.
- Improve FAQ retrieval and multilingual ticket handling.
- Add ticket notifications.
- Strengthen response fact-checking.
- Verify LangSmith tracing and data-handling settings.
- Review database access policies and deployment security.

---

<div align="center">

**AI-assisted customer support with intelligent ticket routing and human oversight.**

</div>
