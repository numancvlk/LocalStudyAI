from __future__ import annotations
import shutil
from backend.config.settings import get_settings
from backend.rag.vectorstore import delete_course_collection

def cleanup_course_local_data(course_id: int) -> None:
    settings = get_settings()
    course_upload_dir = settings.upload_folder / str(course_id)
    if course_upload_dir.is_dir():
        shutil.rmtree(course_upload_dir, ignore_errors=True)

    delete_course_collection(course_id)
