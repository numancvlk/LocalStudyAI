from fastapi import APIRouter, HTTPException, status
from backend.database.repositories import chat as chat_repo
from backend.database.repositories import courses as course_repo
from backend.database.repositories import statistics as stats_repo
from backend.models.chat import (
    ChatMessageCreate,
    ChatMessageOut,
    ChatResponse,
    ChatSource,
)
from backend.services.chat import ChatServiceError, answer_question

router = APIRouter(
    prefix="/api/courses/{course_id}/chat",
    tags=["chat"],
)


def _ensure_course(course_id: int) -> None:
    if course_repo.get_course(course_id) is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ders bulunamadı.",
        )


def _to_out(item: dict) -> ChatMessageOut:
    sources = [
        ChatSource(
            filename=str(src.get("filename") or ""),
            page=int(src.get("page") or 0),
            document_id=src.get("document_id"),
        )
        for src in (item.get("sources") or [])
    ]
    return ChatMessageOut(
        id=item["id"],
        course_id=item["course_id"],
        role=item["role"],
        content=item["content"],
        sources=sources,
        created_at=item["created_at"],
    )


@router.get("", response_model=list[ChatMessageOut])
def list_chat(course_id: int) -> list[ChatMessageOut]:
    _ensure_course(course_id)
    return [_to_out(item) for item in chat_repo.list_messages(course_id)]


@router.delete("", status_code=status.HTTP_204_NO_CONTENT)
def clear_chat(course_id: int) -> None:
    _ensure_course(course_id)
    chat_repo.delete_messages(course_id)


@router.post("", response_model=ChatResponse, status_code=status.HTTP_201_CREATED)
def post_chat(course_id: int, payload: ChatMessageCreate) -> ChatResponse:
    _ensure_course(course_id)
    message = payload.message.strip()
    if not message:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Mesaj boş olamaz.",
        )

    try:
        result = answer_question(
            course_id,
            message,
            document_ids=list(payload.document_ids or []),
        )
    except ChatServiceError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc

    stats_repo.touch_study(course_id)

    return ChatResponse(
        user_message=_to_out(result["user_message"]),
        assistant_message=_to_out(result["assistant_message"]),
    )
