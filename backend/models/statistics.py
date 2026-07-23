from pydantic import BaseModel, Field

class DailyStudyPoint(BaseModel):
    date: str
    study_seconds: int

class DailySuccessPoint(BaseModel):
    date: str
    success_percentage: float | None

class HeatmapCell(BaseModel):
    date: str
    level: int

class CourseStatisticsOut(BaseModel):
    course_id: int
    total_study_seconds: int
    last_study_at: str | None
    document_count: int
    flashcard_count: int
    quiz_count: int
    summary_count: int = 0
    questions_asked: int
    quizzes_completed: int
    flashcards_studied: int
    correct_answers: int
    incorrect_answers: int
    success_percentage: float | None
    streak_days: int
    weekly_study: list[DailyStudyPoint]
    success_trend: list[DailySuccessPoint]
    heatmap: list[HeatmapCell]

class StatisticsActivityIn(BaseModel):
    study_seconds: int = Field(default=0, ge=0, le=86400)
    flashcard_studied: int = Field(default=0, ge=0, le=100)
    quiz_correct: int = Field(default=0, ge=0, le=100)
    quiz_incorrect: int = Field(default=0, ge=0, le=100)
    quiz_completed: int = Field(default=0, ge=0, le=10)
