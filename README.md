# Course Catalog — team project

[![CI](https://github.com/alnlusm/course-catalog-team/actions/workflows/ci.yml/badge.svg)](https://github.com/alnlusm/course-catalog-team/actions/workflows/ci.yml)

A catalog of video courses. Guests browse courses and lesson lists, students enroll, watch lessons
with seeking, mark them as completed and get AI recommendations; the administrator manages courses
and uploads videos. Likes and enrollment counters update live over WebSocket.

FastAPI + PostgreSQL (REST, GraphQL, WebSocket) and Next.js 16. Team and roles — [docs/TEAM.md](docs/TEAM.md).

## Start

```bash
git clone https://github.com/alnlusm/course-catalog-team.git && cd course-catalog-team
cp .env.example .env
docker compose up --build
```

- site: http://localhost:3000
- API and Swagger: http://localhost:8000/docs
- public deployment: https://web-production-fb38c4ef.up.railway.app (API: https://api-production-7884487b.up.railway.app, Railway, `ENV=production`)

The first start applies migrations and loads demo data (12 courses, 3 courses with video lessons).
`docker compose down` keeps the data, `docker compose down -v` resets it.

## Demo accounts (local only)

| E-mail | Role | Password | What is there |
|--------|------|----------|---------------|
| admin@example.com | admin | admin-demo-password | /admin/courses |
| akbota@example.com | student | akbota-demo-pass | 3 courses, partial progress |
| aigerim@example.com | student | aigerim-demo-pass | 2 courses |
| asel@example.com | student | asel-demo-password | no enrollments |

With `ENV=production` there are no demo users: the administrator is created from `ADMIN_EMAIL` and `ADMIN_PASSWORD`.

## Checks

```bash
pip install httpx websockets
python check_all.py            # with the stack running: "141 of 141 as expected"
```

The script creates its own users `check-…@example.test`, can be run many times and reads `MAX_VIDEO_MB`.

## Without Docker

PostgreSQL with the role `catalog_app` / `change-me` and the database `course_catalog`.

```bash
cp .env.example api/.env
cd api
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
alembic upgrade head
python seed.py
uvicorn main:app --reload
```

```bash
cp .env.example web/.env.local
cd web
npm ci
npm run dev
```

## AI

`AI_MODE=mock` (default) works without a key and without network. For real answers set
`AI_MODE=live` and `OPENAI_API_KEY` in `.env`, then run `docker compose exec api python reindex.py`
to rebuild the embeddings with the OpenAI model.

## Documents

- [docs/PROPOSAL.md](docs/PROPOSAL.md) — extra features and plan
- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) — diagrams, permissions, decisions
- [docs/DEMO.md](docs/DEMO.md) — 7-minute demo script
- [docs/AI_USE.md](docs/AI_USE.md) — use of AI assistants
