from fastapi import APIRouter, HTTPException, status
from backend.database.repositories import courses as course_repo
from backend.database.repositories import flashcards as flashcard_repo
from backend.models.flashcards import (
    FlashcardCardOut,
    FlashcardGenerateRequest,
    FlashcardSetOut,
    FlashcardSetSummaryOut,
)
from backend.services.flashcards import FlashcardServiceError, generate_flashcards

router = APIRouter(
    prefix="/api/courses/{course_id}/flashcards",
    tags=["flashcards"],
)


def _ensure_course(course_id: int) -> None:
    if course_repo.get_course(course_id) is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ders bulunamadı.",
        )


def _card_to_out(item: dict) -> FlashcardCardOut:
    return FlashcardCardOut(
        id=item["id"],
        course_id=item["course_id"],
        set_id=item.get("set_id"),
        front=item["front"],
        back=item["back"],
        source_ref=item.get("source_ref"),
        created_at=item["created_at"],
    )


def _summary_to_out(item: dict) -> FlashcardSetSummaryOut:
    return FlashcardSetSummaryOut(
        id=item["id"],
        course_id=item["course_id"],
        title=item["title"],
        created_at=item["created_at"],
        card_count=item.get("card_count") or 0,
    )


def _set_to_out(item: dict) -> FlashcardSetOut:
    return FlashcardSetOut(
        id=item["id"],
        course_id=item["course_id"],
        title=item["title"],
        created_at=item["created_at"],
        card_count=item.get("card_count") or len(item.get("cards") or []),
        cards=[_card_to_out(card) for card in item.get("cards") or []],
    )


@router.get("", response_model=list[FlashcardSetSummaryOut])
def list_flashcard_sets(course_id: int) -> list[FlashcardSetSummaryOut]:
    _ensure_course(course_id)
    return [_summary_to_out(item) for item in flashcard_repo.list_sets(course_id)]


@router.post(
    "/generate",
    response_model=FlashcardSetOut,
    status_code=status.HTTP_201_CREATED,
)
def create_flashcard_set(
    course_id: int,
    payload: FlashcardGenerateRequest,
) -> FlashcardSetOut:
    _ensure_course(course_id)
    try:
        created = generate_flashcards(
            course_id,
            count=payload.count,
            title=payload.title,
            document_ids=payload.document_ids,
            difficulty=payload.difficulty,
        )
    except FlashcardServiceError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc
    return _set_to_out(created)


@router.get("/{set_id}", response_model=FlashcardSetOut)
def get_flashcard_set(course_id: int, set_id: int) -> FlashcardSetOut:
    _ensure_course(course_id)
    item = flashcard_repo.get_set(course_id, set_id)
    if item is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Flashcard seti bulunamadı.",
        )
    return _set_to_out(item)


@router.delete("/{set_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_flashcard_set(course_id: int, set_id: int) -> None:
    _ensure_course(course_id)
    deleted = flashcard_repo.delete_set(course_id, set_id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Flashcard seti bulunamadı.",
        )
