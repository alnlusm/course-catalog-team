import logging
import shutil
from pathlib import Path

from sqlalchemy import select

import ai
import storage
from config import settings
from db import SessionLocal
from models import (
    Course,
    CourseTag,
    Enrollment,
    Lesson,
    LessonProgress,
    Student,
    Tag,
    User,
)
from security import password_hash

log = logging.getLogger("catalog")
SAMPLE = Path(__file__).parent / "seed" / "sample.mp4"

COURSES = [
    ("modern-frontend", "Modern Frontend: React & Next.js", "Components, routing and server rendering with React 19 and Next.js 16.", 5, False, "intermediate", ["frontend", "javascript"]),
    ("backend-fastapi", "Backend Foundations: FastAPI", "REST APIs with FastAPI, Pydantic validation and dependency injection.", 5, False, "intermediate", ["backend", "python"]),
    ("databases-postgresql", "Databases with PostgreSQL", "Schema design, indexes, transactions and query plans in PostgreSQL.", 5, False, "intermediate", ["databases", "backend"]),
    ("api-design", "API Design: REST vs GraphQL", "Designing clear REST and GraphQL interfaces, errors and versioning.", 4, True, "beginner", ["backend", "api"]),
    ("web-security", "Web Security Essentials", "Authentication, sessions, CSRF, XSS and the OWASP Top 10 in practice.", 4, True, "intermediate", ["security", "backend"]),
    ("ai-integration", "AI/LLM Integration", "LLM features in an app via the OpenAI API: prompts, embeddings and RAG.", 5, True, "beginner", ["ai", "python"]),
    ("python-basics", "Python for Beginners", "Variables, functions, lists and files: first programs in Python.", 3, False, "beginner", ["python"]),
    ("data-analysis", "Data Analysis with pandas", "Cleaning, grouping and visualizing tabular data with pandas.", 4, True, "intermediate", ["data", "python"]),
    ("machine-learning", "Machine Learning Fundamentals", "Regression, classification, model evaluation and overfitting.", 5, True, "advanced", ["ai", "data"]),
    ("devops-docker", "DevOps with Docker", "Containers, images, Compose and CI pipelines for web apps.", 4, True, "intermediate", ["devops"]),
    ("ui-ux-design", "UI/UX Design Basics", "User research, wireframes, accessibility and visual hierarchy.", 3, True, "beginner", ["design", "frontend"]),
    ("distributed-systems", "Distributed Systems", "Replication, consensus, queues and scaling services under load.", 6, False, "advanced", ["backend", "devops"]),
]

LESSONS = {
    "modern-frontend": ["Welcome to the course", "Components and props", "Server Components", "Data fetching"],
    "backend-fastapi": ["Your first endpoint", "Validation with Pydantic", "Dependencies and auth"],
    "ai-integration": ["What an LLM can do", "Prompts as data", "Embeddings and search", "RAG with sources", "Failures and limits"],
}

STUDENTS = [
    ("Aigerim Sadykova", "aigerim@example.com"),
    ("Abilzhanova Akbota", "akbota@example.com"),
    ("Asel Omarova", "asel@example.com"),
    ("Daniyar Bekov", "daniyar@example.com"),
    ("Ernur Tulegenov", "ernur@example.com"),
    ("Madina Seitova", "madina@example.com"),
    ("Timur Akhmetov", "timur@example.com"),
    ("Zarina Nurlanova", "zarina@example.com"),
]

USERS = [
    ("admin@example.com", "admin", None, "admin-demo-password"),
    ("aigerim@example.com", "student", "aigerim@example.com", "aigerim-demo-pass"),
    ("akbota@example.com", "student", "akbota@example.com", "akbota-demo-pass"),
    ("asel@example.com", "student", "asel@example.com", "asel-demo-password"),
]

ENROLLMENTS = [
    ("aigerim@example.com", "modern-frontend"),
    ("aigerim@example.com", "ai-integration"),
    ("akbota@example.com", "modern-frontend"),
    ("akbota@example.com", "backend-fastapi"),
    ("akbota@example.com", "ai-integration"),
    ("daniyar@example.com", "databases-postgresql"),
    ("madina@example.com", "web-security"),
]

PROGRESS = [("akbota@example.com", "modern-frontend", 2), ("akbota@example.com", "ai-integration", 1)]


def ensure_video(lesson: Lesson) -> None:
    if lesson.video_key and storage.path_of(lesson.video_key).exists():
        return
    key = lesson.video_key or storage.final_key("mp4")
    shutil.copyfile(SAMPLE, storage.path_of(key))
    lesson.video_key, lesson.video_type, lesson.video_size = key, "mp4", SAMPLE.stat().st_size


def seed_catalog(db) -> None:
    tags: dict[str, Tag] = {t.name: t for t in db.scalars(select(Tag))}
    for course_id, title, description, credits, elective, level, names in COURSES:
        if db.get(Course, course_id) is not None:
            continue
        db.add(Course(id=course_id, title=title, description=description, credits=credits,
                      is_elective=elective, level=level))
        db.flush()
        for name in names:
            if name not in tags:
                tags[name] = Tag(name=name)
                db.add(tags[name])
                db.flush()
            db.add(CourseTag(course_id=course_id, tag_id=tags[name].id))
    for course_id, titles in LESSONS.items():
        existing = {lesson.position: lesson for lesson in db.scalars(
            select(Lesson).where(Lesson.course_id == course_id))}
        for position, title in enumerate(titles, start=1):
            lesson = existing.get(position)
            if lesson is None:
                lesson = Lesson(course_id=course_id, position=position, title=title,
                                description=f"Lesson {position} of the course: {title.lower()}.",
                                duration_seconds=12, is_preview=position == 1)
                db.add(lesson)
            ensure_video(lesson)
    db.commit()


def seed_people(db) -> None:
    students = {s.email: s for s in db.scalars(select(Student))}
    for name, email in STUDENTS:
        if email not in students:
            students[email] = Student(name=name, email=email)
            db.add(students[email])
    db.flush()
    users = set(db.scalars(select(User.email)))
    for email, role, student_email, password in USERS:
        if email not in users:
            student = students.get(student_email) if student_email else None
            db.add(User(email=email, role=role, password_hash=password_hash.hash(password),
                        student_id=student.id if student else None))
    for email, course_id in ENROLLMENTS:
        student = students[email]
        found = db.scalar(select(Enrollment).where(Enrollment.student_id == student.id,
                                                   Enrollment.course_id == course_id))
        if found is None:
            db.add(Enrollment(student_id=student.id, course_id=course_id))
    db.flush()
    for email, course_id, count in PROGRESS:
        student = students[email]
        lessons = db.scalars(select(Lesson).where(Lesson.course_id == course_id)
                             .order_by(Lesson.position)).all()[:count]
        for lesson in lessons:
            if db.get(LessonProgress, (student.id, lesson.id)) is None:
                db.add(LessonProgress(student_id=student.id, lesson_id=lesson.id))
    db.commit()


def seed_admin(db) -> None:
    if not settings.admin_email or not settings.admin_password:
        log.warning("ADMIN_EMAIL and ADMIN_PASSWORD are not set: no administrator created")
        return
    email = settings.admin_email.lower()
    if db.scalar(select(User).where(User.email == email)) is None:
        db.add(User(email=email, role="admin", password_hash=password_hash.hash(settings.admin_password)))
        db.commit()


def seed_embeddings(db) -> None:
    for course in db.scalars(select(Course)):
        ai.try_refresh(db, course)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    with SessionLocal() as session:
        seed_catalog(session)
        if settings.production:
            seed_admin(session)
        else:
            seed_people(session)
        seed_embeddings(session)
    print("demo data is ready")
