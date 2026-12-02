"""Generic timed assessment sessions used by module, APS and mock assessments."""

from datetime import timedelta
from typing import Any

from bson import ObjectId

from app.core.errors import ForbiddenError, NotFoundError, ValidationAppError
from app.db.utils import to_object_id, utcnow
from app.domain.catalog import ASSESSMENT_ITEMS, MODULES, PASS_THRESHOLD
from app.modules.aps import service as aps_service
from app.modules.aps.calculator import compute_aps
from app.modules.assessments import repository
from app.modules.assessments.schemas import (
    AnswerAckOut,
    ItemResultOut,
    SessionItemOut,
    SessionOut,
    SessionResultOut,
    SessionSummaryOut,
)
from app.modules.practice import repository as practice_repo
from app.modules.practice import service as practice
from app.modules.practice.exercises import sanitize
from app.modules.practice.schemas import SubmitIn

MODULE_MINUTES = 30
APS_MINUTES = 120


async def _build_items(plan: list[tuple[str, int]]) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    for module_key, count in plan:
        picks = await practice_repo.random_exercises(module_key, count)
        if len(picks) < count:
            raise ValidationAppError(f"Not enough exercises available for {module_key}.")
        items.extend({"exercise_id": p["_id"], "module": module_key, "attempt_id": None, "score": None} for p in picks)
    return items


async def _to_session_out(doc: dict[str, Any]) -> SessionOut:
    exercises = await practice_repo.get_exercises([item["exercise_id"] for item in doc["items"]])
    by_id = {ex["_id"]: ex for ex in exercises}
    return SessionOut(
        id=str(doc["_id"]),
        kind=doc["kind"],
        title=doc["title"],
        module=doc.get("module"),
        mock_id=str(doc["mock_id"]) if doc.get("mock_id") else None,
        status=doc["status"],
        started_at=doc["started_at"],
        expires_at=doc["expires_at"],
        items=[
            SessionItemOut(exercise=sanitize(by_id[item["exercise_id"]]), answered=item["attempt_id"] is not None)
            for item in doc["items"]
            if item["exercise_id"] in by_id
        ],
    )


async def start_session(
    user: dict[str, Any], *, kind: str, title: str, plan: list[tuple[str, int]], minutes: int,
    ref: dict[str, Any],
) -> SessionOut:
    existing = await repository.find_open(user["_id"], kind, ref)
    if existing is not None:
        return await _to_session_out(existing)
    now = utcnow()
    doc = await repository.insert(
        {
            "user_id": user["_id"], "kind": kind, "title": title, **ref,
            "items": await _build_items(plan), "status": "in_progress",
            "started_at": now, "expires_at": now + timedelta(minutes=minutes),
        }
    )
    return await _to_session_out(doc)


async def start_module_assessment(user: dict[str, Any], module_key: str) -> SessionOut:
    module = practice.require_module(module_key)
    progress = await practice_repo.get_progress(user["_id"], module.key)
    if not progress or progress.get("status") != "assessment_unlocked":
        raise ForbiddenError("Reach 80% practice accuracy to unlock this assessment.")
    return await start_session(
        user, kind="module", title=f"{module.title} assessment",
        plan=[(module.key, ASSESSMENT_ITEMS)], minutes=MODULE_MINUTES, ref={"module": module.key},
    )


async def start_aps(user: dict[str, Any]) -> SessionOut:
    remaining = await aps_service.remaining_modules(user["_id"])
    if remaining:
        raise ForbiddenError("Complete every module before taking the APS Grand Assessment.")
    return await start_session(
        user, kind="aps", title="APS Grand Assessment",
        plan=[(m.key, 1) for m in MODULES], minutes=APS_MINUTES, ref={},
    )


async def get_session(user: dict[str, Any], session_id: str) -> SessionOut:
    return await _to_session_out(await _load(user, session_id))


async def _load(user: dict[str, Any], session_id: str) -> dict[str, Any]:
    doc = await repository.get_for_user(to_object_id(session_id, "Assessment"), user["_id"])
    if doc is None:
        raise NotFoundError("Assessment not found.")
    return doc


async def answer(user: dict[str, Any], session_id: str, body: SubmitIn) -> AnswerAckOut:
    doc = await _load(user, session_id)
    if doc["status"] != "in_progress":
        raise ValidationAppError("This assessment is already finished.")
    if doc["expires_at"] <= utcnow():
        raise ValidationAppError("Time is up. Please finish the assessment.")
    exercise_oid = to_object_id(body.exercise_id, "Exercise")
    index = next((i for i, item in enumerate(doc["items"]) if item["exercise_id"] == exercise_oid), None)
    if index is None:
        raise NotFoundError("Exercise is not part of this assessment.")
    if doc["items"][index]["attempt_id"] is not None:
        raise ValidationAppError("You have already answered this item.")

    exercise = await practice.load_exercise(body.exercise_id)
    result = await practice.score_submission(exercise, body)
    attempt = await practice.record_attempt(
        user["_id"], exercise, body, result, context=doc["kind"], session_id=doc["_id"]
    )
    updated = await repository.set_item_answer(doc["_id"], index, attempt["_id"], result.score)
    items = (updated or doc)["items"]
    return AnswerAckOut(answered=sum(1 for i in items if i["attempt_id"] is not None), total=len(items))


async def complete(user: dict[str, Any], session_id: str) -> SessionResultOut:
    doc = await _load(user, session_id)
    if doc["status"] != "in_progress":
        return await _result_out(doc)

    attempt_ids = [item["attempt_id"] for item in doc["items"] if item["attempt_id"] is not None]
    attempts = {a["_id"]: a for a in await practice_repo.attempts_by_ids(attempt_ids)}
    scored = [
        (item["module"], attempts[item["attempt_id"]]["score"], attempts[item["attempt_id"]]["dimensions"])
        if item["attempt_id"] in attempts else (item["module"], 0, {})
        for item in doc["items"]
    ]
    score = round(sum(s for _, s, _ in scored) / len(scored)) if scored else 0
    fields: dict[str, Any] = {"status": "completed", "score": score}

    if doc["kind"] == "module":
        fields["passed"] = score >= PASS_THRESHOLD
    elif doc["kind"] == "aps":
        result = compute_aps(scored)
        fields.update(aps_score=result.total, aps_dimensions=result.dimensions, passed=True)

    finished = await repository.complete(doc["_id"], fields)
    if finished is None:  # a concurrent request completed it first
        return await _result_out(await _load(user, session_id))

    if doc["kind"] == "module":
        await _apply_module_outcome(user["_id"], doc["module"], score, bool(fields["passed"]))
    elif doc["kind"] == "aps":
        certificate = await aps_service.issue_certificate(user, compute_aps(scored), doc["_id"])
        finished = await repository.complete_meta(doc["_id"], certificate["verify_code"])
    return await _result_out(finished)


async def _apply_module_outcome(user_id: ObjectId, module_key: str, score: int, passed: bool) -> None:
    progress = await practice_repo.get_progress(user_id, module_key) or {}
    best = max(score, progress.get("best_assessment_score") or 0)
    if passed:
        await practice_repo.set_progress(
            user_id, module_key, {"status": "completed", "best_assessment_score": best, "completed_at": utcnow()}
        )
    else:
        # Falling short resets accuracy: the learner must genuinely re-master the module.
        await practice_repo.set_progress(
            user_id, module_key, {"status": "learning", "window": [], "best_assessment_score": best or None}
        )


async def _result_out(doc: dict[str, Any]) -> SessionResultOut:
    attempt_ids = [item["attempt_id"] for item in doc["items"] if item.get("attempt_id")]
    attempts = {a["_id"]: a for a in await practice_repo.attempts_by_ids(attempt_ids)}
    items = []
    for item in doc["items"]:
        attempt = attempts.get(item.get("attempt_id"))
        items.append(
            ItemResultOut(
                module=item["module"], exercise_id=str(item["exercise_id"]),
                score=attempt["score"] if attempt else 0,
                feedback=attempt["feedback"] if attempt and doc["status"] == "completed" else {},
            )
        )
    return SessionResultOut(
        id=str(doc["_id"]), kind=doc["kind"], title=doc["title"], status=doc["status"],
        score=doc.get("score", 0), passed=doc.get("passed"), items=items,
        certificate_code=doc.get("certificate_code"), aps_score=doc.get("aps_score"),
        completed_at=doc.get("completed_at"),
    )


async def result(user: dict[str, Any], session_id: str) -> SessionResultOut:
    return await _result_out(await _load(user, session_id))


async def history(user: dict[str, Any], kind: str | None, limit: int) -> list[SessionSummaryOut]:
    docs = await repository.list_for_user(user["_id"], kind, limit)
    return [
        SessionSummaryOut(
            id=str(d["_id"]), kind=d["kind"], title=d["title"], status=d["status"],
            score=d.get("score"), passed=d.get("passed"), started_at=d["started_at"],
        )
        for d in docs
    ]
