"""Communication practice on the question bank (LSRW + grammar).

Follows tenses.ai: one question at a time, scored the moment it is answered
with the reason behind the mark, feeding a rolling accuracy per module; at 80%
the module test unlocks. Questions follow the student's level group
(Beginner -> easy, Intermediate -> medium, Advanced -> hard), falling back to any
difficulty when the bank runs short.
"""

from typing import Any

from bson import ObjectId

from pydantic import BaseModel

from app.core.errors import NotFoundError
from app.db.utils import to_object_id, utcnow
from app.domain.catalog import UNLOCK_THRESHOLD
from app.domain.students import DEFAULT_LEVEL, DIFFICULTY_FOR_LEVEL
from app.modules.analytics import pillars
from app.modules.catalog import registry
from app.modules.passages import repository as passages_repo
from app.modules.practice import repository as practice_repo
from app.modules.practice import rounds
from app.modules.questions import repository as questions_repo
from app.modules.questions.evaluation import correct_answer, evaluate
from app.modules.questions.schemas import AnswerIn, EvaluationOut, QuestionView
from app.modules.questions.view import to_view
from app.modules.tests.builder import approved

MIN_ATTEMPTS_TO_UNLOCK = 3  # practice answers before a module test can unlock

RECENT = 3  # last answers kept away from the start of a new round


class ModuleProgressOut(BaseModel):
    key: str
    title: str
    description: str
    question_count: int
    questions_answered: int  # different questions answered in the current round
    round_complete: bool = False  # every question answered: the next one starts a new round
    accuracy: float
    attempts_count: int
    status: str  # learning | assessment_unlocked | completed
    best_test_score: int | None = None


class ComponentOut(BaseModel):
    key: str
    title: str
    description: str
    modules: list[ModuleProgressOut]


class OverviewOut(BaseModel):
    course: str
    level: str
    unlock_threshold: float
    components: list[ComponentOut]


class PracticeAnswerIn(BaseModel):
    question_id: str
    answer: AnswerIn


class PracticeAnswerOut(BaseModel):
    result: EvaluationOut
    correct_answer: dict[str, object]
    progress: ModuleProgressOut


def _dims(result: EvaluationOut) -> dict[str, int]:
    """AI per-dimension marks of an answer (empty for rule-scored ones), kept for the RCI."""
    dims = (result.details or {}).get("dimensions")
    if not isinstance(dims, dict):
        return {}
    return {str(k): int(v) for k, v in dims.items() if isinstance(v, int | float)}


def _progress(module: Any, doc: dict[str, Any] | None, count: int, answered: int) -> ModuleProgressOut:
    doc = doc or {}
    window = doc.get("window", [])
    return ModuleProgressOut(
        key=module.key, title=module.title, description=module.description, question_count=count,
        questions_answered=min(answered, count) if count else answered,
        accuracy=round(sum(window) / len(window), 1) if window else 0.0,
        attempts_count=doc.get("attempts_count", 0), status=doc.get("status", "learning"),
        best_test_score=doc.get("best_assessment_score"),
    )


async def overview(user: dict[str, Any], pools: tuple[str, ...], course: str) -> OverviewOut:
    snap = await registry.snapshot()
    counts = await questions_repo.counts_by("module", approved(list(pools)))
    progress = {doc["module"]: doc for doc in await practice_repo.list_progress(user["_id"])}
    answered = rounds.count_in_rounds(
        await practice_repo.last_answered(user["_id"]), await practice_repo.round_starts(user["_id"], "practice")
    )
    published = snap.published
    components = [
        ComponentOut(
            key=skill.key, title=skill.title, description=skill.description,
            modules=[_progress(m, progress.get(m.key), counts.get(m.key, 0), answered.get(m.key, 0)) for m in published if m.skill == skill.key],
        )
        for skill in snap.skills
        if skill.active
    ]
    return OverviewOut(
        course=course, level=user.get("level") or DEFAULT_LEVEL,
        unlock_threshold=UNLOCK_THRESHOLD, components=[c for c in components if c.modules],
    )


async def next_question(
    user: dict[str, Any], module_key: str, pools: tuple[str, ...], skipped: list[ObjectId]
) -> QuestionView:
    """A question not yet answered in this round, at the student's level first (see `rounds`)."""
    module = await registry.require_published(module_key)
    base = {**approved(list(pools)), "module": module.key}
    level_difficulty = DIFFICULTY_FOR_LEVEL.get(user.get("level") or DEFAULT_LEVEL, "easy")
    recent = await practice_repo.recent_question_ids(user["_id"], module.key, RECENT)
    q = await rounds.pick(
        user["_id"], "practice", module.key, [{**base, "difficulty_level": level_difficulty}, base],
        practice_repo.answered_ids_since, recent, skipped,
    )
    if q is None:
        raise NotFoundError("No questions are ready in this module yet.")
    passage = await passages_repo.get(q["paragraph_id"]) if q.get("paragraph_id") else None
    return to_view(q, passage, seed=f"{q['_id']}{utcnow():%Y%m%d%H%M}")


async def answer(
    user: dict[str, Any], module_key: str, body: PracticeAnswerIn, pools: tuple[str, ...], course: str | None = None
) -> PracticeAnswerOut:
    module = await registry.require_published(module_key)
    q = await questions_repo.get(to_object_id(body.question_id, "Question"))
    if q is None or q["module"] != module.key or q["status"] != "approved" or not set(q.get("applications", [])) & set(pools):
        raise NotFoundError("Question not found.")
    passage = await passages_repo.get(q["paragraph_id"]) if q.get("paragraph_id") else None
    result = await evaluate(q, body.answer, (passage or {}).get("text", ""))
    percent = round(result.score / result.max_score * 100) if result.max_score else 0

    now = utcnow()
    answer_id = await practice_repo.insert_practice_answer(
        {
            "user_id": user["_id"], "question_id": q["_id"], "type": q["type"], "difficulty_level": q["difficulty_level"],
            "component": q["component"], "module": q["module"], "area": q.get("area"), "topic": q.get("topic"),
            "percent": percent, "verdict": result.verdict, "dims": _dims(result), "created_at": now,
        }
    )
    await pillars.record_rows([pillars.bank_answer_row("practice", answer_id, user, q, result.model_dump(), now, course=course)])
    progress = await practice_repo.push_practice_score(user["_id"], module.key, percent)
    window = progress.get("window", [])
    accuracy = sum(window) / len(window) if window else 0
    if progress.get("status") == "learning" and accuracy >= UNLOCK_THRESHOLD and progress.get("attempts_count", 0) >= MIN_ATTEMPTS_TO_UNLOCK:
        progress = await practice_repo.set_progress(user["_id"], module.key, {"status": "assessment_unlocked"})
    count = await questions_repo.count({**approved(list(pools)), "module": module.key})
    answered = await rounds.answered_in_round(user["_id"], "practice", module.key, practice_repo.answered_ids_since)
    out = _progress(module, progress, count, answered)
    out.round_complete = bool(count) and answered >= count
    return PracticeAnswerOut(result=result, correct_answer=correct_answer(q), progress=out)
