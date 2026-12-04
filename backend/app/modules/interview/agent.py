"""The HR interview agent (`rhetora-hr-interview`): read_resume, turn and final.

Builds each request from the stored interview and reads the reply into models.
The interview keeps all state; the agent keeps none.
"""

from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator

from app.ai import rhetora_agents
from app.core.config import get_settings

CRITERIA = ("relevance", "structure", "examples", "communication", "manner")
Ending = Literal["completed", "submitted", "time_over"]
PLAN = {"main_questions": 7, "max_cross_questions": 3}


def _clamp(value: Any, top: int = 100) -> int | None:
    if value is None or isinstance(value, bool):
        return None
    try:
        return max(0, min(top, round(float(value))))
    except (TypeError, ValueError):
        return None


class AnswerScore(BaseModel):
    overall: int
    relevance: int | None = None
    structure: int | None = None
    examples: int | None = None
    communication: int | None = None
    manner: int | None = None
    feedback: str = ""
    strength: str = ""
    improvement: str = ""

    @field_validator("overall", mode="before")
    @classmethod
    def _overall(cls, value: Any) -> int:
        clamped = _clamp(value)
        if clamped is None:
            raise ValueError("overall is required")
        return clamped

    @field_validator(*CRITERIA, mode="before")
    @classmethod
    def _criterion(cls, value: Any) -> int | None:
        return _clamp(value)

    @field_validator("feedback", "strength", "improvement", mode="before")
    @classmethod
    def _text(cls, value: Any) -> str:
        return " ".join(str(value or "").split())[:600]


class Turn(BaseModel):
    answer_score: AnswerScore | None = None
    next_action: str = "main"
    question: str = ""
    question_kind: str = "main"

    @field_validator("question", mode="before")
    @classmethod
    def _question(cls, value: Any) -> str:
        return " ".join(str(value or "").split())[:400]

    @field_validator("next_action", "question_kind", mode="before")
    @classmethod
    def _word(cls, value: Any) -> str:
        return str(value or "").strip().lower()[:30]


class FocusArea(BaseModel):
    area: str = ""
    next_step: str = ""


class Final(BaseModel):
    overall: int | None = None
    criteria: dict[str, int | None] = Field(default_factory=dict)
    readiness: str | None = None
    summary: str = ""
    strengths: list[str] = Field(default_factory=list)
    focus_areas: list[FocusArea] = Field(default_factory=list)

    @field_validator("overall", mode="before")
    @classmethod
    def _overall(cls, value: Any) -> int | None:
        return _clamp(value)

    @field_validator("criteria", mode="before")
    @classmethod
    def _criteria(cls, value: Any) -> dict[str, int | None]:
        given = value if isinstance(value, dict) else {}
        return {name: _clamp(given.get(name)) for name in CRITERIA}

    @field_validator("readiness", mode="before")
    @classmethod
    def _readiness(cls, value: Any) -> str | None:
        return str(value).strip()[:40] or None if value else None

    @field_validator("strengths", mode="before")
    @classmethod
    def _strengths(cls, value: Any) -> list[str]:
        return [" ".join(str(s).split())[:200] for s in (value or []) if str(s).strip()][:5]


class Profile(BaseModel):
    headline: str = ""
    skills: list[str] = Field(default_factory=list)
    projects: list[str] = Field(default_factory=list)
    education: str = ""
    experience: list[str] = Field(default_factory=list)


def _agent() -> str:
    return get_settings().rhetora_hr_agent


def transcript(questions: list[dict[str, Any]], current_answer: str | None = None) -> list[dict[str, str]]:
    """Interviewer questions and Student answers in order, the latest answer last."""
    items: list[dict[str, str]] = []
    for q in questions:
        items.append({"speaker": "interviewer", "kind": q.get("kind", "main"), "text": q["text"]})
        text = q.get("transcript") if q.get("answered") else current_answer
        if text:
            items.append({"speaker": "student", "kind": "answer", "text": text})
    return items


def _context(doc: dict[str, Any]) -> dict[str, Any]:
    return {
        "role": doc["role"],
        "job_description": doc.get("job_description") or "",
        "resume_profile": doc.get("resume_profile") or None,
        "plan": doc.get("plan") or PLAN,
        "timed": False,
        "time_left_seconds": None,
    }


async def read_resume(resume_text: str) -> Profile | None:
    return await rhetora_agents.run_as(_agent(), {"task": "read_resume", "resume_text": resume_text}, Profile)


async def turn(doc: dict[str, Any], current_answer: str | None) -> Turn | None:
    """The opening question (no answer yet), or the score of the latest answer and what comes next."""
    fields = {
        "task": "turn",
        **_context(doc),
        "main_asked": doc.get("main_asked", 0),
        "cross_asked": doc.get("cross_asked", 0),
        "transcript": transcript(doc.get("questions", []), current_answer),
    }
    return await rhetora_agents.run_as(_agent(), fields, Turn)


def score_entry(question: dict[str, Any]) -> dict[str, Any]:
    entry = {"kind": question.get("kind", "main"), "question_kind": question.get("question_kind", "main"),
             "overall": question.get("score")}
    entry.update({k: v for k, v in (question.get("criteria") or {}).items() if v is not None})
    if question.get("feedback"):
        entry["feedback"] = question["feedback"]
    return entry


async def final(doc: dict[str, Any], answered: list[dict[str, Any]], ending: Ending) -> Final | None:
    fields = {
        "task": "final",
        "role": doc["role"],
        "plan": doc.get("plan") or PLAN,
        "timed": False,
        "ending": ending,
        "main_answered": sum(1 for q in answered if q.get("kind", "main") == "main"),
        "answer_scores": [score_entry(q) for q in answered],
    }
    return await rhetora_agents.run_as(_agent(), fields, Final)
