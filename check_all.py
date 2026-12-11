import os
import secrets
import sys

import httpx

API = os.environ.get("API_URL", "http://localhost:8000")
WEB = os.environ.get("WEB_URL", "http://localhost:3000")
PROBLEM = "application/problem+json"
PASSWORD = "check-password-long-enough"

PUBLIC = {
    ("GET", "/"),
    ("GET", "/health"),
    ("POST", "/auth/register"),
    ("POST", "/auth/login"),
    ("GET", "/courses"),
    ("GET", "/courses/{course_id}"),
    ("GET", "/stats/courses"),
    ("GET", "/graphql"),
    ("POST", "/graphql"),
}

results = []


def check(title: str, ok: bool, fact: object = "") -> None:
    results.append(bool(ok))
    print(f"{"ok  " if ok else "FAIL"} {title:<62} {fact}")


def api(method: str, path: str, token: str | None = None, **kwargs) -> httpx.Response:
    headers = kwargs.pop("headers", {})
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return httpx.request(method, API + path, headers=headers, timeout=20, **kwargs)


def is_problem(response: httpx.Response, slug: str | None = None) -> bool:
    kind = response.headers.get("content-type", "")
    if not kind.startswith(PROBLEM):
        return False
    return slug is None or response.json().get("type", "").endswith("/" + slug)


def unique_email() -> str:
    return f"check-{secrets.token_hex(4)}@example.test"


def register(email: str, name: str = "Check User", password: str = PASSWORD):
    body = {"email": email, "name": name, "password": password}
    return api("POST", "/auth/register", json=body)


def login(email: str, password: str) -> httpx.Response:
    return api("POST", "/auth/login", data={"username": email, "password": password})


def gql(query: str, token: str | None = None) -> dict:
    return api("POST", "/graphql", token, json={"query": query}).json()


def gql_error(answer: dict) -> str:
    errors = answer.get("errors") or [{}]
    return errors[0].get("message", "")


print("== health and catalog (FR-01, API-01, API-02)")
r = api("GET", "/health")
check("GET /health - 200 ok", r.status_code == 200 and r.json() == {"status": "ok"}, r.status_code)
r = api("GET", "/courses")
check("GET /courses - 200", r.status_code == 200, r.status_code)
check("X-Total-Count header is present", "x-total-count" in r.headers, r.headers.get("x-total-count"))
r = api("GET", "/courses", params={"level": "x"})
check("level=x - 422 Problem Details", r.status_code == 422 and is_problem(r), r.status_code)
check("422 has errors list with the field", any(e["field"] == "level" for e in r.json().get("errors", [])), r.json().get("errors"))
r = api("GET", "/courses", params={"sort": "x"})
check("sort=x - 422", r.status_code == 422 and is_problem(r), r.status_code)
r = api("GET", "/courses", params={"page_size": 101})
check("page_size=101 - 422", r.status_code == 422, r.status_code)
r = api("GET", "/courses", params={"page": 0})
check("page=0 - 422", r.status_code == 422, r.status_code)
r = api("GET", "/courses", params={"page_size": 2})
check("page_size=2 returns 2 courses", len(r.json()) == 2, len(r.json()))
r = api("GET", "/courses", params={"level": "beginner"})
check("level=beginner returns only beginner", all(c["level"] == "beginner" for c in r.json()), len(r.json()))
r = api("GET", "/courses/no-such-course")
check("unknown course - 404 course-not-found", r.status_code == 404 and is_problem(r, "course-not-found"), r.status_code)
r = api("DELETE", "/courses")
check("wrong method - 405 Problem Details", r.status_code == 405 and is_problem(r), r.status_code)

print("== registration (FR-03, SEC-02)")
email_a = unique_email()
r = register(email_a)
check("register - 201 with a token", r.status_code == 201 and "access_token" in r.json(), r.status_code)
token_a = r.json().get("access_token")
r = register(email_a)
check("same e-mail again - 409 email-taken", r.status_code == 409 and is_problem(r, "email-taken"), r.status_code)
r = register(email_a.upper())
check("same e-mail in upper case - 409", r.status_code == 409, r.status_code)
r = register(unique_email(), password="x" * 14)
check("password of 14 characters - 422", r.status_code == 422 and is_problem(r), r.status_code)
r = register(unique_email(), password="x" * 15)
check("password of 15 characters - 201", r.status_code == 201, r.status_code)
r = register(unique_email(), password="x" * 129)
check("password of 129 characters - 422", r.status_code == 422, r.status_code)
r = register(unique_email(), name="A")
check("name of one character - 422", r.status_code == 422, r.status_code)
email_rejected = unique_email()
register(email_rejected, password="short")
r = login(email_rejected, "short")
check("rejected registration leaves no account", r.status_code == 401, r.status_code)
r = api("GET", "/me", token_a)
me_a = r.json()
check("new user is a student with a profile", me_a.get("role") == "student" and me_a.get("studentId"), me_a.get("role"))
check("/me has no password hash", "passwordHash" not in r.text and "argon2" not in r.text, "")

print("== sign-in (FR-04, SEC-03)")
r = login(email_a.upper(), PASSWORD)
check("login with the e-mail in another case - 200", r.status_code == 200, r.status_code)
wrong_password = login(email_a, "wrong-password-123")
wrong_email = login(unique_email(), "wrong-password-123")
check("wrong password - 401", wrong_password.status_code == 401, wrong_password.status_code)
check("wrong e-mail and wrong password - same answer", wrong_password.json()["detail"] == wrong_email.json()["detail"], wrong_email.json()["detail"])
check("401 has WWW-Authenticate: Bearer", wrong_password.headers.get("www-authenticate") == "Bearer", "")
locked = unique_email()
codes = [login(locked, "wrong-password-123").status_code for _ in range(6)]
check("6 wrong attempts - 429 on the sixth", codes == [401] * 5 + [429], codes)
r = login(locked, "wrong-password-123")
check("429 has Retry-After and type rate-limited", "retry-after" in r.headers and is_problem(r, "rate-limited"), r.headers.get("retry-after"))
r = api("GET", "/me", "abc.def.ghi")
check("garbage token - 401", r.status_code == 401 and is_problem(r), r.status_code)

print("== access matrix (SEC-01, table 5.1)")
token_b = register(unique_email(), name="Other Student").json()["access_token"]
me_b = api("GET", "/me", token_b).json()
admin = login("admin@example.com", "admin-demo-password").json()["access_token"]
sid_a, sid_b = me_a["studentId"], me_b["studentId"]

for method, path, guest, own, other, adm in [
    ("GET", f"/students/{sid_a}", 401, 200, 403, 200),
    ("GET", f"/students/{sid_a}/enrollments", 401, 200, 403, 200),
    ("GET", "/enrollments", 401, 403, 403, 200),
    ("GET", "/me", 401, 200, 200, 200),
]:
    got = [api(method, path, t).status_code for t in (None, token_a, token_b, admin)]
    check(f"{method} {path}: guest, owner, other, admin", got == [guest, own, other, adm], got)

r = api("POST", "/students", json={"name": "No Token", "email": unique_email()})
check("POST /students guest - 401", r.status_code == 401, r.status_code)
r = api("POST", "/students", token_a, json={"name": "Student Try", "email": unique_email()})
check("POST /students student - 403", r.status_code == 403 and is_problem(r), r.status_code)
r = api("POST", "/students", admin, json={"name": "Admin Made", "email": unique_email()})
check("POST /students admin - 201", r.status_code == 201, r.status_code)
r = api("POST", "/courses/api-design/like")
check("like as guest - 401", r.status_code == 401, r.status_code)
r = api("POST", "/courses/api-design/like", token_a)
check("like signed in - 200", r.status_code == 200, r.status_code)
r = api("POST", "/courses/no-such-course/like", token_a)
check("like unknown course - 404", r.status_code == 404 and is_problem(r, "course-not-found"), r.status_code)

print("== enrollments (FR-02, FR-06)")
body = {"courseId": "web-security", "studentId": sid_a}
r = api("POST", "/enrollments", json=body)
check("enroll as guest - 401", r.status_code == 401, r.status_code)
r = api("POST", "/enrollments", token_b, json=body)
check("enroll someone else - 403", r.status_code == 403, r.status_code)
r = api("POST", "/enrollments", token_a, json=body)
check("enroll yourself - 201", r.status_code == 201, r.status_code)
enrollment_id = r.json().get("id")
r = api("POST", "/enrollments", token_a, json=body)
check("enroll again - 409 already-enrolled", r.status_code == 409 and is_problem(r, "already-enrolled"), r.status_code)
r = api("POST", "/enrollments", token_a, json={"courseId": "nope", "studentId": sid_a})
check("enroll in unknown course - 404", r.status_code == 404 and is_problem(r, "course-not-found"), r.status_code)
r = api("DELETE", f"/enrollments/{enrollment_id}", token_b)
check("cancel someone else's enrollment - 403", r.status_code == 403, r.status_code)
r = api("DELETE", f"/enrollments/{enrollment_id}", token_a)
check("cancel own enrollment - 204", r.status_code == 204, r.status_code)
r = api("DELETE", f"/enrollments/{enrollment_id}", token_a)
check("cancel again - 404 enrollment-not-found", r.status_code == 404 and is_problem(r, "enrollment-not-found"), r.status_code)

print("== every non-public route needs a token (QA-03)")
paths = api("GET", "/openapi.json").json()["paths"]
open_routes = []
for path, methods in paths.items():
    for method in methods:
        if (method.upper(), path) in PUBLIC:
            continue
        url = path.replace("{course_id}", "api-design").replace("{student_id}", "1").replace("{enrollment_id}", "1")
        status = api(method.upper(), url, json={}).status_code
        if status != 401:
            open_routes.append(f"{method.upper()} {path}={status}")
check("all routes outside PUBLIC give 401 without a token", not open_routes, open_routes or len(paths))

print("== GraphQL permissions (SEC-01, SEC-09)")
check("courses with enrolledCount - open", "errors" not in gql("{ courses(limit: 2) { id enrolledCount } }"), "")
answer = gql("{ courses(limit: 1) { enrollments { id } } }")
check("Course.enrollments as guest - error", "Admin role required" in gql_error(answer), gql_error(answer))
answer = gql("{ enrollments { id } }", token_a)
check("enrollments as student - error", "Admin role required" in gql_error(answer), gql_error(answer))
check("enrollments as admin - data", "errors" not in gql("{ enrollments(limit: 2) { id } }", admin), "")
answer = gql(f'{{ student(id: "{sid_a}") {{ name }} }}')
check("student(id) as guest - error", "Authentication required" in gql_error(answer), gql_error(answer))
answer = gql(f'{{ student(id: "{sid_a}") {{ name }} }}', token_b)
check("someone else's student(id) - access error", "Not allowed" in gql_error(answer), gql_error(answer))
answer = gql(f'{{ student(id: "{sid_a}") {{ email enrollments {{ id }} }} }}', token_a)
check("own student(id) with email - data", answer.get("data", {}).get("student", {}).get("email") == email_a, "")
mutation = f'mutation {{ enroll(input: {{courseId: "api-design", studentId: "{sid_a}"}}) {{ userErrors {{ code }} }} }}'
check("enroll mutation as guest - error", "Authentication required" in gql_error(gql(mutation)), "")
check("enroll mutation for someone else - error", "only yourself" in gql_error(gql(mutation, token_b)), "")
answer = gql(mutation, token_a)
check("enroll mutation for yourself - no errors", "errors" not in answer, answer.get("data"))
answer = gql(mutation, token_a)
check("enroll again - userErrors ALREADY_ENROLLED", "ALREADY_ENROLLED" in str(answer), "")
check("likeCourse as guest - error", "Authentication required" in gql_error(gql('mutation { likeCourse(id: "api-design") { course { likes } } }')), "")
deep = "{ student(id: \"1\") { enrollments { student { enrollments { student { enrollments { id } } } } } } }"
check("depth 6 - rejected", "exceeds maximum operation depth" in gql_error(gql(deep, admin)), "")
aliases = "{ " + " ".join(f'a{i}: course(id: "api-design") {{ id }}' for i in range(11)) + " }"
check("11 aliases - rejected", "aliases found" in gql_error(gql(aliases)), "")
check("limit 101 - rejected", "limit must be between" in gql_error(gql("{ courses(limit: 101) { id } }")), "")

print("== injection, CORS, headers (SEC-04, SEC-06, SEC-08)")
injection = "' OR '1'='1"
for name, params in (("level", {"level": injection}), ("sort", {"sort": injection})):
    r = api("GET", "/courses", params=params)
    check(f"injection in {name} - 422, not 500", r.status_code == 422, r.status_code)
r = login(injection, "x" * 15)
check("injection in sign-in e-mail - 401, not 500", r.status_code in (401, 429), r.status_code)
r = api("OPTIONS", "/courses", headers={"Origin": "https://evil.example", "Access-Control-Request-Method": "GET"})
check("CORS preflight from a foreign origin - no allow header", "access-control-allow-origin" not in r.headers, r.status_code)
r = api("OPTIONS", "/courses", headers={"Origin": "http://localhost:3000", "Access-Control-Request-Method": "GET"})
check("CORS preflight from the frontend - allowed", r.headers.get("access-control-allow-origin") == "http://localhost:3000", "")
r = api("GET", "/courses", headers={"Origin": "http://localhost:3000"})
check("X-Total-Count is exposed to the browser", "x-total-count" in r.headers.get("access-control-expose-headers", "").lower(), "")

try:
    for page in ("/", "/login"):
        r = httpx.get(WEB + page, timeout=20)
        csp = r.headers.get("content-security-policy", "")
        ok = (
            r.headers.get("x-content-type-options") == "nosniff"
            and r.headers.get("referrer-policy") == "strict-origin-when-cross-origin"
            and "frame-ancestors 'none'" in csp
            and "object-src 'none'" in csp
        )
        check(f"frontend headers on {page}", ok, r.status_code)
except httpx.HTTPError as exc:
    check("frontend is reachable for header checks", False, type(exc).__name__)

passed = sum(results)
print(f"{passed} of {len(results)} as expected")
sys.exit(0 if passed == len(results) else 1)
