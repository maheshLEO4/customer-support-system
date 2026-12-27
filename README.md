# Support system
1. `cp .env.example .env` and fill it in.
2. `docker compose up --build`
3. Create your admin: `docker compose run --rm api python -m app.auth you@example.com admin` (roles: admin, agent, customer).
4. Sign in at http://localhost:8000/console. API docs are at /docs.

Tests: `pytest` (mock LLM, SQLite).

Customer chat: / . Admin console: /console (test chat, agent log, email, tickets).

Orders: add rows to the `orders` table; only signed-in customers can see their own. Changing models: `alembic revision --autogenerate -m "..."`.

Differs from the brief: plain HTML pages (not React), own logins (not Supabase Auth), ticket replies and assignments live in `ticket_events`.

Console: React source is in `frontend/`. For development: `cd frontend && npm install && npm run dev`, then open http://localhost:5173/console/.
FAQs are seeded from the workbook only when the table is empty; after that, edit them in the console.
