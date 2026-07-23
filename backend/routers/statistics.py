from fastapi import APIRouter, HTTPException, status
from backend.database.repositories import courses as course_repo
from backend.database.repositories import statistics as stats_repo
from backend.models.statistics import CourseStatisticsOut, StatisticsActivityIn

router = APIRouter(
    prefix="/api/courses/{course_id}/statistics",
    tags=["statistics"],
)


def _ensure_course(course_id: int) -> None:
    if course_repo.get_course(course_id) is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ders bulunamadı.",
        )


@router.get("", response_model=CourseStatisticsOut)
def get_course_statistics(course_id: int) -> CourseStatisticsOut:
    _ensure_course(course_id)
    stats = stats_repo.get_statistics(course_id)
    if stats is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ders bulunamadı.",
        )
    return CourseStatisticsOut(**stats)


@router.post("/activity", status_code=status.HTTP_204_NO_CONTENT)
def record_activity(course_id: int, payload: StatisticsActivityIn) -> None:
    _ensure_course(course_id)
    stats_repo.record_activity(
        course_id,
        study_seconds=payload.study_seconds,
        flashcard_studied=payload.flashcard_studied,
        quiz_correct=payload.quiz_correct,
        quiz_incorrect=payload.quiz_incorrect,
        quiz_completed=payload.quiz_completed,
    )
