from typing import Annotated, Literal

from fastapi import Depends, FastAPI, HTTPException, Query, Response
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import func, select, text
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

import auth
import counter
import problem
import services
from auth import AdminUser, CurrentUser, can_access_student
from config import settings
from db import get_db
from graphql_api import graphql_app
from models import Course, Enrollment, Student
from schemas import (
    CourseOut,
    CourseStats,
    EnrollmentDetail,
    EnrollmentIn,
    EnrollmentOut,
    StudentIn,
    StudentOut,
    UserOut,
)

app = FastAPI(title="Course Catalog API")
problem.install(app)
counter.install(app)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_origin],
    allow_credentials=False,
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
    expose_headers=["X-Total-Count", "X-SQL-Queries"],
)

SessionDep = Annotated[Session, Depends(get_db)]

app.include_router(auth.router)
app.include_router(graphql_app, prefix="/graphql")


def pagination(
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
):
    return {"offset": (page - 1) * page_size, "limit": page_size}


def forbidden(detail: str) -> HTTPException:
    return HTTPException(403, detail)


@app.get("/")
def read_root():
    return {"message": "Course Catalog API is running"}


@app.get("/health")
def health(db: SessionDep):
    try:
        db.execute(text("SELECT 1"))
    except OperationalError:
        return JSONResponse({"status": "unavailable"}, status_code=503)
    return {"status": "ok"}


@app.get("/me", response_model=UserOut)
def read_me(user: CurrentUser):
    return user


@app.get("/courses", response_model=list[CourseOut])
def list_courses(
    db: SessionDep,
    response: Response,
    is_elective: bool | None = None,
    level: Literal["beginner", "intermediate", "advanced"] | None = None,
    sort: Literal["popular", "title"] = "popular",
    p: dict = Depends(pagination),
):
    stmt = select(Course)
    if is_elective is not None:
        stmt = stmt.where(Course.is_elective == is_elective)
    if level is not None:
        stmt = stmt.where(Course.level == level)
    total = db.scalar(select(func.count()).select_from(stmt.subquery()))
    response.headers["X-Total-Count"] = str(total)
    if sort == "title":
        stmt = stmt.order_by(Course.title, Course.id)
    else:
        stmt = stmt.order_by(Course.likes.desc(), Course.id)
    stmt = stmt.limit(p["limit"]).offset(p["offset"])
    return db.scalars(stmt).all()


@app.get("/courses/{course_id}", response_model=CourseOut)
def get_course(course_id: str, db: SessionDep):
    course = db.get(Course, course_id)
    if course is None:
        raise services.ServiceError("COURSE_NOT_FOUND", "Course not found")
    return course


@app.post("/courses/{course_id}/like", response_model=CourseOut)
def like_course(course_id: str, db: SessionDep, _: CurrentUser):
    return services.like_course(db, course_id)


@app.post("/students", response_model=StudentOut, status_code=201)
def create_student(data: StudentIn, db: SessionDep, _: AdminUser):
    return services.create_student(db, data.name, data.email)


@app.post("/enrollments", response_model=EnrollmentOut, status_code=201)
def create_enrollment(data: EnrollmentIn, db: SessionDep, user: CurrentUser):
    if not can_access_student(user, data.student_id):
        raise forbidden("You can enroll only yourself")
    return services.enroll(db, data.course_id, data.student_id)


@app.delete("/enrollments/{enrollment_id}", status_code=204)
def cancel_enrollment(enrollment_id: int, db: SessionDep, user: CurrentUser):
    enrollment = services.get_enrollment(db, enrollment_id)
    if not can_access_student(user, enrollment.student_id):
        raise forbidden("Not your enrollment")
    services.cancel_enrollment(db, enrollment)


def enrollment_details():
    return (
        select(
            Enrollment.id,
            Enrollment.course_id,
            Course.title.label("course_title"),
            Enrollment.student_id,
            Student.name.label("student_name"),
            Enrollment.enrolled_at,
        )
        .join(Enrollment.course)
        .join(Enrollment.student)
        .order_by(Enrollment.id)
    )


@app.get("/enrollments", response_model=list[EnrollmentDetail])
def list_enrollments(db: SessionDep, _: AdminUser):
    return db.execute(enrollment_details()).all()


@app.get("/students/{student_id}", response_model=StudentOut)
def get_student(student_id: int, db: SessionDep, user: CurrentUser):
    if not can_access_student(user, student_id):
        raise forbidden("Not your profile")
    student = db.get(Student, student_id)
    if student is None:
        raise services.ServiceError("STUDENT_NOT_FOUND", "Student not found")
    return student


@app.get("/students/{student_id}/enrollments", response_model=list[EnrollmentDetail])
def list_student_enrollments(student_id: int, db: SessionDep, user: CurrentUser):
    if not can_access_student(user, student_id):
        raise forbidden("Not your profile")
    if db.get(Student, student_id) is None:
        raise services.ServiceError("STUDENT_NOT_FOUND", "Student not found")
    stmt = enrollment_details().where(Enrollment.student_id == student_id)
    return db.execute(stmt).all()


@app.get("/stats/courses", response_model=list[CourseStats])
def course_stats(db: SessionDep):
    enrolled = func.count(Enrollment.id).label("enrolled")
    stmt = (
        select(Course.id.label("course_id"), enrolled)
        .outerjoin(Course.enrollments)
        .group_by(Course.id)
        .order_by(enrolled.desc(), Course.id)
    )
    return db.execute(stmt).all()
