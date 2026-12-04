"""Recording results for analytics, and the one-off backfill.

Called when a test is submitted: each graded question becomes one
`item_results` row carrying where it sits in the catalogue, so the trees
never need to unwind attempts.
"""

import logging
from typing import Any

from bson import ObjectId

from app.modules.analytics import repository

logger = logging.getLogger("rhetora.analytics")


def _reason(result: dict[str, Any], q: dict[str, Any]) -> str:
    """The marker's reason; for a rule-scored miss, followed by why the right answer is right."""
    reason = result.get("reason", "")
    why = ((q.get("solution") or {}).get("answer_explanation") or "").strip()
    if why and result.get("scored_by") == "rules" and result.get("verdict") != "correct":
        return f"{reason} {why}".strip()[:2000]
    return reason


def rows_for(attempt: dict[str, Any], org_id: ObjectId | None) -> list[dict[str, Any]]:
    rows = []
    for index, item in enumerate(attempt.get("items", [])):
        q, result = item.get("snapshot") or {}, item.get("result")
        if not result:
            continue
        rows.append(
            {
                "pillar": "tests",
                "course": attempt.get("course"),
                "org_id": org_id,
                "user_id": attempt["user_id"],
                "attempt_id": attempt["_id"],
                "index": index,
                "test_id": attempt["test_id"],
                "test_title": attempt.get("title", ""),
                "kind": attempt.get("kind", "assigned"),
                "question_id": item.get("question_id"),
                "question_title": q.get("question_title", ""),
                "type": q.get("type"),
                "component": q.get("component"),
                "module": q.get("module"),
                "area": q.get("area"),
                "topic": q.get("topic"),
                "score": float(result.get("score", 0)),
                "max_score": float(result.get("max_score", 0)),
                "verdict": result.get("verdict", "unanswered"),
                "reason": _reason(result, q),
                "submitted_at": attempt.get("submitted_at"),
            }
        )
    return rows


async def record(attempt: dict[str, Any], user: dict[str, Any]) -> None:
    """Store a submitted attempt's graded questions. Never fails the submission."""
    try:
        await repository.insert_results(rows_for(attempt, user.get("institution_id")))
    except Exception:  # noqa: BLE001 - analytics must not break submitting a test
        logger.exception("Could not record analytics for attempt %s", attempt.get("_id"))


async def backfill() -> int:
    """Fill `item_results` from attempts submitted before it existed (runs once, at startup)."""
    if await repository.has_results():
        await repository.tag_untagged_as_tests()  # rows from before pillars existed
        return 0
    batch: list[dict[str, Any]] = []
    written = 0

    async def flush() -> int:
        orgs = await repository.orgs_of(list({a["user_id"] for a in batch}))
        rows = [row for a in batch for row in rows_for(a, orgs.get(a["user_id"]))]
        await repository.insert_results(rows)
        batch.clear()
        return len(rows)

    async for attempt in repository.submitted_attempts():
        batch.append(attempt)
        if len(batch) >= 200:
            written += await flush()
    if batch:
        written += await flush()
    if written:
        logger.info("Analytics backfilled with %d answers", written)
    return written
