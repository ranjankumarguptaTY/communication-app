"""AI HR interview schemas."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

from app.modules.interview.question_bank import JD_MAX, ROLE_MAX

InterviewStatus = Literal["in_progress", "completed"]


class InterviewOptionsOut(BaseModel):
    questions_per_interview: int
    role_max: int
    job_description_max: int


class StartInterviewIn(BaseModel):
    """The role is typed by the student; the job description and resume are optional."""

    role: str = Field(min_length=2, max_length=ROLE_MAX)
    job_description: str | None = Field(default=None, max_length=JD_MAX)
    use_resume: bool = True


class AnswerIn(BaseModel):
    transcript: str = Field(min_length=1, max_length=6000)
    duration_seconds: float | None = Field(default=None, ge=0, le=900)


class QuestionOut(BaseModel):
    """Scores, criteria and feedback stay empty until the interview is finished."""

    index: int
    text: str
    kind: Literal["main", "cross"] = "main"
    question_kind: str | None = None
    answered: bool
    transcript: str | None = None
    score: int | None = None
    criteria: dict[str, int | None] | None = None
    feedback: str | None = None
    strengths: list[str] = []
    improvements: list[str] = []


class InterviewOut(BaseModel):
    id: str
    role: str
    has_job_description: bool = False
    used_resume: bool = False
    status: InterviewStatus
    questions: list[QuestionOut]
    main_questions: int
    main_asked: int
    overall_score: int | None = None
    readiness: str | None = None
    criteria: dict[str, int | None] | None = None
    summary: str | None = None
    top_strengths: list[str] = []
    focus_areas: list[str] = []
    created_at: datetime


class InterviewSummaryOut(BaseModel):
    id: str
    role: str
    status: InterviewStatus
    overall_score: int | None = None
    created_at: datetime
