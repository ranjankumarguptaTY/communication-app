"""Resume schemas. The text is the student's own; the file itself is never kept."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

ResumeSource = Literal["pdf", "docx", "text", "pasted"]


class ResumeProfileOut(BaseModel):
    headline: str = ""
    skills: list[str] = []
    projects: list[str] = []
    education: str = ""
    experience: list[str] = []


class ResumeOut(BaseModel):
    file_name: str | None
    source: ResumeSource
    chars: int
    text: str
    profile: ResumeProfileOut
    uploaded_at: datetime


class ResumeTextIn(BaseModel):
    text: str = Field(min_length=1, max_length=20_000)
