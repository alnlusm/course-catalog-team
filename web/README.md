# Course Catalog

Course catalog for "Advanced Web Technologies": Next.js (App Router), TypeScript, Tailwind CSS and shadcn/ui. Since Lab 5 the data comes from the FastAPI backend [course-catalog-api](https://github.com/alnlusm/course-catalog-api).

## How to run

Start the backend first, then the frontend.

**1. Backend** (folder `course-catalog-api`):

```bash
# Windows (PowerShell): .venv\Scripts\Activate.ps1
# macOS / Linux:        source .venv/bin/activate
fastapi dev main.py
```

**2. Frontend** (this folder). Create `.env.local` next to `package.json`:

```env
API_URL=http://localhost:8000
NEXT_PUBLIC_API_URL=http://localhost:8000
```

| Variable | Used by | Why |
| --- | --- | --- |
| `API_URL` | server code: `lib/courses.ts` (`getCourses`, `getCourse`) | visible only on the Next.js server |
| `NEXT_PUBLIC_API_URL` | Client Components: `ElectiveFilter`, `LikeButton`, `EnrollForm` | built into browser JavaScript, so it must never hold secrets |

`.env.local` is in `.gitignore` and is not committed.

```bash
npm install
npm run dev
```

Open http://localhost:3000 (exactly this origin: the backend allows only `http://localhost:3000`). Production build: `npm run build` (works with the backend off).

## Pages and requests

| Page | Who sends the request | Backend route | CORS |
| --- | --- | --- | --- |
| `/courses` | Next.js server (Server Component) | `GET /courses` | not needed |
| `/courses/[id]` | Next.js server (Server Component) | `GET /courses/{course_id}` | not needed |
| `/filter`, "Electives only" | browser (`ElectiveFilter`, SWR) | `GET /courses?is_elective=true` | needed |
| ♥ on a course page | browser (`LikeButton`) | `POST /courses/{course_id}/like` | needed |
| enrollment form on a course page | browser (`EnrollForm`) | `POST /enrollments`, JSON body | needed + preflight |

## Project structure

```
app/
  layout.tsx            root layout with NavBar
  page.tsx              "/"
  about/page.tsx        "/about"
  filter/page.tsx       "/filter"
  courses/
    page.tsx            "/courses"
    error.tsx           backend unavailable or answered with an error (retry)
    not-found.tsx       backend answered 404
    [id]/
      page.tsx          "/courses/:id"
      loading.tsx       while the course is loading
components/
  NavBar.tsx            navigation (Server Component)
  CourseCard.tsx        course card (Server Component, shadcn Card + Button)
  LikeButton.tsx        like, POST to the backend (Client Component)
  EnrollForm.tsx        enrollment form, POST with JSON (Client Component)
  ElectiveFilter.tsx    "Electives only" filter with SWR (Client Component)
  ui/button.tsx         shadcn/ui Button
  ui/card.tsx           shadcn/ui Card
lib/
  courses.ts            types Course, Enrollment; getCourses() / getCourse() call the API
  utils.ts              cn() helper (shadcn/ui)
```

## Labs

- **Lab 1** — routes `/`, `/about`, `/courses`, `/courses/[id]`; Server and Client Components; `loading.tsx`, `not-found.tsx`.
- **Lab 2** — shadcn/ui `Card` and `Button` in `CourseCard`, responsive grid (1 / 2 / 3 / 4 columns), hover effects, pastel pink theme.
- **Lab 5** — data from FastAPI (`cache: "no-store"`, `res.ok` check, 404 → `undefined`), `error.tsx` with `retry`, `/filter` with SWR, the like and the enrollment form go to the backend.

## Decisions

**Why `generateStaticParams` was removed from `/courses/[id]`.** In Lab 1 the data was a mock function, so prebuilding the six course pages was free. Now the course list belongs to the backend: `generateStaticParams` called the API during `npm run build`, and with the backend off the build failed with `TypeError: fetch failed ... ECONNREFUSED 127.0.0.1:8000`. Prebuilt pages would also show stale likes, so the course page is now rendered on every request (`ƒ` in the build table) and the build passes without the backend.

**Why the like gets by without a preflight and the enrollment doesn't.** The like is a `POST` with no body and no custom headers, which the browser treats as a "simple" request: it sends it right away and only checks `access-control-allow-origin` in the response. The enrollment sends JSON with `Content-Type: application/json`, which is not a "simple" content type, so the browser first asks the server with `OPTIONS` (preflight) whether this origin, method and header are allowed. The answer is cached for 600 seconds (`access-control-max-age: 600`), so the second submission goes without `OPTIONS`.

## Breakage journal

All breakages were made one at a time in `course-catalog-api/main.py` (breakage 4 — in the frontend address), checked with DevTools open and Disable cache on, and rolled back with `git restore`. The actions each time: open `/filter`, click ♥ on `/courses/web-security`, submit the form with the name Aigerim, open `/courses`.

### Breakage 1: CORS removed entirely

- What I did: commented out the whole `app.add_middleware(CORSMiddleware, ...)` block.
- Console: `Access to fetch at 'http://localhost:8000/courses' from origin 'http://localhost:3000' has been blocked by CORS policy: No 'Access-Control-Allow-Origin' header is present on the requested resource.` The same for `/courses/web-security/like`; for the form: `Response to preflight request doesn't pass access control check: No 'Access-Control-Allow-Origin' header is present on the requested resource.`
- Network: `GET courses` — CORS error; `POST like` — CORS error; `OPTIONS enrollments` — 405, `POST enrollments` not sent. Backend log: `GET /courses 200 OK`, `POST /courses/web-security/like 200 OK`, `OPTIONS /enrollments 405 Method Not Allowed`. `/courses` page works.
- Cause: without `CORSMiddleware` the server sends no `access-control-allow-origin`, so the browser hides the responses from JavaScript. The server still executed the requests (the like was counted on the server), and requests from the Next.js server are not affected by CORS.
- How I found it: step 3 (no `access-control-allow-origin` in Response Headers) and step 4 (OPTIONS → 405 means CORS is not connected at all).

### Breakage 2: trailing slash in the origin

- What I did: `allow_origins=["http://localhost:3000"]` → `allow_origins=["http://localhost:3000/"]`.
- Console: on `/filter` and for ♥ the same `No 'Access-Control-Allow-Origin' header is present on the requested resource`; for the form `Response to preflight request doesn't pass access control check: No 'Access-Control-Allow-Origin' header is present on the requested resource.`
- Network: `GET courses` — CORS error; `POST like` — CORS error; `OPTIONS enrollments` — 400, `POST enrollments` not sent. Preflight by hand with curl: 400, body `Disallowed CORS origin`. `/courses` page works.
- Cause: an origin is scheme + host + port without a path; `"http://localhost:3000/"` matches no real origin, so no one gets permission.
- How I found it: step 4 — OPTIONS answers 400, not 405, so CORS is connected but the origin is rejected; the curl body names it.

### Breakage 3: `allow_methods` removed

- What I did: deleted the line `allow_methods=["*"],`.
- Console: no errors on `/filter` and for ♥; for the form `Response to preflight request doesn't pass access control check: It does not have HTTP ok status.`
- Network: `GET courses` — 200; `POST like` — 200 (likes 21 → 22); `OPTIONS enrollments` — 400 with `access-control-allow-origin: http://localhost:3000` and `access-control-allow-methods: GET`, `POST enrollments` not sent. curl body: `Disallowed CORS method`.
- Cause: by default only `GET` is allowed, so the preflight for `POST /enrollments` is rejected. The like still works because it is a simple request with no preflight, and the method list is only checked in a preflight.
- How I found it: step 3 — `access-control-allow-origin` is present and correct, so the origin is fine; step 4 — OPTIONS → 400 with `allow-methods: GET` points at the methods.

### Breakage 4: a different origin (127.0.0.1)

- What I did: `main.py` unchanged; added `allowedDevOrigins: ["127.0.0.1"]` to `next.config.ts` (temporarily) and opened the frontend at `http://127.0.0.1:3000/filter`.
- Console: `Access to fetch at 'http://localhost:8000/courses' from origin 'http://127.0.0.1:3000' has been blocked by CORS policy: No 'Access-Control-Allow-Origin' header is present on the requested resource.`
- Network: `GET courses` — CORS error; backend log `GET /courses 200 OK`. The course page `/courses/web-security` opens normally (its data comes from the Next.js server).
- Cause: for the browser `localhost` and `127.0.0.1` are different hosts, so `http://127.0.0.1:3000` is a different origin that is not in `allow_origins`.
- How I found it: step 3 — the Origin in Request Headers (`http://127.0.0.1:3000`) does not match the allowed one (`http://localhost:3000`).

### Breakage 5: a Python error that looks like CORS

- What I did: in `list_courses`, `p["offset"]` → `p["ofset"]` (first occurrence).
- Console: on `/filter` — `No 'Access-Control-Allow-Origin' header is present on the requested resource`, the same text as in breakage 1.
- Network: `GET courses` — CORS error; `POST like` — 200; `OPTIONS enrollments` — 200, `POST enrollments` — 201 ("Enrollment number: 1"). `/courses` shows `error.tsx` ("Something went wrong"). Backend terminal: `GET /courses HTTP/1.1 500 Internal Server Error` and the traceback `File "main.py", line 42, in list_courses ... KeyError: 'ofset'`.
- Cause: an unhandled exception gives a 500 response that is produced outside `CORSMiddleware`, so it has no `access-control-*` headers, and the browser reports it as a CORS error. CORS settings are fine.
- How I found it: step 5 — the traceback in the FastAPI terminal; also `/courses` (requested by the Next.js server, no CORS involved) is broken too, so the cause is not CORS.
