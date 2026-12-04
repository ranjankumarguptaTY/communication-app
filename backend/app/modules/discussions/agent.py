"""The group discussion agent (`rhetora-gd`): speak and final.

Rhetora decides who speaks (`speak_as`) and keeps the transcript; the agent writes
one line per requested speaker and never a line for the student. On `final` it
scores only the student's lines.
"""

from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator

from app.ai import rhetora_agents
from app.core.config import get_settings
from app.modules.discussions.topics import MAX_STUDENT_TURNS, MODERATOR, PARTICIPANTS, STUDENT

Ending = Literal["ongoing", "completed", "submitted", "time_over"]
MODERATOR_NAME = "Moderator"

# The agent's criterion names -> the names this app shows (evaluation.CRITERIA).
CRITERION_NAMES = {
    "content_and_relevance": "Content and relevance",
    "communication_and_clarity": "Communication and clarity",
    "initiative_and_leadership": "Initiative and leadership",
    "listening_and_building": "Listening and building on others",
    "teamwork_and_politeness": "Teamwork and politeness",
    "conclusion": "Conclusion",
}


def _clamp(value: Any) -> int | None:
    if value is None or isinstance(value, bool):
        return None
    try:
        return max(0, min(100, round(float(value))))
    except (TypeError, ValueError):
        return None


def _texts(value: Any, limit: int) -> list[str]:
    return [" ".join(str(v).split())[:200] for v in (value or []) if str(v).strip()][:limit]


class Line(BaseModel):
    role: str = ""
    name: str = ""
    text: str = ""


class Spoken(BaseModel):
    lines: list[Line] = Field(default_factory=list)


class Criterion(BaseModel):
    name: str = ""
    score: int | None = None
    reason: str = ""

    @field_validator("score", mode="before")
    @classmethod
    def _score(cls, value: Any) -> int | None:
        return _clamp(value)


class Final(BaseModel):
    overall: int | None = None
    criteria: list[Criterion] = Field(default_factory=list)
    summary: str = ""
    strengths: list[str] = Field(default_factory=list)
    improvements: list[str] = Field(default_factory=list)

    @field_validator("overall", mode="before")
    @classmethod
    def _overall(cls, value: Any) -> int | None:
        return _clamp(value)

    @field_validator("strengths", "improvements", mode="before")
    @classmethod
    def _lists(cls, value: Any) -> list[str]:
        return _texts(value, 3)


def role_of(key: str) -> str:
    """Our speaker key -> the agent's role."""
    if key == MODERATOR:
        return "moderator"
    if key == STUDENT:
        return "student"
    return PARTICIPANTS[key][2]


def name_of(key: str) -> str:
    if key == MODERATOR:
        return MODERATOR_NAME
    if key == STUDENT:
        return "Student"  # never the student's real name
    return PARTICIPANTS[key][0]


def transcript(lines: list[dict[str, Any]]) -> list[dict[str, str]]:
    return [{"speaker": name_of(l["speaker"]), "role": role_of(l["speaker"]), "text": l["text"]} for l in lines]


def _agent() -> str:
    return get_settings().rhetora_gd_agent


async def speak(topic: str, lines: list[dict[str, Any]], speakers: list[str], ending: Ending = "ongoing") -> list[dict[str, str]]:
    """Lines for `speakers` (our keys), in that order; only the ones the agent wrote properly."""
    fields = {
        "task": "speak", "topic": topic, "timed": False, "time_left_seconds": None, "ending": ending,
        "speak_as": [{"role": role_of(k), "name": name_of(k)} for k in speakers],
        "transcript": transcript(lines),
    }
    result = await rhetora_agents.run_as(_agent(), fields, Spoken)
    if result is None:
        return []
    by_name = {name_of(k).lower(): k for k in speakers}
    out: list[dict[str, str]] = []
    for line in result.lines:
        key = by_name.get(line.name.strip().lower())
        text = " ".join(line.text.split())
        # Only a requested speaker, in its own role, once - never a line for the student.
        if key and role_of(key) == line.role.strip().lower() and text and all(o["speaker"] != key for o in out):
            out.append({"speaker": key, "text": text})
    return out


async def final(topic: str, lines: list[dict[str, Any]], ending: Ending) -> Final | None:
    turns = sum(1 for l in lines if l["speaker"] == STUDENT)
    fields = {
        "task": "final", "topic": topic, "timed": False, "ending": ending,
        "student_turns": turns, "turn_limit": MAX_STUDENT_TURNS, "transcript": transcript(lines),
    }
    return await rhetora_agents.run_as(_agent(), fields, Final)
