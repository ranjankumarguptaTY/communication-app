"""Practice request/response schemas."""

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field

ProgressStatus = Literal["learning", "assessment_unlocked", "completed"]
AttemptContext = Literal["practice", "assessment", "aps", "mock"]


class ModuleOut(BaseModel):
    key: str
    title: str
    description: str
    skill: str
    kind: str
    tags: list[str]
    dimensions: list[str]


class ExerciseOut(BaseModel):
    id: str
    module: str
    kind: str
    difficulty: int
    data: dict[str, Any]


class SubmitIn(BaseModel):
    exercise_id: str = Field(min_length=24, max_length=24)
    transcript: str | None = Field(default=None, max_length=5000)
    text: str | None = Field(default=None, max_length=12000)
    answers: dict[str, int] | None = Field(default=None, max_length=30)
    arrangement: list[str] | None = Field(default=None, max_length=60)
    duration_seconds: float | None = Field(default=None, ge=0, le=900)


class ProgressOut(BaseModel):
    module: str
    title: str
    accuracy: float
    attempts_count: int
    status: ProgressStatus
    best_assessment_score: int | None = None
    completed_at: datetime | None = None
    unlock_threshold: float


class AttemptOut(BaseModel):
    id: str
    module: str
    exercise_id: str
    context: AttemptContext
    score: int
    dimensions: dict[str, int]
    feedback: dict[str, Any]
    created_at: datetime


class PracticeResultOut(BaseModel):
    attempt: AttemptOut
    progress: ProgressOut


class AttemptListOut(BaseModel):
    items: list[AttemptOut]
