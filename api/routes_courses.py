from typing import Annotated, Literal

from fastapi import APIRouter, Query, Response
from sqlalchemy import func, select

import ai
import services
from auth import AdminUser, CurrentUser
from deps import Page, SessionDep, forbidden
from models import Course, Enrollment
from schemas import (
    CourseIn,
    CourseOut,
    CourseStats,
    CourseUpdate,
    Level,
    ProgressOut,
    SimilarCourse,
    TagName,
    TagOut,
    TagsIn,
)

router = APIRouter(tags=["courses"])

ERRORS_404 = {404: {"description": "course-not-found"}}


def card(row, tags: list[str]) -> CourseOut:
    course = row.Course
    return CourseOut(
        id=course.id,
        title=course.title,
        description=course.description,
        credits=course.credits,
        is_elective=course.is_elective,
        likes=course.likes,
        level=course.level,
        lessons_count=row.lessons_count,
        duration_seconds=row.duration,
        enrolled_count=row.enrolled,
        tags=tags,
    )


@router.get("/courses", response_model=list[CourseOut], summary="Course catalog",
            responses={422: {"description": "invalid level, sort or page"}})
def list_courses(
    db: SessionDep,
    response: Response,
    p: Page,
    is_elective: bool | None = None,
    level: Level | None = None,
    sort: Literal["popular", "title"] = "popular",
    tag: Annotated[TagName | None, Query()] = None,
):
    filters = []
    if is_elective is not None:
        filters.append(Course.is_elective == is_elective)
    if level is not None:
        filters.append(Course.level == level)
    total, rows, tags = services.catalog(
        db, filters, services.order_for(sort), p["limit"], p["offset"], tag
    )
    response.headers["X-Total-Count"] = str(total)
    return [card(row, tags.get(row.Course.id, [])) for row in rows]


@router.get("/courses/{course_id}", response_model=CourseOut, summary="One course",
            responses=ERRORS_404)
def get_course(course_id: str, db: SessionDep):
    row, tags = services.course_card(db, course_id)
    return card(row, tags)


@router.post("/courses", response_model=CourseOut, status_code=201,
             summary="Create a course (admin)",
             responses={409: {"description": "course-id-taken"}, 422: {}})
def create_course(data: CourseIn, db: SessionDep, _: AdminUser):
    course = services.create_course(db, data.model_dump())
    ai.try_refresh(db, course)
    return get_course(course.id, db)


@router.put("/courses/{course_id}", response_model=CourseOut,
            summary="Edit a course (admin)", responses=ERRORS_404)
def update_course(course_id: str, data: CourseUpdate, db: SessionDep, _: AdminUser):
    course = services.update_course(db, course_id, data.model_dump())
    ai.try_refresh(db, course)
    return get_course(course_id, db)


@router.delete("/courses/{course_id}", status_code=204,
               summary="Delete a course (admin)",
               responses={**ERRORS_404, 409: {"description": "course-has-enrollments"}})
def delete_course(course_id: str, db: SessionDep, _: AdminUser):
    services.delete_course(db, course_id)


@router.post("/courses/{course_id}/like", response_model=CourseOut,
             summary="Like a course", responses=ERRORS_404)
def like_course(course_id: str, db: SessionDep, _: CurrentUser):
    services.like_course(db, course_id)
    return get_course(course_id, db)


@router.get("/courses/{course_id}/progress", response_model=ProgressOut,
            summary="My progress in a course", responses=ERRORS_404)
def course_progress(course_id: str, db: SessionDep, user: CurrentUser):
    return services.course_progress(db, user.student_id, course_id)


@router.get("/courses/{course_id}/similar", response_model=list[SimilarCourse],
            summary="Similar courses by embeddings", responses=ERRORS_404)
def similar_courses(
    course_id: str, db: SessionDep, limit: Annotated[int, Query(ge=1, le=10)] = 4
):
    course = services.get_course(db, course_id)
    return [
        SimilarCourse(course_id=c.id, title=c.title, score=score)
        for score, c in ai.similar(db, course, limit)
    ]


@router.get("/tags", response_model=list[TagOut], summary="Popular tags")
def list_tags(db: SessionDep, limit: Annotated[int, Query(ge=1, le=50)] = 12):
    return [TagOut(name=name, courses=count) for name, count in services.popular_tags(db, limit)]


@router.put("/courses/{course_id}/tags", response_model=list[str],
            summary="Set course tags (admin)", responses=ERRORS_404)
def set_tags(course_id: str, data: TagsIn, db: SessionDep, _: AdminUser):
    return services.set_course_tags(db, course_id, data.tags)


@router.get("/favorites", response_model=list[CourseOut], summary="My favorites")
def my_favorites(db: SessionDep, user: CurrentUser):
    if user.student_id is None:
        raise forbidden("Only students have favorites")
    return [get_course(c.id, db) for c in services.favorites_of(db, user.student_id)]


@router.get("/students/{student_id}/favorites", response_model=list[CourseOut],
            summary="Favorites of a student (owner, admin)")
def student_favorites(student_id: int, db: SessionDep, user: CurrentUser):
    from auth import can_access_student

    if not can_access_student(user, student_id):
        raise forbidden("Not your favorites")
    return [get_course(c.id, db) for c in services.favorites_of(db, student_id)]


@router.put("/favorites/{course_id}", status_code=204, summary="Add to favorites",
            responses=ERRORS_404)
def add_favorite(course_id: str, db: SessionDep, user: CurrentUser):
    if user.student_id is None:
        raise forbidden("Only students have favorites")
    services.add_favorite(db, user.student_id, course_id)


@router.delete("/favorites/{course_id}", status_code=204,
               summary="Remove from favorites", responses=ERRORS_404)
def remove_favorite(course_id: str, db: SessionDep, user: CurrentUser):
    if user.student_id is None:
        raise forbidden("Only students have favorites")
    services.remove_favorite(db, user.student_id, course_id)


@router.get("/stats/courses", response_model=list[CourseStats],
            summary="Enrollments per course")
def course_stats(db: SessionDep):
    enrolled = func.count(Enrollment.id).label("enrolled")
    stmt = (
        select(Course.id.label("course_id"), enrolled)
        .outerjoin(Course.enrollments)
        .group_by(Course.id)
        .order_by(enrolled.desc(), Course.id)
    )
    return db.execute(stmt).all()


