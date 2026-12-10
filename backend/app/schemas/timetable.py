from datetime import time
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class TimetableCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    day: Literal["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]

    start_time: str

    end_time: str

    room: str = Field(min_length=1, max_length=100)

    subject_id: int = Field(gt=0)

    faculty_id: int = Field(gt=0)

    @model_validator(mode="after")
    def valid_time_range(self):
        try:
            start = time.fromisoformat(self.start_time)
            end = time.fromisoformat(self.end_time)
        except ValueError as exc:
            raise ValueError("Enter times in HH:MM format") from exc
        if start.second or end.second or start.microsecond or end.microsecond:
            raise ValueError("Use minute precision for schedule times")
        if start.tzinfo or end.tzinfo or start >= end:
            raise ValueError("End time must be after start time on the same day")
        self.start_time = start.isoformat(timespec="seconds")
        self.end_time = end.isoformat(timespec="seconds")
        return self
