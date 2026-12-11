# Demo (stage 1)

1. Guest opens /courses — the catalog works without sign-in.
2. Guest opens /my-courses — redirected to /login?next=/my-courses with "Session expired".
3. /register: a 14-character password — error next to the field; a correct one —
   the account is created and the user lands on /my-courses.
4. /courses/web-security: "Enroll" — "You are enrolled"; like — the counter grows.
5. /my-courses shows the new course of this user only.
6. Swagger /docs: as aigerim GET /enrollments — 403, as admin — 200.
7. Terminal: `python check_all.py` — `71 of 71 as expected`.
