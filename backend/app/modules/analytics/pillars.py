"""Analytics rows for every pillar besides tests: practice, IELTS prep and interview prep.

Each graded answer becomes one `item_results` row like a test question, tagged
with its `pillar`, so both trees read one collection. Recording never fails the
student's action.
"""

import logging
from typing import Any

from bson import ObjectId

from app.modules.analytics import repository

logger = logging.getLogger("rhetora.analytics")

Pillar = str  # tests | practice | ielts | interview
PILLARS: tuple[str, ...] = ("tests", "practice", "ielts", "interview")
PILLAR_TITLES: dict[str, str] = {"practice": "Practice", "ielts": "IELTS prep", "interview": "Interview prep"}


def verdict_for(percent: float) -> str:
    """Open-ended scores (interviews, discussions) as right / partly / wrong."""
    if percent >= 70:
        return "correct"
    return "partly" if percent >= 40 else "wrong"


def bank_answer_row(
    pillar: Pillar, answer_id: ObjectId, user: dict[str, Any], q: dict[str, Any],
    result: dict[str, Any], at: Any, band: float | None = None, course: str | None = None,
) -> dict[str, Any]:
    """A practice or IELTS answer on a bank question, under the course the student was in."""
    row: dict[str, Any] = {
        "pillar": pillar, "course": course, "org_id": user.get("institution_id"), "user_id": user["_id"],
        "attempt_id": answer_id, "index": 0, "test_id": None, "test_title": PILLAR_TITLES[pillar],
        "kind": pillar, "question_id": q["_id"], "question_title": q.get("question_title", ""),
        "type": q.get("type"), "component": q.get("component"), "module": q.get("module"),
        "area": q.get("area"), "topic": q.get("topic"),
        "score": float(result.get("score", 0)), "max_score": float(result.get("max_score", 0)),
        "verdict": result.get("verdict", "unanswered"), "reason": (result.get("reason") or "")[:2000],
        "submitted_at": at,
    }
    if band is not None:
        row["band"] = band
    return row


def interview_rows(doc: dict[str, Any], user: dict[str, Any], title: str, at: Any) -> list[dict[str, Any]]:
    """An HR interview: one row per answered question, each scored 0-100."""
    return [
        {
            "pillar": "interview", "course": doc.get("course"), "org_id": user.get("institution_id"),
            "user_id": user["_id"], "attempt_id": doc["_id"], "index": index, "test_id": doc["_id"], "test_title": title,
            "kind": "interview", "question_id": None, "question_title": (q.get("text") or "")[:300],
            "type": "hr_interview", "component": None, "module": None, "area": None, "topic": None,
            "score": float(q.get("score") or 0), "max_score": 100.0,
            "verdict": verdict_for(float(q.get("score") or 0)), "reason": (q.get("feedback") or "")[:2000],
            "submitted_at": at,
        }
        for index, q in enumerate(doc.get("questions", []))
        if q.get("answered")
    ]


def discussion_row(doc: dict[str, Any], user: dict[str, Any], score: float, summary: str, at: Any) -> dict[str, Any]:
    """A group discussion: one row for the student's whole contribution."""
    return {
        "pillar": "interview", "course": doc.get("course"), "org_id": user.get("institution_id"),
        "user_id": user["_id"], "attempt_id": doc["_id"], "index": 0, "test_id": doc["_id"],
        "test_title": f"Group discussion: {doc.get('topic', '')}"[:200], "kind": "discussion",
        "question_id": None, "question_title": "Your contribution to the discussion", "type": "group_discussion",
        "component": None, "module": None, "area": None, "topic": None,
        "score": float(score), "max_score": 100.0, "verdict": verdict_for(score), "reason": summary[:2000],
        "submitted_at": at,
    }


async def record_rows(rows: list[dict[str, Any]]) -> None:
    try:
        await repository.insert_results(rows)
    except Exception:  # noqa: BLE001 - analytics must not break the student's action
        logger.exception("Could not record analytics rows")
