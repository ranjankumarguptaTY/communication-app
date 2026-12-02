"""AI interview schemas."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

InterviewStatus = Literal["in_progress", "completed"]


class OptionOut(BaseModel):
    key: str
    label: str


class InterviewOptionsOut(BaseModel):
    roles: list[OptionOut]
    experience_levels: list[OptionOut]
    questions_per_interview: int


class StartInterviewIn(BaseModel):
    role: str = Field(max_length=40)
    experience: str = Field(max_length=20)


class AnswerIn(BaseModel):
    transcript: str = Field(min_length=1, max_length=6000)
    duration_seconds: float | None = Field(default=None, ge=0, le=900)


class QuestionOut(BaseModel):
    index: int
    text: str
    answered: bool
    transcript: str | None = None
    score: int | None = None
    feedback: str | None = None
    strengths: list[str] = []
    improvements: list[str] = []


class InterviewOut(BaseModel):
    id: str
    role: str
    role_label: str
    experience: str
    status: InterviewStatus
    questions: list[QuestionOut]
    overall_score: int | None = None
    summary: str | None = None
    top_strengths: list[str] = []
    focus_areas: list[str] = []
    created_at: datetime


class InterviewSummaryOut(BaseModel):
    id: str
    role_label: str
    status: InterviewStatus
    overall_score: int | None = None
    created_at: datetime
