"""Assessment session schemas (module assessment, APS grand assessment, mocks)."""

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel

from app.modules.practice.schemas import ExerciseOut

SessionKind = Literal["module", "aps", "mock"]
SessionStatus = Literal["in_progress", "completed", "expired"]


class SessionItemOut(BaseModel):
    exercise: ExerciseOut
    answered: bool


class SessionOut(BaseModel):
    id: str
    kind: SessionKind
    title: str
    module: str | None = None
    mock_id: str | None = None
    status: SessionStatus
    started_at: datetime
    expires_at: datetime
    items: list[SessionItemOut]


class AnswerAckOut(BaseModel):
    answered: int
    total: int


class ItemResultOut(BaseModel):
    module: str
    exercise_id: str
    score: int
    feedback: dict[str, Any] = {}


class SessionResultOut(BaseModel):
    id: str
    kind: SessionKind
    title: str
    status: SessionStatus
    score: int
    passed: bool | None = None
    items: list[ItemResultOut]
    certificate_code: str | None = None
    aps_score: int | None = None
    completed_at: datetime | None = None


class SessionSummaryOut(BaseModel):
    id: str
    kind: SessionKind
    title: str
    status: SessionStatus
    score: int | None = None
    passed: bool | None = None
    started_at: datetime
