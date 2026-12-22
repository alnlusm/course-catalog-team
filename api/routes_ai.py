from typing import Annotated

from fastapi import APIRouter, Query
from pydantic import Field

import ai
from auth import CurrentUser
from deps import SessionDep
from schemas import CamelModel, SimilarCourse

router = APIRouter(tags=["ai"])

AI_ERRORS = {429: {"description": "rate-limited"}, 502: {"description": "ai-bad-response"},
             503: {"description": "ai-unavailable"}}


class RecommendIn(CamelModel):
    interests: str = Field(min_length=3, max_length=500)


class RecommendItem(CamelModel):
    course_id: str
    reason: str


class RecommendOut(CamelModel):
    recommendations: list[RecommendItem]
    mode: str
    model: str


class AskIn(CamelModel):
    question: str = Field(min_length=3, max_length=500)


class AskOut(CamelModel):
    answer: str
    sources: list[SimilarCourse]


def model_label() -> str:
    return "mock" if ai.settings.ai_mode == "mock" else ai.settings.openai_model


@router.post("/ai/recommend", response_model=RecommendOut, summary="AI course recommendations",
             responses=AI_ERRORS)
def recommend(data: RecommendIn, db: SessionDep, user: CurrentUser):
    ai.check_rate(user.id)
    result = ai.recommend(db, data.interests, user.student_id)
    return RecommendOut(
        recommendations=[RecommendItem(course_id=r.courseId, reason=r.reason)
                         for r in result.recommendations],
        mode=ai.settings.ai_mode,
        model=model_label(),
    )


@router.post("/ai/ask", response_model=AskOut, summary="Answer from the catalog with sources",
             responses=AI_ERRORS)
def ask(data: AskIn, db: SessionDep, user: CurrentUser):
    ai.check_rate(user.id)
    answer, sources = ai.ask(db, data.question)
    return AskOut(
        answer=answer,
        sources=[SimilarCourse(course_id=c.id, title=c.title, score=s) for s, c in sources],
    )


@router.get("/search", response_model=list[SimilarCourse], summary="Search by meaning",
            responses=AI_ERRORS)
def search(
    db: SessionDep,
    user: CurrentUser,
    q: Annotated[str, Query(min_length=2, max_length=200)],
    limit: Annotated[int, Query(ge=1, le=10)] = 5,
):
    ai.check_rate(user.id)
    return [SimilarCourse(course_id=c.id, title=c.title, score=s) for s, c in ai.search(db, q, limit)]
