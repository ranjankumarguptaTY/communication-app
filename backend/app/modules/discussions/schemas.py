"""Group discussion schemas."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, model_validator

DiscussionStatus = Literal["in_progress", "completed"]


class TopicOut(BaseModel):
    key: str
    title: str
    category: str


class ParticipantOut(BaseModel):
    key: str
    name: str
    stance: str


class DiscussionOptionsOut(BaseModel):
    topics: list[TopicOut]
    participants: list[ParticipantOut]
    max_turns: int
    custom_topic_max: int


class StartDiscussionIn(BaseModel):
    topic_key: str | None = Field(default=None, max_length=40)
    custom_topic: str | None = Field(default=None, max_length=150)

    @model_validator(mode="after")
    def one_topic(self) -> "StartDiscussionIn":
        if bool(self.topic_key) == bool(self.custom_topic and self.custom_topic.strip()):
            raise ValueError("Choose a topic or type your own, not both.")
        return self


class TurnIn(BaseModel):
    """The student's spoken turn; empty means they let the others speak."""

    transcript: str = Field(default="", max_length=3000)
    duration_seconds: float | None = Field(default=None, ge=0, le=600)


class LineOut(BaseModel):
    speaker: str
    text: str


class CriterionOut(BaseModel):
    name: str
    score: int
    comment: str


class DiscussionOut(BaseModel):
    id: str
    topic: str
    status: DiscussionStatus
    participants: list[ParticipantOut]
    lines: list[LineOut]
    student_turns: int
    max_turns: int
    overall_score: int | None = None
    criteria: list[CriterionOut] = []
    summary: str | None = None
    strengths: list[str] = []
    improvements: list[str] = []
    created_at: datetime


class DiscussionSummaryOut(BaseModel):
    id: str
    topic: str
    status: DiscussionStatus
    overall_score: int | None = None
    created_at: datetime
