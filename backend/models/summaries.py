from typing import Literal
from pydantic import BaseModel, Field

class SummarySectionOut(BaseModel):
    heading: str
    text: str
    source_ref: str | None = None
    filename: str | None = None

class SummaryListItemOut(BaseModel):
    id: int
    course_id: int
    title: str
    length: Literal["short", "medium", "long"]
    created_at: str
    section_count: int = 0
    document_names: list[str] = []

class SummaryOut(SummaryListItemOut):
    sections: list[SummarySectionOut] = []

class SummaryGenerateRequest(BaseModel):
    title: str | None = Field(default=None, max_length=120)
    document_ids: list[int] = Field(default_factory=list, min_length=1)
    length: Literal["short", "medium", "long"] = "medium"
