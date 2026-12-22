import logging
import os
import uuid
from pathlib import Path

from config import settings

log = logging.getLogger("catalog")

SIGNATURES = {"mp4": "video/mp4", "webm": "video/webm"}


def root() -> Path:
    path = Path(settings.video_dir)
    path.mkdir(parents=True, exist_ok=True)
    return path


def detect(head: bytes) -> str | None:
    if len(head) >= 8 and head[4:8] == b"ftyp":
        return "mp4"
    if head[:4] == b"\x1a\x45\xdf\xa3":
        return "webm"
    return None


def temp_path() -> Path:
    return root() / f".upload-{uuid.uuid4()}"


def final_key(kind: str) -> str:
    return f"{uuid.uuid4()}.{kind}"


def path_of(key: str) -> Path:
    path = (root() / key).resolve()
    if path.parent != root().resolve():
        raise ValueError("bad key")
    return path


def remove(key: str | None) -> None:
    if not key:
        return
    try:
        os.remove(path_of(key))
    except FileNotFoundError:
        pass
    except OSError:
        log.warning("could not delete a video file")
