import time
from collections import defaultdict, deque

from fastapi import HTTPException

WINDOW_SECONDS = 15 * 60
MAX_FAILURES = 5

_failures: dict[str, deque[float]] = defaultdict(deque)


def _recent(key: str) -> deque[float]:
    attempts = _failures[key]
    now = time.monotonic()
    while attempts and now - attempts[0] > WINDOW_SECONDS:
        attempts.popleft()
    return attempts


def check_login_allowed(email: str) -> None:
    attempts = _recent(email)
    if len(attempts) >= MAX_FAILURES:
        retry_after = int(WINDOW_SECONDS - (time.monotonic() - attempts[0])) + 1
        error = HTTPException(
            429, "Too many failed sign-in attempts", {"Retry-After": str(retry_after)}
        )
        error.slug = "rate-limited"
        raise error


def record_failure(email: str) -> None:
    _recent(email).append(time.monotonic())


def reset(email: str) -> None:
    _failures.pop(email, None)
