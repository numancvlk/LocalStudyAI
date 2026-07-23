from pydantic import BaseModel, Field

class CourseCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=80)

class CourseUpdate(BaseModel):
    name: str = Field(..., min_length=1, max_length=80)

class CourseOut(BaseModel):
    id: int
    name: str
    created_at: str
