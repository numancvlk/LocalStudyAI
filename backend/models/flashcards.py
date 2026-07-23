from typing import Literal
from pydantic import BaseModel, Field

class FlashcardCardOut(BaseModel):
    id: int
    course_id: int
    set_id: int | None = None
    front: str
    back: str
    source_ref: str | None = None
    created_at: str


class FlashcardSetSummaryOut(BaseModel):
    id: int
    course_id: int
    title: str
    created_at: str
    card_count: int = 0


class FlashcardSetOut(FlashcardSetSummaryOut):
    cards: list[FlashcardCardOut] = []


class FlashcardGenerateRequest(BaseModel):
    count: int = Field(default=6, ge=1, le=30)
    title: str | None = Field(default=None, max_length=120)
    document_ids: list[int] = Field(default_factory=list, min_length=1)
    difficulty: Literal["easy", "medium", "hard"] = "medium"


FlashcardOut = FlashcardCardOut
