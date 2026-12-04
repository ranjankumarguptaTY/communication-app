"""Resumes: keep the extracted text and a short profile the HR interviewer uses."""

import re
from typing import Any

from bson import ObjectId

from app.ai import client as ai
from app.ai.prompts import RESUME_READER_SYSTEM, resume_profile_prompt
from app.ai.schemas import ResumeProfile
from app.core.errors import NotFoundError
from app.modules.interview import agent as hr_agent
from app.modules.resumes import extract, repository
from app.modules.resumes.schemas import ResumeOut, ResumeProfileOut

_SKILL_LINE = re.compile(r"^(technical\s+)?skills?\s*[:\-]\s*(.+)$", re.IGNORECASE)


def safe_file_name(name: str | None) -> str | None:
    """Keep a display name only: no path, no control or markup characters, short."""
    if not name:
        return None
    base = re.split(r"[\\/]", name)[-1]
    base = re.sub(r"[^\w .()-]", "", base).strip()[:80]
    return base or None


def _short(items: list[str], limit: int, length: int = 120) -> list[str]:
    return [i.strip()[:length] for i in items if i.strip()][:limit]


def fallback_profile(text: str) -> ResumeProfileOut:
    """Without AI: first line as headline, a 'Skills:' line split on commas."""
    lines = text.splitlines()
    skills: list[str] = []
    for line in lines:
        match = _SKILL_LINE.match(line.strip())
        if match:
            skills = re.split(r"[,;|•]", match.group(2))
            break
    return ResumeProfileOut(headline=(lines[0] if lines else "")[:120], skills=_short(skills, 12, 40))


async def _profile(text: str) -> ResumeProfileOut:
    """The HR interview agent reads it first (task read_resume), then Claude, then the fallback."""
    read = await hr_agent.read_resume(text)
    if read is not None and (read.headline or read.skills or read.education):
        return ResumeProfileOut(
            headline=read.headline.strip()[:120],
            skills=_short(read.skills, 12, 40),
            projects=_short(read.projects, 5),
            education=read.education.strip()[:160],
            experience=_short(read.experience, 5),
        )
    result = await ai.structured(RESUME_READER_SYSTEM, resume_profile_prompt(text), ResumeProfile, max_tokens=1500)
    if result is None:
        return fallback_profile(text)
    return ResumeProfileOut(
        headline=result.headline.strip()[:120],
        skills=_short(result.skills, 12, 40),
        projects=_short(result.projects, 5),
        education=result.education.strip()[:160],
        experience=_short(result.experience, 5),
    )


def to_out(doc: dict[str, Any]) -> ResumeOut:
    return ResumeOut(
        file_name=doc.get("file_name"),
        source=doc["source"],
        chars=len(doc["text"]),
        text=doc["text"],
        profile=ResumeProfileOut.model_validate(doc.get("profile") or {}),
        uploaded_at=doc["uploaded_at"],
    )


async def _save(user_id: ObjectId, text: str, source: str, file_name: str | None) -> ResumeOut:
    profile = await _profile(text)
    doc = await repository.save(
        user_id, {"text": text, "source": source, "file_name": file_name, "profile": profile.model_dump()}
    )
    return to_out(doc)


async def upload(user: dict[str, Any], data: bytes, file_name: str | None) -> ResumeOut:
    text, source = extract.extract(data)
    return await _save(user["_id"], text, source, safe_file_name(file_name))


async def paste(user: dict[str, Any], raw: str) -> ResumeOut:
    return await _save(user["_id"], extract.checked(raw), "pasted", None)


async def mine(user: dict[str, Any]) -> ResumeOut | None:
    doc = await repository.get(user["_id"])
    return to_out(doc) if doc else None


async def for_interview(user_id: ObjectId) -> dict[str, Any] | None:
    """The saved resume's text and profile (the profile goes to the HR agent), or None."""
    doc = await repository.get(user_id)
    if doc is None:
        return None
    profile = ResumeProfileOut.model_validate(doc.get("profile") or {}).model_dump()
    return {"text": doc["text"], "profile": profile}


async def remove(user: dict[str, Any]) -> None:
    if not await repository.delete(user["_id"]):
        raise NotFoundError("You have no resume on file.")
