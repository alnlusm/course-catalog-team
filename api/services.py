import logging
from dataclasses import dataclass

from sqlalchemy import and_, delete, func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

import events
import storage
from models import (
    Course,
    CourseTag,
    Enrollment,
    Favorite,
    Lesson,
    LessonProgress,
    Student,
    Tag,
    User,
)

log = logging.getLogger("catalog")

CONSTRAINT_ERRORS = {
    "students_email_key": ("EMAIL_TAKEN", "Student with this email already exists"),
    "users_email_key": ("EMAIL_TAKEN", "Student with this email already exists"),
    "enrollments_course_id_student_id_key": (
        "ALREADY_ENROLLED",
        "Student is already enrolled in this course",
    ),
    "enrollments_course_id_fkey": ("COURSE_NOT_FOUND", "Course not found"),
    "enrollments_student_id_fkey": ("STUDENT_NOT_FOUND", "Student not found"),
    "courses_pkey": ("COURSE_ID_TAKEN", "A course with this id already exists"),
    "lessons_course_id_fkey": ("COURSE_NOT_FOUND", "Course not found"),
    "favorites_course_id_fkey": ("COURSE_NOT_FOUND", "Course not found"),
}


class ServiceError(Exception):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


def commit(db: Session, overrides: dict | None = None) -> None:
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        name = exc.orig.diag.constraint_name
        known = (overrides or {}).get(name) or CONSTRAINT_ERRORS.get(name)
        if known is None:
            raise
        raise ServiceError(*known) from exc


def get_course(db: Session, course_id: str) -> Course:
    course = db.get(Course, course_id)
    if course is None:
        raise ServiceError("COURSE_NOT_FOUND", "Course not found")
    return course


def enrolled_count(db: Session, course_id: str) -> int:
    stmt = select(func.count()).where(Enrollment.course_id == course_id)
    return db.scalar(stmt)


def create_course(db: Session, data: dict) -> Course:
    course = Course(**data)
    db.add(course)
    commit(db)
    return course


def update_course(db: Session, course_id: str, data: dict) -> Course:
    course = get_course(db, course_id)
    for field, value in data.items():
        setattr(course, field, value)
    commit(db)
    events.publish({"type": "course.updated", "courseId": course_id})
    return course


def delete_course(db: Session, course_id: str) -> None:
    course = get_course(db, course_id)
    keys = db.scalars(
        select(Lesson.video_key).where(
            Lesson.course_id == course_id, Lesson.video_key.is_not(None)
        )
    ).all()
    db.delete(course)
    commit(
        db,
        {
            "enrollments_course_id_fkey": (
                "COURSE_HAS_ENROLLMENTS",
                "The course has enrollments and cannot be deleted",
            )
        },
    )
    for key in keys:
        storage.remove(key)
    events.publish({"type": "course.deleted", "courseId": course_id})


def create_student(db: Session, name: str, email: str) -> Student:
    student = Student(name=name, email=email.lower())
    db.add(student)
    commit(db)
    return student


def enroll(db: Session, course_id: str, student_id: int) -> Enrollment:
    enrollment = Enrollment(course_id=course_id, student_id=student_id)
    db.add(enrollment)
    commit(db)
    events.publish(
        {
            "type": "enrollment.created",
            "courseId": course_id,
            "enrolled": enrolled_count(db, course_id),
        }
    )
    return enrollment


def get_enrollment(db: Session, enrollment_id: int) -> Enrollment:
    enrollment = db.get(Enrollment, enrollment_id)
    if enrollment is None:
        raise ServiceError("ENROLLMENT_NOT_FOUND", "Enrollment not found")
    return enrollment


def cancel_enrollment(db: Session, enrollment: Enrollment) -> None:
    course_id = enrollment.course_id
    db.delete(enrollment)
    commit(db)
    events.publish(
        {
            "type": "enrollment.deleted",
            "courseId": course_id,
            "enrolled": enrolled_count(db, course_id),
        }
    )


def is_enrolled(db: Session, student_id: int | None, course_id: str) -> bool:
    if student_id is None:
        return False
    stmt = select(Enrollment.id).where(
        Enrollment.student_id == student_id, Enrollment.course_id == course_id
    )
    return db.scalar(stmt) is not None


def like_course(db: Session, course_id: str) -> Course:
    stmt = (
        update(Course)
        .where(Course.id == course_id)
        .values(likes=Course.likes + 1)
        .returning(Course)
    )
    course = db.scalars(stmt).one_or_none()
    if course is None:
        raise ServiceError("COURSE_NOT_FOUND", "Course not found")
    commit(db)
    events.publish({"type": "course.liked", "courseId": course_id, "likes": course.likes})
    return course


def register(db: Session, name: str, email: str, password_hash: str) -> User:
    student = Student(name=name, email=email)
    user = User(email=email, password_hash=password_hash, role="student")
    user.student = student
    db.add(user)
    commit(db)
    return user


def published(stmt):
    return stmt.where(Lesson.video_key.is_not(None))


def lesson_stats():
    has_video = Lesson.video_key.is_not(None)
    count = func.count(Lesson.id).filter(has_video)
    duration = func.coalesce(func.sum(Lesson.duration_seconds).filter(has_video), 0)
    return count, duration


def list_lessons(db: Session, course_id: str, include_drafts: bool) -> list[Lesson]:
    get_course(db, course_id)
    stmt = select(Lesson).where(Lesson.course_id == course_id)
    if not include_drafts:
        stmt = published(stmt)
    return db.scalars(stmt.order_by(Lesson.position, Lesson.id)).all()


def get_lesson(db: Session, lesson_id: int, include_drafts: bool) -> Lesson:
    lesson = db.get(Lesson, lesson_id)
    if lesson is None or (lesson.video_key is None and not include_drafts):
        raise ServiceError("LESSON_NOT_FOUND", "Lesson not found")
    return lesson


def create_lesson(db: Session, course_id: str, data: dict) -> Lesson:
    get_course(db, course_id)
    if data.get("position") is None:
        last = db.scalar(
            select(func.max(Lesson.position)).where(Lesson.course_id == course_id)
        )
        data["position"] = (last or 0) + 1
    lesson = Lesson(course_id=course_id, **data)
    db.add(lesson)
    commit(db)
    return lesson


def update_lesson(db: Session, lesson: Lesson, data: dict) -> Lesson:
    for field, value in data.items():
        setattr(lesson, field, value)
    commit(db)
    events.publish({"type": "course.updated", "courseId": lesson.course_id})
    return lesson


def delete_lesson(db: Session, lesson: Lesson) -> None:
    key, course_id = lesson.video_key, lesson.course_id
    db.delete(lesson)
    commit(db)
    if key:
        storage.remove(key)
    events.publish({"type": "course.updated", "courseId": course_id})


def attach_video(db: Session, lesson: Lesson, key: str, kind: str, size: int) -> Lesson:
    old_key = lesson.video_key
    lesson.video_key, lesson.video_type, lesson.video_size = key, kind, size
    try:
        commit(db)
    except Exception:
        storage.remove(key)
        raise
    if old_key and old_key != key:
        storage.remove(old_key)
    events.publish({"type": "course.updated", "courseId": lesson.course_id})
    return lesson


def set_progress(db: Session, student_id: int, lesson: Lesson, completed: bool) -> None:
    if completed:
        exists = db.get(LessonProgress, (student_id, lesson.id))
        if exists is None:
            db.add(LessonProgress(student_id=student_id, lesson_id=lesson.id))
    else:
        db.execute(
            delete(LessonProgress).where(
                LessonProgress.student_id == student_id,
                LessonProgress.lesson_id == lesson.id,
            )
        )
    try:
        commit(db)
    except IntegrityError:
        db.rollback()


@dataclass
class Progress:
    completed_lesson_ids: list[int]
    completed_lessons: int
    total_lessons: int
    percent: int
    next_lesson_id: int | None


def build_progress(lesson_ids: list[int], done: set[int]) -> Progress:
    completed = [lesson_id for lesson_id in lesson_ids if lesson_id in done]
    total = len(lesson_ids)
    next_id = next((i for i in lesson_ids if i not in done), None)
    percent = round(100 * len(completed) / total) if total else 0
    return Progress(completed, len(completed), total, percent, next_id)


def course_progress(db: Session, student_id: int | None, course_id: str) -> Progress:
    get_course(db, course_id)
    lesson_ids = db.scalars(
        published(select(Lesson.id).where(Lesson.course_id == course_id)).order_by(
            Lesson.position, Lesson.id
        )
    ).all()
    if student_id is None or not is_enrolled(db, student_id, course_id):
        return Progress([], 0, len(lesson_ids), 0, None)
    done = set(
        db.scalars(
            select(LessonProgress.lesson_id).where(
                LessonProgress.student_id == student_id,
                LessonProgress.lesson_id.in_(lesson_ids),
            )
        )
    )
    return build_progress(list(lesson_ids), done)


def catalog(db: Session, filters: list, order, limit: int, offset: int, tag: str | None):
    count, duration = lesson_stats()
    enrolled = (
        select(func.count(Enrollment.id))
        .where(Enrollment.course_id == Course.id)
        .scalar_subquery()
    )
    base = select(Course.id).where(*filters)
    if tag is not None:
        base = base.join(CourseTag, CourseTag.course_id == Course.id).join(
            Tag, and_(Tag.id == CourseTag.tag_id, Tag.name == tag)
        )
    total = db.scalar(select(func.count()).select_from(base.subquery()))
    stmt = (
        select(Course, count.label("lessons_count"), duration.label("duration"), enrolled.label("enrolled"))
        .outerjoin(Lesson, Lesson.course_id == Course.id)
        .where(Course.id.in_(base))
        .group_by(Course.id)
        .order_by(*order)
        .limit(limit)
        .offset(offset)
    )
    rows = db.execute(stmt).all()
    tags = tags_of(db, [row.Course.id for row in rows])
    return total, rows, tags


def course_card(db: Session, course_id: str):
    count, duration = lesson_stats()
    enrolled = (
        select(func.count(Enrollment.id))
        .where(Enrollment.course_id == Course.id)
        .scalar_subquery()
    )
    stmt = (
        select(Course, count.label("lessons_count"), duration.label("duration"), enrolled.label("enrolled"))
        .outerjoin(Lesson, Lesson.course_id == Course.id)
        .where(Course.id == course_id)
        .group_by(Course.id)
    )
    row = db.execute(stmt).one_or_none()
    if row is None:
        raise ServiceError("COURSE_NOT_FOUND", "Course not found")
    return row, tags_of(db, [course_id]).get(course_id, [])


def tags_of(db: Session, course_ids: list[str]) -> dict[str, list[str]]:
    if not course_ids:
        return {}
    stmt = (
        select(CourseTag.course_id, Tag.name)
        .join(Tag, Tag.id == CourseTag.tag_id)
        .where(CourseTag.course_id.in_(course_ids))
        .order_by(Tag.name)
    )
    result: dict[str, list[str]] = {}
    for course_id, name in db.execute(stmt):
        result.setdefault(course_id, []).append(name)
    return result


def popular_tags(db: Session, limit: int):
    used = func.count(CourseTag.course_id).label("courses")
    stmt = (
        select(Tag.name, used)
        .join(CourseTag, CourseTag.tag_id == Tag.id)
        .group_by(Tag.id)
        .order_by(used.desc(), Tag.name)
        .limit(limit)
    )
    return db.execute(stmt).all()


def set_course_tags(db: Session, course_id: str, names: list[str]) -> list[str]:
    get_course(db, course_id)
    names = sorted(set(names))
    existing = {t.name: t for t in db.scalars(select(Tag).where(Tag.name.in_(names)))}
    for name in names:
        if name not in existing:
            tag = Tag(name=name)
            db.add(tag)
            existing[name] = tag
    db.flush()
    db.execute(delete(CourseTag).where(CourseTag.course_id == course_id))
    for name in names:
        db.add(CourseTag(course_id=course_id, tag_id=existing[name].id))
    commit(db)
    db.execute(
        delete(Tag).where(~Tag.id.in_(select(CourseTag.tag_id).distinct()))
    )
    commit(db)
    events.publish({"type": "course.updated", "courseId": course_id})
    return names


def favorites_of(db: Session, student_id: int) -> list[Course]:
    stmt = (
        select(Course)
        .join(Favorite, Favorite.course_id == Course.id)
        .where(Favorite.student_id == student_id)
        .order_by(Favorite.created_at.desc(), Course.id)
    )
    return db.scalars(stmt).all()


def add_favorite(db: Session, student_id: int, course_id: str) -> None:
    if db.get(Favorite, (student_id, course_id)) is not None:
        return
    db.add(Favorite(student_id=student_id, course_id=course_id))
    commit(db, {"favorites_pkey": ("ALREADY_FAVORITE", "Already in favorites")})


def remove_favorite(db: Session, student_id: int, course_id: str) -> None:
    get_course(db, course_id)
    db.execute(
        delete(Favorite).where(
            Favorite.student_id == student_id, Favorite.course_id == course_id
        )
    )
    commit(db)




def order_for(sort: str):
    if sort == "title":
        return [Course.title, Course.id]
    return [Course.likes.desc(), Course.id]

