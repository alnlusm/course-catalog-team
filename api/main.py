import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import select, text
from sqlalchemy.exc import OperationalError

import auth
import counter
import events
import problem
import routes_ai
import routes_courses
import routes_lessons
import routes_realtime
import services
from auth import AdminUser, CurrentUser, can_access_student
from config import settings
from deps import SessionDep, forbidden
from graphql_api import graphql_app
from models import Course, Enrollment, Student
from schemas import (
    EnrollmentDetail,
    EnrollmentIn,
    EnrollmentOut,
    StudentIn,
    StudentOut,
    UserOut,
)

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")


@asynccontextmanager
async def lifespan(_: FastAPI):
    events.bind_loop(asyncio.get_running_loop())
    yield


docs = {} if not settings.production else {"docs_url": None, "redoc_url": None, "openapi_url": None}
app = FastAPI(title="Course Catalog API", lifespan=lifespan, **docs)
problem.install(app)
counter.install(app)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_origin],
    allow_credentials=False,
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["Authorization", "Content-Type", "Range"],
    expose_headers=["X-Total-Count", "X-SQL-Queries"],
)

app.include_router(auth.router)
app.include_router(routes_courses.router)
app.include_router(routes_lessons.router)
app.include_router(routes_realtime.router)
app.include_router(routes_ai.router)
app.include_router(graphql_app, prefix="/graphql")


@app.get("/", summary="API greeting")
def read_root():
    return {"message": "Course Catalog API is running"}


@app.get("/health", summary="Health check", responses={503: {"description": "DB unavailable"}})
def health(db: SessionDep):
    try:
        db.execute(text("SELECT 1"))
    except OperationalError:
        return JSONResponse({"status": "unavailable"}, status_code=503)
    return {"status": "ok"}


@app.get("/me", response_model=UserOut, summary="The signed-in user")
def read_me(user: CurrentUser):
    return user


@app.post("/students", response_model=StudentOut, status_code=201,
          summary="Create a student (admin)", responses={409: {"description": "email-taken"}})
def create_student(data: StudentIn, db: SessionDep, _: AdminUser):
    return services.create_student(db, data.name, data.email)


@app.post("/enrollments", response_model=EnrollmentOut, status_code=201,
          summary="Enroll a student (owner, admin)",
          responses={404: {"description": "course-not-found, student-not-found"},
                     409: {"description": "already-enrolled"}})
def create_enrollment(data: EnrollmentIn, db: SessionDep, user: CurrentUser):
    if not can_access_student(user, data.student_id):
        raise forbidden("You can enroll only yourself")
    return services.enroll(db, data.course_id, data.student_id)


@app.delete("/enrollments/{enrollment_id}", status_code=204,
            summary="Cancel an enrollment (owner, admin)",
            responses={404: {"description": "enrollment-not-found"}})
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


@app.get("/enrollments", response_model=list[EnrollmentDetail],
         summary="All enrollments (admin)")
def list_enrollments(db: SessionDep, _: AdminUser):
    return db.execute(enrollment_details()).all()


@app.get("/students/{student_id}", response_model=StudentOut,
         summary="A student profile (owner, admin)",
         responses={404: {"description": "student-not-found"}})
def get_student(student_id: int, db: SessionDep, user: CurrentUser):
    if not can_access_student(user, student_id):
        raise forbidden("Not your profile")
    student = db.get(Student, student_id)
    if student is None:
        raise services.ServiceError("STUDENT_NOT_FOUND", "Student not found")
    return student


@app.get("/students/{student_id}/enrollments", response_model=list[EnrollmentDetail],
         summary="Enrollments of a student (owner, admin)",
         responses={404: {"description": "student-not-found"}})
def list_student_enrollments(student_id: int, db: SessionDep, user: CurrentUser):
    if not can_access_student(user, student_id):
        raise forbidden("Not your profile")
    if db.get(Student, student_id) is None:
        raise services.ServiceError("STUDENT_NOT_FOUND", "Student not found")
    stmt = enrollment_details().where(Enrollment.student_id == student_id)
    return db.execute(stmt).all()
