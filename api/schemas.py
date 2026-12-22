from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StrictBool
from pydantic.alias_generators import to_camel


class CamelModel(BaseModel):
    model_config = ConfigDict(
        alias_generator=to_camel,
        validate_by_name=True,
        validate_by_alias=True,
        from_attributes=True,
    )


SLUG = r"^[a-z0-9]+(-[a-z0-9]+)*$"
Level = Literal["beginner", "intermediate", "advanced"]
TagName = Annotated[str, Field(min_length=2, max_length=30, pattern=SLUG)]


class StrictModel(CamelModel):
    model_config = ConfigDict(extra="forbid")


class CourseOut(CamelModel):
    id: str
    title: str
    description: str
    credits: int
    is_elective: bool
    likes: int
    level: str
    lessons_count: int = 0
    duration_seconds: int = 0
    enrolled_count: int = 0
    tags: list[str] = []


class CourseUpdate(StrictModel):
    title: str = Field(min_length=3, max_length=120)
    description: str = Field(default="", max_length=2000)
    credits: int = Field(gt=0)
    is_elective: bool = False
    level: Level


class CourseIn(CourseUpdate):
    id: str = Field(max_length=64, pattern=SLUG)


class LessonPublic(CamelModel):
    id: int
    position: int
    title: str
    duration_seconds: int
    is_preview: bool


class LessonAdmin(LessonPublic):
    description: str
    has_video: bool
    video_type: str | None
    video_size: int | None


class LessonDetail(LessonPublic):
    course_id: str
    description: str
    has_video: bool


class LessonIn(StrictModel):
    title: str = Field(min_length=3, max_length=120)
    description: str = Field(default="", max_length=2000)
    duration_seconds: int = Field(ge=1, le=21600)
    position: int | None = Field(default=None, ge=1)
    is_preview: bool = False


class ProgressIn(StrictModel):
    completed: StrictBool


class ProgressOut(CamelModel):
    completed_lesson_ids: list[int]
    completed_lessons: int
    total_lessons: int
    percent: int
    next_lesson_id: int | None


class TagsIn(StrictModel):
    tags: list[TagName] = Field(max_length=10)


class TagOut(CamelModel):
    name: str
    courses: int


class SimilarCourse(CamelModel):
    course_id: str
    title: str
    score: float


class Ticket(CamelModel):
    ticket: str


class StudentIn(CamelModel):
    name: str = Field(min_length=2)
    email: str = Field(max_length=254, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class StudentOut(StudentIn):
    id: int


class EnrollmentIn(CamelModel):
    course_id: str
    student_id: int


class EnrollmentOut(CamelModel):
    id: int
    course_id: str
    student_id: int
    enrolled_at: datetime


class EnrollmentDetail(EnrollmentOut):
    course_title: str
    student_name: str


class CourseStats(CamelModel):
    course_id: str
    enrolled: int


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserOut(CamelModel):
    id: int
    email: str
    role: str
    student_id: int | None
