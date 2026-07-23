from typing import Literal
from pydantic import BaseModel, Field

class QuizQuestionOut(BaseModel):
    id: int
    quiz_id: int
    course_id: int
    question: str
    options: list[str]
    correct_index: int
    explanation: str
    source_ref: str | None = None
    sort_order: int = 0


class QuizSummaryOut(BaseModel):
    id: int
    course_id: int
    title: str
    created_at: str
    question_count: int = 0


class QuizOut(QuizSummaryOut):
    questions: list[QuizQuestionOut] = []


class QuizGenerateRequest(BaseModel):
    count: int = Field(default=5, ge=1, le=20)
    title: str | None = Field(default=None, max_length=120)
    document_ids: list[int] = Field(default_factory=list, min_length=1)
    difficulty: Literal["easy", "medium", "hard"] = "medium"
