"""Practice flow: fetch exercise, score a submission, update rolling accuracy."""

from typing import Any

from bson import ObjectId

from app.core.errors import NotFoundError, ValidationAppError
from app.db.utils import serialize, to_object_id
from app.domain.catalog import MODULES, UNLOCK_THRESHOLD, ModuleDef, get_module
from app.modules.practice import repository
from app.modules.practice.exercises import sanitize
from app.modules.practice.schemas import (
    AttemptOut,
    ExerciseOut,
    ModuleOut,
    PracticeResultOut,
    ProgressOut,
    SubmitIn,
)
from app.modules.practice.scoring import (
    ScoreResult,
    score_mcq,
    score_open,
    score_ordering,
    score_speech,
)

MIN_ATTEMPTS_TO_UNLOCK = 3


def list_modules() -> list[ModuleOut]:
    return [
        ModuleOut(
            key=m.key, title=m.title, description=m.description, skill=m.skill, kind=m.kind,
            tags=list(m.tags), dimensions=[d.value for d in m.dimensions],
        )
        for m in MODULES
    ]


def require_module(key: str) -> ModuleDef:
    module = get_module(key)
    if module is None:
        raise NotFoundError("Module not found.")
    return module


def to_progress_out(module: ModuleDef, doc: dict[str, Any] | None) -> ProgressOut:
    doc = doc or {}
    window = doc.get("window", [])
    return ProgressOut(
        module=module.key,
        title=module.title,
        accuracy=round(sum(window) / len(window), 1) if window else 0.0,
        attempts_count=doc.get("attempts_count", 0),
        status=doc.get("status", "learning"),
        best_assessment_score=doc.get("best_assessment_score"),
        completed_at=doc.get("completed_at"),
        unlock_threshold=UNLOCK_THRESHOLD,
    )


def to_attempt_out(doc: dict[str, Any]) -> AttemptOut:
    data = serialize(doc) or {}
    return AttemptOut.model_validate(data)


async def next_exercise(user: dict[str, Any], module_key: str) -> ExerciseOut:
    module = require_module(module_key)
    recent = await repository.recent_exercise_ids(user["_id"], module.key, limit=5)
    picks = await repository.random_exercises(module.key, 1, exclude=recent)
    if not picks:
        picks = await repository.random_exercises(module.key, 1)
    if not picks:
        raise NotFoundError("No exercises available for this module yet.")
    return sanitize(picks[0])


async def load_exercise(exercise_id: str, module_key: str | None = None) -> dict[str, Any]:
    doc = await repository.get_exercise(to_object_id(exercise_id, "Exercise"))
    if doc is None or (module_key and doc["module"] != module_key):
        raise NotFoundError("Exercise not found.")
    return doc


async def score_submission(exercise: dict[str, Any], body: SubmitIn) -> ScoreResult:
    module = require_module(exercise["module"])
    data = exercise["data"]
    if module.kind == "speech_match":
        if body.transcript is None:
            raise ValidationAppError("A transcript of your speech is required.")
        return score_speech(module, data["text"], body.transcript, body.duration_seconds)
    if module.kind == "mcq":
        if body.answers is None:
            raise ValidationAppError("Answers are required.")
        return score_mcq(module, data["questions"], body.answers)
    if module.kind == "ordering":
        if not body.arrangement:
            raise ValidationAppError("An arrangement of the words is required.")
        return score_ordering(module, data["answer"], body.arrangement)
    response = (body.text if module.skill == "writing" else body.transcript) or ""
    if len(response.strip()) < 2:
        raise ValidationAppError("Your response is empty.")
    return await score_open(module, data, response.strip())


async def record_attempt(
    user_id: ObjectId,
    exercise: dict[str, Any],
    body: SubmitIn,
    result: ScoreResult,
    *,
    context: str,
    session_id: ObjectId | None = None,
) -> dict[str, Any]:
    return await repository.insert_attempt(
        {
            "user_id": user_id,
            "module": exercise["module"],
            "exercise_id": exercise["_id"],
            "context": context,
            "session_id": session_id,
            "score": result.score,
            "dimensions": result.dimensions,
            "feedback": result.feedback,
            "response": body.model_dump(exclude={"exercise_id"}, exclude_none=True),
        }
    )


async def submit_practice(user: dict[str, Any], module_key: str, body: SubmitIn) -> PracticeResultOut:
    module = require_module(module_key)
    exercise = await load_exercise(body.exercise_id, module.key)
    result = await score_submission(exercise, body)
    attempt = await record_attempt(user["_id"], exercise, body, result, context="practice")

    progress = await repository.push_practice_score(user["_id"], module.key, result.score)
    progress_out = to_progress_out(module, progress)
    if progress_out.status != "completed":
        unlocked = (
            progress_out.accuracy >= UNLOCK_THRESHOLD
            and progress_out.attempts_count >= MIN_ATTEMPTS_TO_UNLOCK
        )
        new_status = "assessment_unlocked" if unlocked else "learning"
        if new_status != progress_out.status:
            progress = await repository.set_progress(user["_id"], module.key, {"status": new_status})
            progress_out = to_progress_out(module, progress)
    return PracticeResultOut(attempt=to_attempt_out(attempt), progress=progress_out)


async def progress_overview(user_id: ObjectId) -> list[ProgressOut]:
    docs = {doc["module"]: doc for doc in await repository.list_progress(user_id)}
    return [to_progress_out(m, docs.get(m.key)) for m in MODULES]


async def history(user_id: ObjectId, module_key: str | None, limit: int) -> list[AttemptOut]:
    if module_key:
        require_module(module_key)
    docs = await repository.recent_attempts(user_id, module_key, limit)
    return [to_attempt_out(doc) for doc in docs]
