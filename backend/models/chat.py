from pydantic import BaseModel, Field

class ChatSource(BaseModel):
    filename: str
    page: int
    document_id: int | None = None


class ChatMessageCreate(BaseModel):
    message: str = Field(..., min_length=1, max_length=4000)
    document_ids: list[int] = Field(default_factory=list)


class ChatMessageOut(BaseModel):
    id: int
    course_id: int
    role: str
    content: str
    sources: list[ChatSource] = []
    created_at: str


class ChatResponse(BaseModel):
    user_message: ChatMessageOut
    assistant_message: ChatMessageOut
