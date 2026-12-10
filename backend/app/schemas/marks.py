from pydantic import BaseModel, Field


class MarksCreate(BaseModel):

    student_id: int
    course_id: int
    exam_type: str
    marks_obtained: int = Field(ge=0, le=100)