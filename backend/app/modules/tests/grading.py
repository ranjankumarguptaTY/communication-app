"""Grade a whole attempt, and what follows from a result (level, module progress)."""

import asyncio
from typing import Any

from bson import ObjectId

from app.db.utils import utcnow
from app.domain.catalog import PASS_THRESHOLD
from app.domain.questions import AI_TYPES, QuestionType
from app.domain.students import LEVEL_WINDOW, level_for
from app.modules.practice import repository as practice_repo
from app.modules.questions.evaluation import evaluate
from app.modules.questions.schemas import AnswerIn, EvaluationOut
from app.modules.tests import repository
from app.modules.users import repository as users_repo

AI_PARALLEL = 4  # AI calls in flight per submission


async def grade_items(items: list[dict[str, Any]]) -> list[EvaluationOut]:
    """Rule-scored items are instant; AI-scored ones run a few at a time."""
    gate = asyncio.Semaphore(AI_PARALLEL)

    async def one(item: dict[str, Any]) -> EvaluationOut:
        answer = AnswerIn.model_validate(item.get("answer") or {})
        passage = (item.get("passage") or {}).get("text", "")
        if QuestionType(item["snapshot"]["type"]) in AI_TYPES:
            async with gate:
                return await evaluate(item["snapshot"], answer, passage)
        return await evaluate(item["snapshot"], answer, passage)

    return list(await asyncio.gather(*(one(item) for item in items)))


def summarise(results: list[EvaluationOut]) -> dict[str, Any]:
    score = round(sum(r.score for r in results), 2)
    max_score = round(sum(r.max_score for r in results), 2)
    counts: dict[str, int] = {"correct": 0, "partly": 0, "wrong": 0, "unanswered": 0}
    for r in results:
        counts[r.verdict] = counts.get(r.verdict, 0) + 1
    return {
        "score": score,
        "max_score": max_score,
        "percent": round(score / max_score * 100, 1) if max_score else 0.0,
        "counts": counts,
    }


async def refresh_level(user: dict[str, Any]) -> None:
    """Re-group the student (Beginner / Intermediate / Advanced) from their recent tests."""
    if user.get("role") != "learner":
        return
    recent = await repository.recent_percents(user["_id"], LEVEL_WINDOW)
    if not recent:
        return
    level = level_for(sum(recent) / len(recent))
    if level != user.get("level"):
        await users_repo.set_level(user["_id"], level, source="auto")


async def apply_module_result(user_id: ObjectId, module: str, percent: float) -> bool:
    """Module test (the tenses.ai gate): pass completes the module; a fail resets accuracy."""
    passed = percent >= PASS_THRESHOLD
    progress = await practice_repo.get_progress(user_id, module) or {}
    best = max(progress.get("best_assessment_score") or 0, round(percent))
    if passed:
        await practice_repo.set_progress(
            user_id, module, {"status": "completed", "completed_at": utcnow(), "best_assessment_score": best}
        )
    elif progress.get("status") != "completed":
        await practice_repo.set_progress(user_id, module, {"status": "learning", "window": [], "best_assessment_score": best})
    return passed
