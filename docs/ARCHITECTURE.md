# Architecture

```
browser ──(public reads, CORS)──────────────▶ FastAPI :8000 ──▶ PostgreSQL
   │                                             ▲
   └──▶ Next.js :3000 (Server Actions, cookie) ──┘  Authorization: Bearer <JWT>
```

The JWT lives only in the httpOnly cookie `session`; everything that needs sign-in
(like, enrollment, "My courses") goes through Next.js Server Actions or Server
Components, which add the `Authorization` header on the server.

## Permissions (table 5.1, stage 1 routes)

| Route | Access |
|-------|--------|
| GET /health, GET /courses, GET /courses/{id}, GET /stats/courses | all |
| POST /auth/register, POST /auth/login | all |
| GET /me, POST /courses/{id}/like | signed-in |
| POST /enrollments, DELETE /enrollments/{id} | owner, admin |
| GET /students/{id}, GET /students/{id}/enrollments | owner, admin |
| GET /enrollments, POST /students | admin |
| GraphQL courses, course, Course.enrolledCount | all |
| GraphQL me, likeCourse | signed-in |
| GraphQL student(id), Student.email, Student.enrollments, enroll | owner, admin |
| GraphQL students, enrollments, Course.enrollments | admin |

## Decisions

1. **403, not 404, for someone else's objects.** We chose 403: the ids of students
   and enrollments are sequential numbers, so hiding their existence gives little,
   and 403 tells the client clearly that the problem is permissions, not a typo.
   Rejected: 404, which is better when ids are secret (random UUIDs).
2. **Sign-in attempt counter in process memory** (`api/ratelimit.py`): 5 failures per
   15 minutes per e-mail, then 429 with `Retry-After`. Simple and fast. With two API
   instances each process counts separately, so the real limit becomes 5 × N; the fix
   is a shared store (a table or Redis). Limiting by a single e-mail lets an attacker
   lock someone else out, so a production version should also count by IP.
   Rejected: a DB table now — an extra write on every login for one instance.
3. **The role is read from the database on every request**, not from the token: a
   revoked admin loses access at once. Price: one SELECT per request.
4. **Registration in one transaction**: the student profile and the user are added
   together and committed once; if the e-mail is taken, nothing is left behind.
   E-mails are stored in lower case. Rejected: two separate commits.
5. **Validation errors in Problem Details**: 422 has `type .../validation-error` and a
   list `errors: [{field, message}]`, so the forms show messages next to the fields.
6. **CSP with a nonce from `proxy.ts`**: scripts run only with the nonce of the current
   response, `frame-ancestors 'none'`, `object-src 'none'`. Pages are rendered
   dynamically so that every response gets its own nonce. Rejected: `'unsafe-inline'`.

## Known limitations

Refresh tokens and token revocation, e-mail confirmation, several API instances —
out of scope (section 2). Docker, video, WebSocket and AI are the next stages.
