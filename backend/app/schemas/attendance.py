from pydantic import BaseModel, Field
from datetime import date
from typing import Literal


class AttendanceCreate(BaseModel):

    student_id: int
    course_id: int
    date: date
    status: Literal["Present", "Absent", "Late", "Excused"]

class AttendanceDecision(BaseModel):
    student_id: int = Field(gt=0)
    status: Literal["Present", "Absent", "Late", "Excused"]


class AttendanceBatch(BaseModel):
    course_id: int = Field(gt=0)
    date: date
    records: list[AttendanceDecision] = Field(min_length=1, max_length=1000)
