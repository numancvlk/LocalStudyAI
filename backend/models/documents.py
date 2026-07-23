from pydantic import BaseModel

class DocumentOut(BaseModel):
    id: int
    course_id: int
    filename: str
    page_count: int | None = None
    status: str
    created_at: str
