import hashlib
import json
import logging
import math
import re
import time
from collections import defaultdict, deque
from pathlib import Path

from fastapi import HTTPException
from pydantic import BaseModel, Field, ValidationError
from sqlalchemy import select
from sqlalchemy.orm import Session

from config import settings
from models import Course, CourseEmbedding, Enrollment
from services import ServiceError

log = logging.getLogger("catalog")

PROMPT = (Path(__file__).parent / "prompts" / "advisor.md").read_text(encoding="utf-8")
NO_COURSES = "There are no suitable courses in the catalog"
WORD = re.compile(r"[a-z0-9]+")
STOP = {"a", "an", "and", "the", "of", "in", "to", "for", "with", "on", "how", "what",
        "i", "me", "my", "is", "are", "do", "want", "learn", "about", "course", "courses"}

RATE_WINDOW = 60
_calls: dict[int, deque[float]] = defaultdict(deque)


class AIError(ServiceError):
    pass


def check_rate(user_id: int) -> None:
    calls = _calls[user_id]
    now = time.monotonic()
    while calls and now - calls[0] > RATE_WINDOW:
        calls.popleft()
    if len(calls) >= settings.ai_requests_per_minute:
        retry = int(RATE_WINDOW - (now - calls[0])) + 1
        error = HTTPException(429, "Too many AI requests", {"Retry-After": str(retry)})
        error.slug = "rate-limited"
        raise error
    calls.append(now)


def model_name() -> str:
    return "mock-hash" if settings.ai_mode == "mock" else settings.openai_embedding_model


def words(text: str) -> list[str]:
    return [w for w in WORD.findall(text.lower()) if w not in STOP]


def stem(word: str) -> str:
    for suffix in ("ing", "ed", "es", "s"):
        if len(word) > 4 and word.endswith(suffix):
            return word[: -len(suffix)]
    return word


def mock_vector(text: str) -> list[float]:
    vector = [0.0] * settings.embedding_dimensions
    for word in words(text):
        digest = hashlib.sha256(stem(word).encode()).digest()
        index = int.from_bytes(digest[:4], "big") % settings.embedding_dimensions
        vector[index] += 1.0 if digest[4] % 2 else -1.0
    return normalize(vector)


def normalize(vector: list[float]) -> list[float]:
    norm = math.sqrt(sum(x * x for x in vector)) or 1.0
    return [x / norm for x in vector]


def cosine(a: list[float], b: list[float]) -> float:
    return sum(x * y for x, y in zip(a, b))


def client():
    if not settings.openai_api_key:
        raise AIError("AI_UNAVAILABLE", "The AI service is not configured")
    from openai import OpenAI

    return OpenAI(api_key=settings.openai_api_key, timeout=20, max_retries=1)


def embed(text: str) -> list[float]:
    if settings.ai_mode == "mock":
        return mock_vector(text)
    try:
        started = time.monotonic()
        result = client().embeddings.create(
            model=settings.openai_embedding_model,
            input=text,
            dimensions=settings.embedding_dimensions,
        )
        log.info("ai embeddings model=%s ms=%d tokens=%s", settings.openai_embedding_model,
                 (time.monotonic() - started) * 1000, result.usage.total_tokens)
        return normalize(result.data[0].embedding)
    except AIError:
        raise
    except Exception as exc:
        log.warning("ai embeddings failed: %s", type(exc).__name__)
        raise AIError("AI_UNAVAILABLE", "The AI service is unavailable, try again later") from None


def course_text(course: Course) -> str:
    return f"{course.title}. {course.description}. Level: {course.level}"


def content_hash(course: Course) -> str:
    return hashlib.sha256(course_text(course).encode()).hexdigest()


def refresh_embedding(db: Session, course: Course) -> bool:
    record = db.get(CourseEmbedding, course.id)
    digest = content_hash(course)
    if record and record.content_hash == digest and record.model == model_name():
        return False
    vector = embed(course_text(course))
    if record is None:
        db.add(CourseEmbedding(course_id=course.id, model=model_name(),
                               content_hash=digest, embedding=vector))
    else:
        record.model, record.content_hash, record.embedding = model_name(), digest, vector
    db.commit()
    return True


def try_refresh(db: Session, course: Course) -> None:
    try:
        refresh_embedding(db, course)
    except Exception as exc:
        db.rollback()
        log.warning("embedding for %s not updated: %s", course.id, type(exc).__name__)


def ranked(db: Session, vector: list[float], exclude: set[str] = frozenset()):
    rows = db.execute(
        select(Course, CourseEmbedding.embedding)
        .join(CourseEmbedding, CourseEmbedding.course_id == Course.id)
        .where(CourseEmbedding.model == model_name())
    ).all()
    scored = [
        (round(cosine(vector, embedding), 4), course)
        for course, embedding in rows
        if course.id not in exclude
    ]
    scored.sort(key=lambda item: (-item[0], item[1].id))
    return scored


def search(db: Session, query: str, limit: int):
    found = ranked(db, embed(query))
    return [(score, c) for score, c in found if score >= settings.search_min_score][:limit]


def similar(db: Session, course: Course, limit: int):
    record = db.get(CourseEmbedding, course.id)
    vector = record.embedding if record else embed(course_text(course))
    return ranked(db, vector, exclude={course.id})[:limit]


class Recommendation(BaseModel):
    courseId: str
    reason: str = Field(min_length=1, max_length=300)


class RecommendationList(BaseModel):
    recommendations: list[Recommendation] = Field(min_length=1, max_length=5)


def public_catalog(courses: list[Course]) -> str:
    return json.dumps([
        {"id": c.id, "title": c.title, "description": c.description,
         "credits": c.credits, "level": c.level}
        for c in courses
    ])


def chat(user_text: str, catalog: list[Course]) -> str:
    started = time.monotonic()
    try:
        response = client().responses.create(
            model=settings.openai_model,
            instructions=PROMPT,
            input=[
                {"role": "user", "content": "CATALOG: " + public_catalog(catalog)},
                {"role": "user", "content": user_text},
            ],
            max_output_tokens=600,
        )
    except AIError:
        raise
    except Exception as exc:
        log.warning("ai chat failed: %s", type(exc).__name__)
        raise AIError("AI_UNAVAILABLE", "The AI service is unavailable, try again later") from None
    usage = getattr(response, "usage", None)
    log.info("ai chat model=%s ms=%d tokens=%s", settings.openai_model,
             (time.monotonic() - started) * 1000, getattr(usage, "total_tokens", "?"))
    return response.output_text


def enrolled_ids(db: Session, student_id: int | None) -> set[str]:
    if student_id is None:
        return set()
    return set(db.scalars(select(Enrollment.course_id).where(Enrollment.student_id == student_id)))


def mock_recommend(db: Session, interests: str, exclude: set[str]) -> str:
    found = ranked(db, embed(interests), exclude)
    picks = [c for score, c in found if score > 0][:3] or [c for _, c in found][:1]
    def shared(c):
        return ", ".join(sorted(set(words(interests)) & set(words(course_text(c))))[:3])
    items = [
        {"courseId": c.id,
         "reason": f"Matches your interests ({shared(c)})." if shared(c) else "A good next step in the catalog."}
        for c in picks
    ]
    return json.dumps({"recommendations": items})


def validate(raw: str, allowed: set[str]) -> RecommendationList:
    data = RecommendationList.model_validate_json(raw)
    ids = [r.courseId for r in data.recommendations]
    if len(set(ids)) != len(ids) or not set(ids) <= allowed:
        raise ValueError("unknown or repeated course")
    return data


def recommend(db: Session, interests: str, student_id: int | None) -> RecommendationList:
    exclude = enrolled_ids(db, student_id)
    candidates = [c for c in db.scalars(select(Course).order_by(Course.id)) if c.id not in exclude]
    allowed = {c.id for c in candidates}
    if not candidates:
        raise AIError("AI_BAD_RESPONSE", "There is nothing left to recommend")
    for _ in range(2):
        raw = mock_recommend(db, interests, exclude) if settings.ai_mode == "mock" else chat(
            "Recommend courses for these interests: " + interests, candidates)
        try:
            return validate(raw, allowed)
        except (ValidationError, ValueError):
            log.warning("ai returned an invalid recommendation")
    raise AIError("AI_BAD_RESPONSE", "The AI returned an invalid answer")


def ask(db: Session, question: str):
    sources = search(db, question, 4)
    if not sources:
        return NO_COURSES, []
    courses = [c for _, c in sources]
    if settings.ai_mode == "mock":
        titles = "; ".join(f"{c.title} ({c.level}, {c.credits} credits)" for c in courses)
        answer = f"From the catalog: {titles}."
    else:
        answer = chat("Question about the catalog: " + question, courses)
    return answer, sources
