from fastapi import APIRouter, BackgroundTasks, File, HTTPException, UploadFile, status
from backend.database.repositories import courses as course_repo
from backend.database.repositories import documents as document_repo
from backend.models.documents import DocumentOut
from backend.rag.cleaner import clean_extracted_pdf
from backend.rag.extracted_store import save_extracted_pages
from backend.rag.indexer import index_document_task
from backend.rag.pdf_loader import (
    PdfProcessingError,
    ScannedPdfError,
    extract_pdf_text,
)
from backend.rag.vectorstore import delete_document_chunks
from backend.utils.uploads import delete_stored_file, save_upload_bytes

router = APIRouter(
    prefix="/api/courses/{course_id}/documents",
    tags=["documents"],
)

def _ensure_course(course_id: int) -> None:
    if course_repo.get_course(course_id) is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ders bulunamadı.",
        )


def _to_out(item: dict) -> DocumentOut:
    return DocumentOut(
        id=item["id"],
        course_id=item["course_id"],
        filename=item["filename"],
        page_count=item.get("page_count"),
        status=item["status"],
        created_at=item["created_at"],
    )


@router.get("", response_model=list[DocumentOut])
def list_documents(course_id: int) -> list[DocumentOut]:
    _ensure_course(course_id)
    return [_to_out(item) for item in document_repo.list_documents(course_id)]


@router.post("", response_model=DocumentOut, status_code=status.HTTP_201_CREATED)
async def upload_document(
    course_id: int,
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
) -> DocumentOut:
    _ensure_course(course_id)

    original_name = file.filename or "document.pdf"
    content_type = (file.content_type or "").lower()
    is_pdf_name = original_name.lower().endswith(".pdf")
    is_pdf_type = content_type in ("application/pdf", "application/x-pdf")

    if not (is_pdf_name or is_pdf_type):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Yalnızca PDF dosyaları desteklenir.",
        )

    content = await file.read()
    if not content:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Boş dosya yüklenemez.",
        )

    if not content.startswith(b"%PDF"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Geçersiz PDF dosyası.",
        )

    try:
        extracted = extract_pdf_text(content)
        cleaned = clean_extracted_pdf(extracted)
        if not cleaned.pages:
            raise ScannedPdfError(
                "Bu PDF metin içermiyor. Taranmış veya görsel tabanlı belgeler desteklenmez."
            )
    except ScannedPdfError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc
    except PdfProcessingError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    stored_path = save_upload_bytes(course_id, original_name, content)
    save_extracted_pages(stored_path, cleaned)

    created = document_repo.create_document(
        course_id=course_id,
        filename=original_name,
        stored_path=str(stored_path),
        status="indexing",
        page_count=cleaned.page_count,
    )

    background_tasks.add_task(index_document_task, course_id, created["id"])
    return _to_out(created)


@router.post("/{document_id}/reindex", response_model=DocumentOut)
def reindex_document(
    course_id: int,
    document_id: int,
    background_tasks: BackgroundTasks,
) -> DocumentOut:
    _ensure_course(course_id)
    document = document_repo.get_document(course_id, document_id)
    if document is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Belge bulunamadı.",
        )

    document_repo.update_document(course_id, document_id, status="indexing")
    background_tasks.add_task(index_document_task, course_id, document_id)

    updated = document_repo.get_document(course_id, document_id)
    return _to_out(updated or document)


@router.delete("/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_document(course_id: int, document_id: int) -> None:
    _ensure_course(course_id)
    deleted = document_repo.delete_document(course_id, document_id)
    if deleted is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Belge bulunamadı.",
        )
    delete_stored_file(deleted["stored_path"])
    delete_document_chunks(course_id, document_id)
