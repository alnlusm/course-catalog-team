import logging
from http import HTTPStatus

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import OperationalError
from starlette.exceptions import HTTPException as StarletteHTTPException

from services import ServiceError

BASE = "https://example.com/problems/"

log = logging.getLogger("catalog")

PROBLEMS = {
    "EMAIL_TAKEN": (409, "email-taken", "Email already in use"),
    "ALREADY_ENROLLED": (409, "already-enrolled", "Already enrolled"),
    "COURSE_NOT_FOUND": (404, "course-not-found", "Course not found"),
    "STUDENT_NOT_FOUND": (404, "student-not-found", "Student not found"),
    "ENROLLMENT_NOT_FOUND": (404, "enrollment-not-found", "Enrollment not found"),
    "COURSE_ID_TAKEN": (409, "course-id-taken", "Course id already taken"),
    "COURSE_HAS_ENROLLMENTS": (409, "course-has-enrollments", "Course has enrollments"),
    "LESSON_NOT_FOUND": (404, "lesson-not-found", "Lesson not found"),
    "VIDEO_NOT_FOUND": (404, "video-not-found", "Video not found"),
    "VIDEO_TOO_LARGE": (413, "video-too-large", "Video is too large"),
    "UNSUPPORTED_VIDEO_TYPE": (415, "unsupported-video-type", "Unsupported video type"),
    "RANGE_NOT_SATISFIABLE": (416, "range-not-satisfiable", "Range not satisfiable"),
    "AI_UNAVAILABLE": (503, "ai-unavailable", "AI is unavailable"),
    "AI_BAD_RESPONSE": (502, "ai-bad-response", "AI returned an invalid answer"),
    "ALREADY_FAVORITE": (409, "already-favorite", "Already in favorites"),
}


def problem(
    request: Request,
    status: int,
    title: str,
    detail: str | None = None,
    type: str = "about:blank",
    headers: dict | None = None,
    **extra,
) -> JSONResponse:
    body = {"type": type, "title": title, "status": status}
    if detail is not None:
        body["detail"] = detail
    body["instance"] = request.url.path
    body.update(extra)
    return JSONResponse(
        body,
        status_code=status,
        headers=headers,
        media_type="application/problem+json",
    )


def install(app: FastAPI) -> None:
    @app.exception_handler(ServiceError)
    async def on_service_error(request: Request, exc: ServiceError):
        status, slug, title = PROBLEMS[exc.code]
        return problem(request, status, title, exc.message, type=BASE + slug)

    @app.exception_handler(StarletteHTTPException)
    async def on_http_error(request: Request, exc: StarletteHTTPException):
        title = HTTPStatus(exc.status_code).phrase
        detail = exc.detail if exc.detail != title else None
        if exc.status_code in (401, 403, 429):
            user_id = getattr(request.state, "user_id", "-")
            log.warning("refused %s %s %s user=%s %s", exc.status_code,
                        request.method, request.url.path, user_id, detail)
        slug = getattr(exc, "slug", None)
        kind = BASE + slug if slug else "about:blank"
        return problem(request, exc.status_code, title, detail, type=kind,
                       headers=exc.headers)

    @app.exception_handler(RequestValidationError)
    async def on_validation_error(request: Request, exc: RequestValidationError):
        errors = [
            {
                "field": ".".join(str(part) for part in err["loc"][1:]) or "body",
                "message": err["msg"],
            }
            for err in exc.errors()
        ]
        return problem(
            request,
            422,
            "Validation error",
            "The request has invalid fields",
            type=BASE + "validation-error",
            errors=errors,
        )

    @app.exception_handler(OperationalError)
    async def on_database_down(request: Request, exc: OperationalError):
        log.error("database unavailable on %s %s", request.method, request.url.path)
        return problem(request, 503, "Service Unavailable", "The database is unavailable, try again later")

    @app.exception_handler(Exception)
    async def on_unexpected(request: Request, exc: Exception):
        log.error("unexpected error on %s %s: %s", request.method,
                  request.url.path, type(exc).__name__)
        return problem(request, 500, "Internal Server Error")
