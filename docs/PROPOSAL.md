# Proposal

## Extra features (FX-01)

A team of four needs 3 points. We chose three basic features, each worth 1 point:

| Feature | Why |
|---------|-----|
| Favorites | students often look at several courses before enrolling; a short list helps them decide |
| Tags and filter | the level filter is too coarse; tags like `python` or `security` help to find a topic |
| Similar courses | it reuses the embeddings from AI-05 and works in mock mode, so it is cheap and reliable |

We did not take an advanced feature: three finished basic ones are less risky than one large one.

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

## Architecture

```
browser ── public reads ──────────────▶ FastAPI :8000 ──▶ PostgreSQL
   │  └── WebSocket /ws?ticket=… ─────▶    ▲   └──▶ volume videos (/data/videos)
   └──▶ Next.js :3000 ── Bearer JWT ───────┘
        (Server Actions, Route Handlers for video)
```

## Pages and routes of the features

| Feature | Page | Route | Access |
|---------|------|-------|--------|
| Favorites | /favorites, button on /courses/[id], heart in the catalog | GET /favorites, PUT and DELETE /favorites/{courseId} | signed-in student |
| | | GET /students/{id}/favorites | owner, admin |
| Tags | chips on /courses, field in /admin/courses | GET /courses?tag=, GET /tags | all |
| | | PUT /courses/{id}/tags | admin |
| Similar courses | block on /courses/[id] | GET /courses/{id}/similar?limit=4 | all |

## Risks

- Video files are large: Next.js and proxies limit request bodies. We stream the body through a Route Handler and limit the size with `MAX_VIDEO_MB`.
- OpenAI may be unavailable or slow: mock mode, a 20 s timeout and 503 `ai-unavailable` keep the rest of the site working.
- Docker on members' laptops differs: CI runs the whole stack on every pull request.

## Plan by week

| Week | Akbota (Frontend) | Ernazar (Backend) | Taskyn (Data and Security) | Nadezhda (DevOps) |
|------|------|------|------|------|
| 12 | catalog filters, course page | lessons tables, CRUD | upload checks (SEC-14) | Dockerfiles, compose |
| 13 | lesson page, admin pages | progress, N+1 | WebSocket tickets | check_all for video |
| 14 | assistant, favorites | features API, seed | AI module, prompt | CI, docs |
| 15 | accessibility pass | fixes | production mode | deployment, demo |
