from fastapi import APIRouter, HTTPException, status
from backend.database.repositories import courses as course_repo
from backend.database.repositories import quizzes as quiz_repo
from backend.models.quizzes import (
    QuizGenerateRequest,
    QuizOut,
    QuizQuestionOut,
    QuizSummaryOut,
)
from backend.services.quizzes import QuizServiceError, generate_quiz

router = APIRouter(
    prefix="/api/courses/{course_id}/quizzes",
    tags=["quizzes"],
)


def _ensure_course(course_id: int) -> None:
    if course_repo.get_course(course_id) is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ders bulunamadı.",
        )


def _question_to_out(item: dict) -> QuizQuestionOut:
    return QuizQuestionOut(
        id=item["id"],
        quiz_id=item["quiz_id"],
        course_id=item["course_id"],
        question=item["question"],
        options=item.get("options") or [],
        correct_index=item["correct_index"],
        explanation=item["explanation"],
        source_ref=item.get("source_ref"),
        sort_order=item.get("sort_order") or 0,
    )


def _summary_to_out(item: dict) -> QuizSummaryOut:
    return QuizSummaryOut(
        id=item["id"],
        course_id=item["course_id"],
        title=item["title"],
        created_at=item["created_at"],
        question_count=item.get("question_count") or 0,
    )


def _to_out(item: dict) -> QuizOut:
    questions = item.get("questions") or []
    return QuizOut(
        id=item["id"],
        course_id=item["course_id"],
        title=item["title"],
        created_at=item["created_at"],
        question_count=item.get("question_count") or len(questions),
        questions=[_question_to_out(q) for q in questions],
    )


@router.get("", response_model=list[QuizSummaryOut])
def list_quizzes(course_id: int) -> list[QuizSummaryOut]:
    _ensure_course(course_id)
    return [_summary_to_out(item) for item in quiz_repo.list_quizzes(course_id)]


@router.post(
    "/generate",
    response_model=QuizOut,
    status_code=status.HTTP_201_CREATED,
)
def create_quiz(
    course_id: int,
    payload: QuizGenerateRequest,
) -> QuizOut:
    _ensure_course(course_id)
    try:
        created = generate_quiz(
            course_id,
            count=payload.count,
            title=payload.title,
            document_ids=payload.document_ids,
            difficulty=payload.difficulty,
        )
    except QuizServiceError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc
    return _to_out(created)


@router.get("/{quiz_id}", response_model=QuizOut)
def get_quiz(course_id: int, quiz_id: int) -> QuizOut:
    _ensure_course(course_id)
    quiz = quiz_repo.get_quiz(course_id, quiz_id)
    if quiz is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Test bulunamadı.",
        )
    return _to_out(quiz)


@router.delete("/{quiz_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_quiz(course_id: int, quiz_id: int) -> None:
    _ensure_course(course_id)
    deleted = quiz_repo.delete_quiz(course_id, quiz_id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Test bulunamadı.",
        )
