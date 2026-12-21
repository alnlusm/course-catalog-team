# Course Catalog — team project

A catalog of courses with enrollment: guests browse courses, students register,
sign in and enroll, the administrator manages students and sees all enrollments.
Backend on FastAPI + PostgreSQL (REST and GraphQL), frontend on Next.js 16.

Team: Abilzhanova Akbota (Frontend), Alimkhan Ernazar (Backend), Kaltayev Taskyn (Data and Security),
Yaksheyeva Nadezhda (DevOps and checks).
Roles and requirement numbers — [docs/TEAM.md](docs/TEAM.md).

## Status

Stage 1 "Foundation and security" is done: registration, sign-in with a rate limit,
the access matrix of table 5.1 in REST and GraphQL, Problem Details for all errors,
validated catalog parameters, security headers, `check_all.py` (71 checks).
Docker, video, WebSocket and AI are the next stages.

## How to run (stage 1, without Docker)

PostgreSQL with the role `catalog_app` / `change-me` and the database `course_catalog`.

```bash
cp .env.example api/.env          # put a SECRET_KEY into it
cd api
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
alembic upgrade head
psql -h localhost -U catalog_app -d course_catalog -f seed.sql
python seed_users.py
fastapi dev main.py
```

```bash
cd web
npm ci
npm run dev
```

Addresses: http://localhost:3000 — the site, http://localhost:8000/docs — the API.

## Demo accounts (local only)

| E-mail | Role | Password |
|--------|------|----------|
| admin@example.com | admin | admin-demo-password |
| aigerim@example.com | student | aigerim-demo-pass |
| akbota@example.com | student | akbota-demo-pass |
| asel@example.com | student | asel-demo-password |

## Checks

With the API and the site running: `python check_all.py` → `71 of 71 as expected`.
The script creates its own users `check-…@example.test` and can be run many times.
