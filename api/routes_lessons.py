import logging
import os
import re

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse, StreamingResponse
from starlette.requests import ClientDisconnect

import services
import storage
from auth import AdminUser, CurrentUser, OptionalUser
from config import settings
from deps import SessionDep, forbidden
from models import Lesson, User
from schemas import (
    LessonAdmin,
    LessonDetail,
    LessonIn,
    LessonPublic,
    ProgressIn,
)
from services import ServiceError

router = APIRouter(tags=["lessons"])
log = logging.getLogger("catalog")

CHUNK = 1024 * 1024
RANGE = re.compile(r"^bytes=(\d*)-(\d*)$")
NOT_FOUND = {404: {"description": "lesson-not-found"}}


def admin_view(lesson: Lesson) -> LessonAdmin:
    return LessonAdmin(
        id=lesson.id,
        position=lesson.position,
        title=lesson.title,
        duration_seconds=lesson.duration_seconds,
        is_preview=lesson.is_preview,
        description=lesson.description,
        has_video=lesson.video_key is not None,
        video_type=lesson.video_type,
        video_size=lesson.video_size,
    )


def readable_lesson(db, lesson_id: int, user: User) -> Lesson:
    is_admin = user.role == "admin"
    lesson = services.get_lesson(db, lesson_id, include_drafts=is_admin)
    if is_admin or (lesson.is_preview and lesson.video_key):
        return lesson
    if services.is_enrolled(db, user.student_id, lesson.course_id):
        return lesson
    raise forbidden("Enrollment required")


@router.get("/courses/{course_id}/lessons", summary="Lessons of a course",
            responses={200: {"model": list[LessonAdmin]}, 404: {"description": "course-not-found"}})
def list_lessons(course_id: str, db: SessionDep, user: OptionalUser):
    is_admin = user is not None and user.role == "admin"
    lessons = services.list_lessons(db, course_id, include_drafts=is_admin)
    model = admin_view if is_admin else LessonPublic.model_validate
    return JSONResponse([model(lesson).model_dump(by_alias=True) for lesson in lessons])


@router.post("/courses/{course_id}/lessons", response_model=LessonAdmin,
             status_code=201, summary="Create a draft lesson (admin)",
             responses={404: {"description": "course-not-found"}})
def create_lesson(course_id: str, data: LessonIn, db: SessionDep, _: AdminUser):
    return admin_view(services.create_lesson(db, course_id, data.model_dump()))


@router.get("/lessons/{lesson_id}", response_model=LessonDetail,
            summary="Lesson details", responses=NOT_FOUND)
def get_lesson(lesson_id: int, db: SessionDep, user: CurrentUser):
    lesson = readable_lesson(db, lesson_id, user)
    return LessonDetail(
        id=lesson.id,
        course_id=lesson.course_id,
        position=lesson.position,
        title=lesson.title,
        description=lesson.description,
        duration_seconds=lesson.duration_seconds,
        is_preview=lesson.is_preview,
        has_video=lesson.video_key is not None,
    )


@router.put("/lessons/{lesson_id}", response_model=LessonAdmin,
            summary="Edit a lesson (admin)", responses=NOT_FOUND)
def update_lesson(lesson_id: int, data: LessonIn, db: SessionDep, _: AdminUser):
    lesson = services.get_lesson(db, lesson_id, include_drafts=True)
    values = data.model_dump()
    if values["position"] is None:
        values.pop("position")
    return admin_view(services.update_lesson(db, lesson, values))


@router.delete("/lessons/{lesson_id}", status_code=204,
               summary="Delete a lesson (admin)", responses=NOT_FOUND)
def delete_lesson(lesson_id: int, db: SessionDep, _: AdminUser):
    services.delete_lesson(db, services.get_lesson(db, lesson_id, include_drafts=True))


@router.put("/lessons/{lesson_id}/video", response_model=LessonAdmin,
            summary="Upload a video (admin): the body is the file itself",
            responses={**NOT_FOUND, 413: {"description": "video-too-large"},
                       415: {"description": "unsupported-video-type"}})
async def upload_video(lesson_id: int, request: Request, db: SessionDep, _: AdminUser):
    lesson = services.get_lesson(db, lesson_id, include_drafts=True)
    limit = settings.max_video_mb * 1024 * 1024
    declared = request.headers.get("content-length")
    if declared and declared.isdigit() and int(declared) > limit:
        raise ServiceError("VIDEO_TOO_LARGE", f"The file is larger than {settings.max_video_mb} MB")
    temp = storage.temp_path()
    size, head, kind = 0, b"", None
    try:
        with open(temp, "wb") as out:
            async for chunk in request.stream():
                size += len(chunk)
                if size > limit:
                    raise ServiceError("VIDEO_TOO_LARGE", f"The file is larger than {settings.max_video_mb} MB")
                if kind is None:
                    head += chunk
                    if len(head) >= 12:
                        kind = storage.detect(head)
                        if kind is None:
                            raise ServiceError("UNSUPPORTED_VIDEO_TYPE", "Only MP4 and WebM files are accepted")
                out.write(chunk)
        if kind is None:
            kind = storage.detect(head)
        if kind is None or size == 0:
            raise ServiceError("UNSUPPORTED_VIDEO_TYPE", "Only MP4 and WebM files are accepted")
        key = storage.final_key(kind)
        os.replace(temp, storage.path_of(key))
    except (ServiceError, ClientDisconnect, OSError):
        temp.unlink(missing_ok=True)
        raise
    return admin_view(services.attach_video(db, lesson, key, kind, size))


def parse_range(header: str | None, size: int):
    if header is None:
        return None
    match = RANGE.match(header.strip())
    if not match or (match.group(1) == "" and match.group(2) == ""):
        return "invalid"
    first, last = match.groups()
    if first == "":
        length = int(last)
        if length == 0:
            return "invalid"
        return max(size - length, 0), size - 1
    start = int(first)
    end = int(last) if last else size - 1
    if start >= size or end < start:
        return "invalid"
    return start, min(end, size - 1)


def read_file(path, start: int, length: int):
    with open(path, "rb") as source:
        source.seek(start)
        left = length
        while left > 0:
            data = source.read(min(CHUNK, left))
            if not data:
                break
            left -= len(data)
            yield data


@router.get("/lessons/{lesson_id}/video", summary="Watch a lesson video (Range supported)",
            responses={**NOT_FOUND, 206: {"description": "a part of the file"},
                       416: {"description": "range not satisfiable"}})
def lesson_video(lesson_id: int, request: Request, db: SessionDep, user: CurrentUser):
    lesson = readable_lesson(db, lesson_id, user)
    if lesson.video_key is None:
        raise ServiceError("VIDEO_NOT_FOUND", "The lesson has no video")
    path = storage.path_of(lesson.video_key)
    if not path.exists():
        log.error("video file of lesson %s is missing on disk", lesson.id)
        raise ServiceError("VIDEO_NOT_FOUND", "The video file is missing")
    size = path.stat().st_size
    headers = {
        "Accept-Ranges": "bytes",
        "X-Content-Type-Options": "nosniff",
        "Cache-Control": "private",
    }
    media = storage.SIGNATURES[lesson.video_type]
    part = parse_range(request.headers.get("range"), size)
    if part == "invalid":
        from problem import BASE, problem

        return problem(request, 416, "Range Not Satisfiable", "The range is outside the file",
                       type=BASE + "range-not-satisfiable",
                       headers={"Content-Range": f"bytes */{size}"})
    if part is None:
        headers["Content-Length"] = str(size)
        return StreamingResponse(read_file(path, 0, size), media_type=media, headers=headers)
    start, end = part
    length = end - start + 1
    headers["Content-Range"] = f"bytes {start}-{end}/{size}"
    headers["Content-Length"] = str(length)
    return StreamingResponse(read_file(path, start, length), status_code=206,
                             media_type=media, headers=headers)


@router.put("/lessons/{lesson_id}/progress", summary="Mark a lesson completed",
            responses={**NOT_FOUND, 200: {"description": "the new course progress"}})
def set_progress(lesson_id: int, data: ProgressIn, db: SessionDep, user: CurrentUser):
    lesson = services.get_lesson(db, lesson_id, include_drafts=user.role == "admin")
    if user.role == "admin" or not services.is_enrolled(db, user.student_id, lesson.course_id):
        raise forbidden("Only an enrolled student can mark lessons")
    services.set_progress(db, user.student_id, lesson, data.completed)
    progress = services.course_progress(db, user.student_id, lesson.course_id)
    from schemas import ProgressOut

    return ProgressOut.model_validate(progress, from_attributes=True)
