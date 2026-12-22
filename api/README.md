# course-catalog-api

Backend of the course catalog: FastAPI, SQLAlchemy, PostgreSQL, Alembic migrations, 
GraphQL on Strawberry, and JWT login with roles (Labs 4–9, "Advanced Web Technologies").

## How to run

You need Python 3.11 or newer and PostgreSQL 16 or newer.

Once, as the `postgres` superuser, create the role and the database:

```sql
CREATE ROLE catalog_app LOGIN PASSWORD 'change-me';
CREATE DATABASE course_catalog OWNER catalog_app;
```

Then, from the project folder:

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
cp .env.example .env               # Windows: copy .env.example .env
python -c "import secrets; print(secrets.token_hex(32))"
# put the printed value into .env: SECRET_KEY=<value>
alembic upgrade head
psql -h localhost -U catalog_app -d course_catalog -v ON_ERROR_STOP=1 -f seed.sql
python seed_users.py
fastapi dev main.py
```

REST docs: http://localhost:8000/docs (the Authorize button logs in). GraphiQL:
http://localhost:8000/graphql (the token goes into the Headers panel:
`{"Authorization": "Bearer <token>"}`).

Demo users (course passwords; a real project never publishes them):

| E-mail | Role | Password |
|--------|------|----------|
| admin@example.com | admin | admin-demo-password |
| aigerim@example.com | student (student 1) | aigerim-demo-pass |
| akbota@example.com | student (student 2) | akbota-demo-pass |
| asel@example.com | student (student 3) | asel-demo-password |

`seed.sql` also clears `users`: after it, always run `python seed_users.py`.

Checks (server running): `check_users.py` 4 of 4, `try_auth.py` 6 of 6,
`try_tokens.py` 9 of 9, `try_access.py` 14 of 14, `try_errors.py` 5 of 5,
`try_graphql_access.py` 9 of 9, `try_graphql.py` 8 of 8, `try_n_plus_1.py` 4 and 4.

## Access matrix

The codes come from `python try_access.py` (14 of 14 as expected). The "—" cell: the
administrator has no student profile, so there is nobody to enroll "for yourself".

| Request | Anonymous | Student | Administrator |
|---------|-----------|---------|---------------|
| `GET /courses` | 200 | 200 | 200 |
| `GET /me` | 401 | 200 | 200 |
| `GET /enrollments` | 401 | 403 | 200 |
| `POST /enrollments`, for yourself | 401 | 201 | — |
| `POST /enrollments`, for another | 401 | 403 | 201 |

## Open spots

Found by `scan_routes.py` and `scan_graphql.py`; not closed in this lab.

| Route or field | Verdict | How to close it |
|----------------|---------|-----------------|
| `GET /` | by design: a health message, no data | no need |
| `GET /courses` | by design: the catalog is public | no need |
| `GET /courses/{id}` | by design: one course of the public catalog | no need |
| `POST /courses/{id}/like` | a hole: an anonymous caller inflates the counter as much as they want | `CurrentUser`, one like per user (a likes table with a unique pair) |
| `POST /students` | a hole: anyone creates student profiles with any e-mail | admin only (`AdminUser`), or create the profile together with the account |
| `GET /students/{id}` | a hole: the profile comes with the e-mail, ids go in a row | `CurrentUser` + `can_access_student`, or hide `email` from others |
| `GET /students/{id}/enrollments` | a hole: anyone sees which courses a student takes | `CurrentUser` + `can_access_student` (self or admin) |
| `GET /stats/courses` | by design: only counts per course, no personal data | no need |
| GraphQL `courses` | by design: the public catalog | no need |
| GraphQL `course` | by design: one public course | no need |
| GraphQL `student` | partly a hole: the name and the course list are open; `email` is already closed | `IsAuthenticated` on the query, keep `IsSelfOrAdmin` on fields |
| GraphQL `enrollments` | a hole: all enrollments of all students without a token, while REST `GET /enrollments` is admin only | `IsAdmin`, the same rule as REST |
| GraphQL `Course.enrollments` | a hole: through a public course you reach who is enrolled | `IsAdmin` on the field (or return only a count) |
| GraphQL `Student.enrollments` | a hole: someone else's course list | `IsSelfOrAdmin` on the field |
| GraphQL `enroll` | a hole: an anonymous caller enrolls any student; in REST the same action is closed | move the check into `services.enroll(user, ...)` so both entrances share it |
| GraphQL `likeCourse` | a hole: the same as the REST like, and aliases allow up to 10 per request | `IsAuthenticated`, one like per user |

Who should see a student's profile and courses: the student and the administrator,
exactly like in the access matrix for enrollments. Today REST closes only
`/enrollments`, and GraphQL closes only `email`, so the same data leaks through the
other door — the scanners show it.

## Threat table

| Where | What can break | How it is covered | How I checked |
|-------|----------------|-------------------|---------------|
| The login form | the answer or its time reveals which e-mails are registered; password guessing | one text `Incorrect email or password` for any failure; `DUMMY_HASH` is verified when there is no user; Argon2id ~100 ms per try | `try_auth.py` 6 of 6; experiment 2: 107.4 vs 107.3 ms with the protection, 3.6 vs 98.8 ms without |
| Passwords and the key | a leaked table reveals passwords; a weak or committed key lets anyone sign tokens | `users.password_hash` is `$argon2id$v=19$m=65536,t=3,p=4$…` with its own salt; `SECRET_KEY` only in `.env` (in `.gitignore`), `Field(min_length=32)`, no default | `check_users.py` 4 of 4; experiment 1: no key → `Field required`, `short` → `at least 32 characters` |
| Token and role | a forged or edited token; a stale role inside a token | `jwt.decode` with `algorithms=["HS256"]`, `issuer`, `require exp/sub/iss`, 15 min; the role is read from `users` on every request | experiment 3: 9 of 9, with the signature check off 3 of 9 and `alg none` got in as admin; experiment 4: same token 200 → 403 right after `UPDATE role` |
| Permissions on objects | BOLA: a student touches someone else's data; forgotten routes; a GraphQL path around the check | `require_admin`, `can_access_student`, `IsSelfOrAdmin` on the field; scanners read `/openapi.json` | matrix 14 of 14; experiment 5: 13 of 14 without the owner check; experiment 6: 7 of 9 with only the path closed; scanners list 8 + 8 open spots |
| Cookie and Next.js | token stolen by a script; CSRF; a forged cookie opens a page | cookie `session`: HttpOnly, Secure, SameSite=Lax, Path=/, 900 s; `proxy.ts` (quick) + `verifySession()` next to the data (real, calls `/me`) | browser: `document.cookie` = `""`; experiment 7: a forged cookie → 307 and `GET /me 401`, without `verifySession()` → 200 |
| Logout and lifetime | a copied token keeps working after "Log out" | only the cookie is erased; the token lives at most 15 minutes | experiment 8: the copied token gave 200 on `/me` after logout |

Deliberately not closed:

- **Limiting login attempts.** I would keep the failed-attempt counter in a shared
  store (a database table or Redis), not in process memory: with several server
  processes each would count its own attempts. Count by IP and by e-mail together:
  a limit on a single e-mail alone lets an attacker lock someone else out by typing
  wrong passwords for their address. Price: one more read and write on every login.
- **The token after "Log out".** For this project I would add `token_version` to
  `users`: it goes into the token and is increased at logout, and `get_optional_user`
  compares them. We already read the user row on every request, so the price is one
  column and one comparison. A refresh token or a `jti` blacklist would need an extra
  table.

## Experiment log

| No. | Experiment | What I saw | Cause | How I fixed it |
|-----|------------|------------|-------|----------------|
| 1 | no key, a short key; two hashes of one password | no key: `secret_key Field required`; `SECRET_KEY=short`: `String should have at least 32 characters`. One password hashed twice: different strings (`argon2id`, `v=19`, `m=65536,t=3,p=4`, new salt), both pass `verify`, `wrong` fails; hash time 98 ms | `Field(min_length=32)` without a default: the app refuses to start rather than sign tokens with a known key like `"secret"`. The salt is inside the hash string. SHA-256 is too fast: billions of guesses per second | put the real key back. Argon2id is slow on purpose: 100 ms for a login, weeks for a brute force |
| 2 | login time with and without `DUMMY_HASH` | with: unknown 107.4 ms, known 107.3 ms. Without (early `return None`): unknown 3.6 ms, known 98.8 ms — about 27 times faster | without a user no hash was computed, so the time shows which e-mails exist even though the text is the same | `git restore auth.py`: a hash is verified in every case |
| 3 | nine forged tokens; signature check turned off | 9 of 9: all forgeries → 401 `Invalid or expired token`. With `verify_signature: False`: 3 of 9 — expired, another key, another issuer, no exp became 200; edited payload and `alg none` got in as `admin@example.com` | without the signature PyJWT also skips exp/iss/require; only `int("abc")` and the user lookup still worked. The token payload is just base64: I read `sub`, `iss`, `iat`, `exp` without a key, so no secrets go into it | `git restore security.py`. The most important protection is the signature with `algorithms=[...]`: without it anyone becomes admin |
| 4 | the role changes in the database, the token is the same | admin token: 200 → `UPDATE role='student'` → 403 → back → 200. Aigerim's token: 403 → admin → 200 → student → 403 | the role is read from `users` on every request, the token only says who | roles restored. Price: one SELECT per request. For rare dismissals the role could live in the token; for a bank — read it every time |
| 5 | the owner check in `POST /enrollments` removed | matrix 13 of 14: `POST /enrollments, for another` student = `201 (want 403)`. Aigerim enrolled student 2 (Abilzhanova Akbota) in web-security; nothing in the table says who did it | BOLA: `studentId` from the body was trusted. Here the token was genuine — the hole is in permissions, not in authentication like in experiment 3 | deleted the enrollment, `git restore main.py`, 14 of 14. To trace it: the request log + `sub` of the token |
| 6 | the path closed, not the field; the closed field not nullable | a) only `students` closed: 7 of 9, `student(2).email` showed `akbota@example.com`, enrollments `4 shown, 0 hidden`. b) `email: str` with the permission: 7 of 9, `{"data":{"student":null}}` — the name was lost; through enrollments `data: null`, path `["enrollments",2,"student","email"]` | other paths (`student(id)`, `enrollments → student`) reach the same type; a null in a non-null field climbs to the nearest nullable parent | `git restore graphql_api.py`: the protection sits on the field of the type, not on the query, and the field is `str \| None` |
| 7 | a forged cookie; protection only in `proxy.ts` | no cookie: 307 to /login, the API saw nothing. `session=forged.token.value`: 307 too, but the API log shows `GET /me 401`. Page without `verifySession()`: no cookie 307, forged cookie **200** with the "secret data" | `proxy.ts` only checks that a cookie exists; the real check is `verifySession()` asking the API | `git restore app/account/page.tsx` → 307 again. Every page with personal data must call `verifySession()` itself |
| 8 | the token after "Log out" | after logout the copied cookie value on `curl /me` gave `{"id":2,"email":"aigerim@example.com","role":"student","studentId":1}` | the server keeps no list of tokens; logout only deletes the cookie; the token is valid until `exp` (up to 15 min) | nothing to restore. "Log out" guarantees the browser forgets the token; it does not revoke a token already copied. Fix: short lifetime + refresh, or `token_version` |

## Decisions

- **The role is read from the database, not from the token.** We pay one SELECT on
  `users` per request (that is why `try_n_plus_1.py` shows 4 instead of 3). We get
  instant revocation: in experiment 4 the same token went from 200 to 403 right after
  the role changed, and a deleted user's token stops working at once.
- **The closed GraphQL field allows null and the permission is on the field.** One
  `Student` type is reached through `students`, `student(id)` and
  `enrollments → student`; a check on the field fires on every path, while a check on
  one query left two other doors open (experiment 6a). `str | None` keeps the rest of
  the answer: with `str` one hidden e-mail wiped the whole student or the whole list
  (experiment 6b).
- **`proxy.ts` is not enough.** It sees only that a cookie named `session` exists and
  cannot verify the signature without the API, so a made-up cookie passes it
  (experiment 7b gave 200). `verifySession()` next to the data sends the token to
  `/me`, where the signature, expiry and user are checked — a page that forgets it
  must fail closed, not open.

---

# Lab 8 report: GraphQL alongside REST

The numbers below are from Lab 8 (before login was added). After Lab 9
`try_n_plus_1.py` shows 4 instead of 3 SQL queries: the extra one is the user lookup
by the token, and the `students` query now needs an administrator's token.

### What changed in the API

- **REST errors are Problem Details.** The rules and their errors live in
  `services.py`: it commits, catches `IntegrityError`, looks up the constraint name
  and raises `ServiceError` with a code (`EMAIL_TAKEN`, `ALREADY_ENROLLED`,
  `COURSE_NOT_FOUND`, `STUDENT_NOT_FOUND`). `problem.py` turns the code into an
  answer with the content type `application/problem+json` and the fields `type`,
  `title`, `status`, `detail`, `instance`. The `type` field names the kind of error
  (`https://example.com/problems/already-enrolled`), so the client can switch on it.
  Starlette errors (unknown address, wrong method) use `about:blank`. `main.py`
  no longer knows about `HTTPException` or `IntegrityError`.
- **`/graphql`.** A Strawberry router next to REST, with the same database session
  per request (taken through `Depends(get_db)` in the context). Types `Course`,
  `Student`, `Enrollment`; queries `courses`, `course`, `students`, `student`,
  `enrollments`. A GET from a browser opens GraphiQL — an editor with hints and
  schema docs built from introspection; an ordinary client sends POST with JSON
  `{"query", "variables"}` and gets JSON back.
- **Mutations and `userErrors`.** `enroll(input: EnrollInput!)` and
  `likeCourse(id: ID!)` return a payload with the object and a `userErrors` list.
  An expected rule error (already enrolled, unknown course or student) comes in
  `data` with the same code as in `services.py`. Everything the client didn't
  foresee — a typo in the query, a bad argument, a server failure — comes in
  `errors`. Both cases have HTTP status 200.
- **`X-SQL-Queries` header.** `counter.py` counts SQL queries of each HTTP request
  (SQLAlchemy `before_cursor_execute` event + a `ContextVar`) and writes the number
  into a response header. It is how we see N+1 without reading the SQL log.
- **Protection.** Depth no more than 5 (`QueryDepthLimiter`), no more than 10
  aliases (`MaxAliasesLimiter`), `limit` must be 1..100 (`check_limit`), `id` must
  be a number (`parse_id`), the text of unexpected errors is hidden behind
  `Unexpected error.` (`MaskErrors`). Introspection is on by default and is turned
  off with `GRAPHQL_INTROSPECTION=false` in `.env` (restart the server after
  changing it).
- **New REST routes.** `GET /students/{id}` (404 `student-not-found` if missing) and
  `GET /students/{id}/enrollments`, used by the REST version of "My courses".

### Example queries

The "My courses" query (in the GraphiQL Variables panel: `{"id": "2"}`):

```graphql
query MyCourses($id: ID!) {
  student(id: $id) {
    name
    enrollments {
      id
      course { title credits level }
    }
  }
}
```

The `enroll` mutation (Variables:
`{"input": {"courseId": "web-security", "studentId": "3"}}`):

```graphql
mutation Enroll($input: EnrollInput!) {
  enroll(input: $input) {
    enrollment { id enrolledAt course { title } }
    userErrors { code message }
  }
}
```

The first time it succeeds:

```json
{"data": {"enroll": {"enrollment": {"id": "10", "enrolledAt": "2026-11-20T11:40:16.422855+05:00",
  "course": {"title": "Web Security Essentials"}}, "userErrors": []}}}
```

The same mutation again — a rule error inside `data`, status 200:

```json
{
  "data": {
    "enroll": {
      "enrollment": null,
      "userErrors": [
        {"code": "ALREADY_ENROLLED", "message": "Student is already enrolled in this course"}
      ]
    }
  }
}
```

### REST vs GraphQL comparison

The "My courses" screen of student 2; numbers from `measure.py`, starting data.

| Criterion | REST | GraphQL | Source |
|---|---|---|---|
| Requests and rounds per screen | 5 requests, 2 rounds (student + enrollments, then 3 courses) | 1 request, 1 round | `measure.py`, step 8 |
| Bytes in the responses | 1164 (full courses, names, dates) | 344 (only the fields asked for) | `measure.py`, step 8 |
| SQL queries per screen | 5 (1 per request) | 3 (with DataLoaders) | `measure.py`, `X-SQL-Queries` |
| SQL growth with more students | constant per route: the shape is known, one JOIN (`GET /enrollments` = 1) | without loaders 7 → 27 and 7 → 24 (3 → 20 students); with loaders 3 and 3 on both | `try_n_plus_1.py`, experiments 4–5 |
| Error in the query text | 404 for an unknown address, 422 for invalid parameters | 200, `data: null`, the message in `errors` with "Did you mean" | experiments 1 and 8 |
| Expected rule error (repeated enrollment) | 409, `application/problem+json`, type `.../already-enrolled` | 200, `userErrors[0].code = ALREADY_ENROLLED` | steps 1 and 4 |
| HTTP cache | GET by URL: browser, proxy and CDN can cache, ETag/Cache-Control work | POST to one URL: HTTP caches don't help; needs a client cache or persisted queries over GET | lecture section 14 |
| Protection from "expensive" queries | the route fixes the query and its limit; rate limit counts requests | the client builds the query: needs depth and alias limits, argument checks, error masking; 12 likes fit into one POST | experiments 6 and 7 |

**Conclusion.** For a screen that collects related data, like "My courses", GraphQL
is better: 1 request instead of 5, one round instead of two, 344 bytes instead of
1164, and with DataLoaders the SQL count stays 3 no matter how many students there
are. Public simple lists like `/courses` I would leave on REST: they are one SQL
query, they can be cached by URL, and errors come with honest HTTP statuses.
GraphQL also costs more to make safe: without protection one POST did 12 writes
and leaked SQL text to the client, so it only makes sense with the limits from
step 7.

### Experiment log

| # | Experiment | What I saw | Cause | How I fixed it |
|---|---|---|---|---|
| 1 | a typo in a field name, an argument name in `snake_case` | `titel`: status 200, `data: null`, `Cannot query field 'titel' on type 'Course'. Did you mean 'title', 'level', or 'likes'?`. `is_elective`: 200, `Unknown argument 'is_elective' on field 'Query.courses'. Did you mean 'isElective'?` | the engine validates the query against the schema before running it; Strawberry turns snake_case into camelCase in the schema. GraphQL reports errors in the body, not in the status | wrote `title` and `isElective`; the client must check `errors`, not the status |
| 2 | `\| None` removed from the `course` query, a nonexistent course | schema became `course(id: ID!): Course!`; `{ course(id: "nope") }` → `data: null`, `Cannot return null for non-nullable field Query.course.`; with aliases `a` (exists) and `b` (nope) the whole `data` was null, `a` was lost too | null propagation: a null in a non-null field goes up to the nearest nullable parent, here the whole `data` | put `\| None` back: `{"a": {"title": "API Design: REST vs GraphQL"}, "b": null}` |
| 3 | a mutation with the GET method | `GET /graphql?query={course...}` → 200 with data; `GET /graphql?query=mutation{likeCourse...}` → 400 `mutations are not allowed when using GET`; likes stayed 12 | GET must be safe: links can be opened, prefetched, cached; Strawberry accepts mutations only in POST | nothing to fix; restored data with `seed.sql` |
| 4 | `more_students.sql`: 3 and 20 students, the SQL counter | `GET /courses` → `x-sql-queries: 1`. 3 students: 7 and 7. 20 students: 27 and 24, status and speed in GraphiQL looked the same | lazy loading in resolvers: 1 + N (enrollments per student) + distinct courses = 1+3+3 and 1+20+6; second query 1+3+3 and 1+6+17 | step 6: DataLoaders → 3 and 3 on 20 students |
| 5 | a DataLoader batch function that doesn't sort rows by key | students query: `Received wrong number of results in dataloader, expected: 3, received: 6`. Enrollments query: no error, but enrollments 2, 4, 5, 6 showed someone else's course (2 → Backend Foundations instead of AI/LLM Integration) | the loader hands results out by position; with `ORDER BY id DESC` the 3 courses came in another order than the 3 keys, the length matched, so nothing complained. The silent case is worse | `git restore graphql_api.py`: rows are put into `groups` by `getattr(row, column.key)` and returned in key order |
| 6 | six dangerous queries without protection and with it | without: depth-6 cycle and 12 aliases executed (12 likes in one POST, 11 → 23, 24 SQL queries); `limit -1` and the 20-digit id returned psycopg errors with SQL text and parameters; `id "abc"` returned Python's `invalid literal for int()`. With: `'Cycle' exceeds maximum operation depth of 5`, `12 aliases found. Allowed: 10` (SQL queries: 0), `limit must be between 1 and 100`, `Invalid ID: 'abc'`, `Unexpected error.`; introspection still works | the client writes the query, so the server must limit it. Without protection the client learned the table and column names, SQL, parameters and that the server is Python/psycopg. REST hides it with a bare 500 | extensions + `check_limit`/`parse_id`/`should_mask`. Our own checks give a message the client can act on (`Invalid ID: 'abc'`), `Unexpected error.` doesn't. With `max_depth=2` the "My courses" query (depth 3) would break |
| 7 | introspection off, a typo in a field name | `__schema` → `GraphQL introspection has been disabled, but the requested query contained the field '__schema'.`; normal queries and try_graphql.py (8 of 8) work; `{ cours }` → `Did you mean 'course' or 'courses'?` | `DisableIntrospection` blocks only `__schema`/`__type`; validation hints still show real names | put `GRAPHQL_INTROSPECTION=true` back; access must be protected by permissions, not by hiding the schema |
| 8 | client failures: a typo, no `errors` check, the API stopped | typo: page 500, `Error [GraphQLRequestError]: Cannot query field 'titel' on type 'Course'...`. No check: `TypeError: Cannot destructure property 'student' of '(intermediate value)' as it is null.` API stopped: `TypeError: fetch failed` | GraphQL answers 200 even for errors, so `res.ok` is not enough; without the check the page sees `data: null` and fails on the consequence. When the API is down there is no answer at all | `git restore .` in course-catalog; `gql` keeps the `errors` check |

### Decisions

- **Rules in `services.py`.** The constraint names and their meaning are written in
  one place, and REST and GraphQL only translate the code: REST into a status and
  `type`, GraphQL into `userErrors`. If both layers checked everything, the same
  rule would be written twice and sooner or later the two copies would disagree
  (in experiments the same repeated enrollment gave `already-enrolled` in REST and
  `ALREADY_ENROLLED` in GraphQL from one `ServiceError`).
- **Loaders in `Context`.** A loader caches results by key; one loader for the whole
  app would keep old data after a like and could hand one user's data to another.
  `Context` is created for every request, so the cache lives only for one request.
  Rows are matched to keys by value because the database doesn't promise any
  order — experiment 5 showed that matching by position silently gives wrong
  courses.
- **Two layers of protection.** The cases we can foresee (`limit`, `id`) get a clear
  message the client can fix, like `Invalid ID: 'abc'`. Everything else may contain
  SQL or internal details, so `MaskErrors` replaces it with `Unexpected error.`,
  while the full traceback stays in the server window for the developer.
