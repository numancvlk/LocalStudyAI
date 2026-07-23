from __future__ import annotations
import re
from pathlib import Path
from backend.config.settings import get_settings

_SAFE_NAME = re.compile(r"[^A-Za-z0-9._-]+")

def course_upload_dir(course_id: int) -> Path:
    settings = get_settings()
    path = settings.upload_folder / str(course_id)
    path.mkdir(parents=True, exist_ok=True)
    return path


def sanitize_filename(filename: str) -> str:
    name = Path(filename).name.strip() or ""
    name = _SAFE_NAME.sub("_", name)
    if not name.lower().endswith(".pdf"):
        name = f"{name}.pdf"
    return name[:180]


def build_stored_filename(original_filename: str) -> str:
    return sanitize_filename(original_filename)


def save_upload_bytes(course_id: int, original_filename: str, content: bytes) -> Path:
    stored_name = build_stored_filename(original_filename)
    target = course_upload_dir(course_id) / stored_name
    target.write_bytes(content)
    return target


def delete_stored_file(stored_path: str | Path) -> None:
    path = Path(stored_path)
    if path.is_file():
        path.unlink(missing_ok=True)

    from backend.rag.extracted_store import delete_extracted_sidecar

    delete_extracted_sidecar(path)
