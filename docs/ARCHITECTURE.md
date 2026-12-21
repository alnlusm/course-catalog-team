# Architecture

```
browser ── public reads (CORS) ─────────▶ FastAPI :8000 ──▶ PostgreSQL 18
   │  └── WebSocket /ws?ticket=… ───────▶    ▲   └──▶ volume videos (/data/videos)
   └──▶ Next.js :3000 ── Bearer JWT ─────────┘
        Server Components, Server Actions,
        /api/lessons/[id]/video, /api/admin/lessons/[id]/video
```

The JWT lives only in the httpOnly cookie `session`. Everything that needs sign-in goes through
the Next.js server, which adds `Authorization: Bearer`. The browser talks to the API directly only
for the WebSocket (with a one-time ticket, not the JWT).

## ER diagram

```mermaid
erDiagram
    students ||--o{ enrollments : has
    courses ||--o{ enrollments : has
    students ||--o| users : "account of"
    courses ||--o{ lessons : contains
    lessons ||--o{ lesson_progress : marked
    students ||--o{ lesson_progress : marks
    courses ||--o| course_embeddings : "vector of"
    students ||--o{ favorites : keeps
    courses ||--o{ favorites : "kept in"
    courses ||--o{ course_tags : has
    tags ||--o{ course_tags : "used by"
```

## Permissions (table 5.1 with the extra features)

| Route | Access |
|-------|--------|
| GET /health, GET /courses, GET /courses/{id}, GET /stats/courses | all |
| GET /courses/{id}/lessons (drafts and file fields only for admin) | all |
| POST /auth/register, POST /auth/login | all |
| GET /me, POST /courses/{id}/like, GET /courses/{id}/progress, POST /ws/ticket, GET /ws | signed-in |
| GET /search, POST /ai/recommend, POST /ai/ask | signed-in |
| GET /lessons/{id}, GET /lessons/{id}/video | enrolled, admin; preview — signed-in |
| PUT /lessons/{id}/progress | enrolled student |
| POST /enrollments, DELETE /enrollments/{id}, GET /students/{id}, GET /students/{id}/enrollments | owner, admin |
| POST, PUT, DELETE /courses; POST /courses/{id}/lessons; PUT, DELETE /lessons/{id}; PUT /lessons/{id}/video | admin |
| GET /enrollments, POST /students | admin |
| **FX** GET /favorites, PUT and DELETE /favorites/{courseId} | signed-in student |
| **FX** GET /students/{id}/favorites | owner, admin |
| **FX** GET /tags, GET /courses?tag= | all |
| **FX** PUT /courses/{id}/tags | admin |
| **FX** GET /courses/{id}/similar | all |
| GraphQL courses, course, Course.lessons, lessonsCount, durationSeconds, enrolledCount | all |
| GraphQL me, likeCourse | signed-in |
| GraphQL student(id), Student.email, Student.enrollments, Enrollment.progress, enroll | owner, admin |
| GraphQL students, enrollments, Course.enrollments | admin |

## Decisions

1. **403, not 404, for someone else's objects.** Student and enrollment ids are sequential numbers,
   so hiding them gives little, and 403 tells the client the problem is permissions. Drafts are the
   exception: a lesson without a video gives 404 to non-admins, because for them it does not exist.
   Rejected: 404 everywhere, which is better when ids are secret (random UUIDs).
2. **Sign-in attempt counter in process memory** (`api/ratelimit.py`, 5 failures per 15 minutes per
   e-mail, then 429 with `Retry-After`). With two API instances each process counts separately and
   the real limit becomes 5 × N; the fix is a shared store (a table or Redis). The AI limit (10 per
   minute per user) works the same way and has the same limitation. Rejected: a table now — an extra
   write on every login for a single instance.
3. **WebSocket authorization with a one-time ticket.** The Next.js server calls `POST /ws/ticket` with
   the JWT from the cookie and gives the browser a random ticket (`secrets.token_urlsafe(32)`, 30 s,
   single use). The handshake also checks `Origin == FRONTEND_ORIGIN` against Cross-Site WebSocket
   Hijacking. The JWT is not put in the address because URLs end up in proxy logs, browser history
   and Referer headers, and the cookie is httpOnly, so JavaScript cannot read it anyway.
   Rejected: the JWT in the query string; a cookie on the API domain (another domain in deployment).
4. **Broadcasting with two API instances.** Connections live in the memory of one process
   (`api/events.py`), so an event from instance A does not reach clients of instance B. The fix is a
   shared channel: PostgreSQL `LISTEN/NOTIFY` (no new service) or Redis pub/sub; every instance
   publishes there after the commit and forwards what it receives to its own clients. We run one
   process (`uvicorn` without workers), as DEP-01 requires.
5. **Embeddings as `REAL[]` with cosine in Python.** 12–100 courses fit in memory, and the image stays
   the plain `postgres:18-alpine`. The vector is built from title, description and level and stored
   with the model name and a content hash, so `reindex.py` recomputes only outdated rows. With
   thousands of courses we would switch to pgvector and an index. Rejected: an external vector DB.
6. **Search threshold `SEARCH_MIN_SCORE=0.25`.** Measured in mock mode (256 dimensions):

   | Query | Best course | Score |
   |-------|-------------|-------|
   | containers and docker | DevOps with Docker | 0.47 |
   | How do I learn about embeddings? | AI/LLM Integration | 0.25 |
   | weather on Mars | (hash collision) | 0.20 |
   | cooking pasta recipes | (hash collision) | 0.12 |

   Real matches start at 0.25, hash collisions of unrelated words stay at or below 0.2, so 0.25 cuts
   them off. In live mode the threshold is read from the same variable and is re-checked with
   OpenAI vectors before the defense.
7. **Video upload and delivery.** The admin page sends the file to the Next.js Route Handler
   `/api/admin/lessons/[id]/video`, which checks the Origin and streams the body to `PUT /lessons/{id}/video`
   with the JWT (Server Actions have a 1 MB body limit, so they are not used for files). The API checks
   permissions before reading the body, reads `request.stream()` in chunks, detects the format by the
   signature (`ftyp` or `1A45DFA3`), writes a temporary file and renames it to `<uuid>.mp4`; on an error
   or a dropped connection the file is deleted. Delivery goes through `/api/lessons/[id]/video`, which
   passes `Range` on, so seeking works (206, 416). Files are kept in the named volume `videos`; with two
   API instances they need shared storage (a network volume or object storage), otherwise a file
   uploaded to one instance is missing on the other.
8. **CSP with a nonce from `proxy.ts`.** Scripts run only with the nonce of the current response,
   `frame-ancestors 'none'`, `object-src 'none'`, `connect-src` includes only the WebSocket address.
   Rejected: `'unsafe-inline'`.
9. **Production mode** (`ENV=production`): no /docs, /redoc, /openapi.json, no GraphQL introspection,
   no demo users; the first admin comes from `ADMIN_EMAIL` and `ADMIN_PASSWORD`.

## Known limitations

- The public deployment (DEP-05) runs on Railway: PostgreSQL and the videos are on persistent volumes; the database has no public address; secrets live only in Railway variables.
- Search in mock mode matches words, not meaning; meaning-based search needs `AI_MODE=live`.
- Rate limits and WebSocket connections are kept per process (decisions 2 and 4).
- `pip-audit` and `npm audit --omit=dev --audit-level=high` report no vulnerabilities at the time of writing.
