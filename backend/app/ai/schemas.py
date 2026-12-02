"""Structured-output models returned by the AI scorer."""

from typing import Literal

from pydantic import BaseModel

DimensionName = Literal[
    "fluency",
    "pronunciation",
    "grammar",
    "vocabulary",
    "comprehension",
    "writing",
    "thoroughness",
    "attention",
]


class DimensionScore(BaseModel):
    name: DimensionName
    score: int  # 0-100
    reason: str


class AIScore(BaseModel):
    overall: int  # 0-100
    dimensions: list[DimensionScore]
    summary: str
    strengths: list[str]
    improvements: list[str]
    corrected_version: str


class InterviewQuestions(BaseModel):
    questions: list[str]


class InterviewAnswerScore(BaseModel):
    score: int  # 0-100
    feedback: str
    strengths: list[str]
    improvements: list[str]


class InterviewSummary(BaseModel):
    overall_score: int
    summary: str
    top_strengths: list[str]
    focus_areas: list[str]
