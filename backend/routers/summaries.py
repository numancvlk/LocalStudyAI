from fastapi import APIRouter, HTTPException, status
from backend.database.repositories import courses as course_repo
from backend.database.repositories import summaries as summary_repo
from backend.models.summaries import (
    SummaryGenerateRequest,
    SummaryListItemOut,
    SummaryOut,
    SummarySectionOut,
)
from backend.services.summaries import SummaryServiceError, generate_summary

router = APIRouter(
    prefix="/api/courses/{course_id}/summaries",
    tags=["summaries"],
)


def _ensure_course(course_id: int) -> None:
    if course_repo.get_course(course_id) is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ders bulunamadı.",
        )


def _section_to_out(item: dict) -> SummarySectionOut:
    return SummarySectionOut(
        heading=item.get("heading") or "",
        text=item.get("text") or "",
        source_ref=item.get("source_ref"),
        filename=item.get("filename"),
    )


def _list_to_out(item: dict) -> SummaryListItemOut:
    return SummaryListItemOut(
        id=item["id"],
        course_id=item["course_id"],
        title=item["title"],
        length=item["length"],
        created_at=item["created_at"],
        section_count=item.get("section_count") or 0,
        document_names=item.get("document_names") or [],
    )


def _to_out(item: dict) -> SummaryOut:
    sections = item.get("sections") or []
    return SummaryOut(
        id=item["id"],
        course_id=item["course_id"],
        title=item["title"],
        length=item["length"],
        created_at=item["created_at"],
        section_count=item.get("section_count") or len(sections),
        document_names=item.get("document_names") or [],
        sections=[_section_to_out(s) for s in sections],
    )


@router.get("", response_model=list[SummaryListItemOut])
def list_summaries(course_id: int) -> list[SummaryListItemOut]:
    _ensure_course(course_id)
    return [_list_to_out(item) for item in summary_repo.list_summaries(course_id)]


@router.post(
    "/generate",
    response_model=SummaryOut,
    status_code=status.HTTP_201_CREATED,
)
def create_summary(
    course_id: int,
    payload: SummaryGenerateRequest,
) -> SummaryOut:
    _ensure_course(course_id)
    try:
        created = generate_summary(
            course_id,
            title=payload.title,
            document_ids=payload.document_ids,
            length=payload.length,
        )
    except SummaryServiceError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc
    return _to_out(created)


@router.get("/{summary_id}", response_model=SummaryOut)
def get_summary(course_id: int, summary_id: int) -> SummaryOut:
    _ensure_course(course_id)
    summary = summary_repo.get_summary(course_id, summary_id)
    if summary is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Özet bulunamadı.",
        )
    return _to_out(summary)


@router.delete("/{summary_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_summary(course_id: int, summary_id: int) -> None:
    _ensure_course(course_id)
    deleted = summary_repo.delete_summary(course_id, summary_id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Özet bulunamadı.",
        )
