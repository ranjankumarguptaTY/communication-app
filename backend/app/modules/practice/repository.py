"""MongoDB access for module progress and bank practice answers."""

from datetime import datetime
from typing import Any

from bson import ObjectId
from pymongo import ReturnDocument

from app.db.mongo import get_db
from app.db.utils import utcnow
from app.domain.catalog import ACCURACY_WINDOW

async def modules_with_history() -> set[str]:
    """Module keys that any student has practised or progressed in."""
    answered = await get_db().practice_answers.distinct("module")
    progressed = await get_db().module_progress.distinct("module")
    return set(answered) | set(progressed)


async def module_has_history(module: str) -> bool:
    if await get_db().practice_answers.find_one({"module": module}, {"_id": 1}) is not None:
        return True
    return await get_db().module_progress.find_one({"module": module}, {"_id": 1}) is not None


# ---------- progress ----------


async def get_progress(user_id: ObjectId, module: str) -> dict[str, Any] | None:
    return await get_db().module_progress.find_one({"user_id": user_id, "module": module})


async def list_progress(user_id: ObjectId) -> list[dict[str, Any]]:
    return await get_db().module_progress.find({"user_id": user_id}).to_list(length=None)


async def list_progress_for_users(user_ids: list[ObjectId]) -> list[dict[str, Any]]:
    return await get_db().module_progress.find({"user_id": {"$in": user_ids}}).to_list(length=None)


# Accuracy of one progress document: the mean of its rolling window (0 when empty).
_ACCURACY = {
    "$cond": [
        {"$gt": [{"$size": {"$ifNull": ["$window", []]}}, 0]},
        {"$avg": "$window"},
        0,
    ]
}
_DONE = {"$cond": [{"$eq": ["$status", "completed"]}, 1, 0]}


async def cohort_progress(user_ids: list[ObjectId]) -> dict[str, Any]:
    """Per-module accuracy and completions, active learners and overall accuracy for a
    cohort - computed by MongoDB in one round trip rather than in Python."""
    empty: dict[str, Any] = {"by_module": {}, "active": 0, "average": 0.0, "completed": 0}
    if not user_ids:
        return empty
    pipeline = [
        {"$match": {"user_id": {"$in": user_ids}}},
        {"$project": {"module": 1, "user_id": 1, "accuracy": _ACCURACY, "done": _DONE}},
        {
            "$facet": {
                "by_module": [
                    {"$group": {"_id": "$module", "average": {"$avg": "$accuracy"}, "completed": {"$sum": "$done"}}}
                ],
                "totals": [
                    {
                        "$group": {
                            "_id": None,
                            "average": {"$avg": "$accuracy"},
                            "completed": {"$sum": "$done"},
                            "users": {"$addToSet": "$user_id"},
                        }
                    },
                    {"$project": {"average": 1, "completed": 1, "active": {"$size": "$users"}}},
                ],
            }
        },
    ]
    cursor = await get_db().module_progress.aggregate(pipeline)
    rows = await cursor.to_list(length=1)
    if not rows or not rows[0]["totals"]:
        return empty
    totals = rows[0]["totals"][0]
    return {
        "by_module": {row["_id"]: row for row in rows[0]["by_module"]},
        "active": totals["active"],
        "average": totals["average"] or 0.0,
        "completed": totals["completed"],
    }


async def progress_by_user(user_ids: list[ObjectId]) -> dict[ObjectId, tuple[int, float]]:
    """user id -> (modules completed, average accuracy), for one page of learners."""
    if not user_ids:
        return {}
    pipeline = [
        {"$match": {"user_id": {"$in": user_ids}}},
        {"$group": {"_id": "$user_id", "completed": {"$sum": _DONE}, "average": {"$avg": _ACCURACY}}},
    ]
    cursor = await get_db().module_progress.aggregate(pipeline)
    return {
        row["_id"]: (row["completed"], row["average"] or 0.0)
        for row in await cursor.to_list(length=len(user_ids))
    }


async def push_practice_score(user_id: ObjectId, module: str, score: int) -> dict[str, Any]:
    return await get_db().module_progress.find_one_and_update(
        {"user_id": user_id, "module": module},
        {
            "$push": {"window": {"$each": [score], "$slice": -ACCURACY_WINDOW}},
            "$inc": {"attempts_count": 1},
            "$set": {"updated_at": utcnow()},
            "$setOnInsert": {"status": "learning", "best_assessment_score": None, "completed_at": None},
        },
        upsert=True,
        return_document=ReturnDocument.AFTER,
    )


async def set_progress(user_id: ObjectId, module: str, fields: dict[str, Any]) -> dict[str, Any]:
    return await get_db().module_progress.find_one_and_update(
        {"user_id": user_id, "module": module},
        {"$set": {**fields, "updated_at": utcnow()}},
        upsert=True,
        return_document=ReturnDocument.AFTER,
    )


# ---------- question-bank practice ----------


async def insert_practice_answer(doc: dict[str, Any]) -> ObjectId:
    return (await get_db().practice_answers.insert_one(doc)).inserted_id


async def answered_ids_since(user_id: ObjectId, module: str, since: datetime | None) -> list[ObjectId]:
    """Different questions of a module the student answered since `since` (all time when None)."""
    match: dict[str, Any] = {"user_id": user_id, "module": module, **({"created_at": {"$gte": since}} if since else {})}
    return list(await get_db().practice_answers.distinct("question_id", match))


async def last_answered(user_id: ObjectId) -> list[tuple[str, datetime]]:
    """(module, when it was last answered) for every different question the student answered."""
    pipeline = [
        {"$match": {"user_id": user_id}},
        {"$group": {"_id": {"m": "$module", "q": "$question_id"}, "last": {"$max": "$created_at"}}},
        {"$project": {"_id": 0, "m": "$_id.m", "last": 1}},
    ]
    cursor = await get_db().practice_answers.aggregate(pipeline)
    return [(row["m"], row["last"]) for row in await cursor.to_list(length=None)]


# ---------- rounds: every question once before any repeats (practice modules, IELTS sections) ----------


async def round_starts(user_id: ObjectId, scope: str) -> dict[str, datetime]:
    cursor = get_db().question_rounds.find({"user_id": user_id, "scope": scope}, {"key": 1, "started_at": 1})
    return {doc["key"]: doc["started_at"] async for doc in cursor}


async def round_start(user_id: ObjectId, scope: str, key: str) -> datetime | None:
    doc = await get_db().question_rounds.find_one({"user_id": user_id, "scope": scope, "key": key}, {"started_at": 1})
    return doc["started_at"] if doc else None


async def start_round(user_id: ObjectId, scope: str, key: str) -> None:
    await get_db().question_rounds.update_one(
        {"user_id": user_id, "scope": scope, "key": key},
        {"$set": {"started_at": utcnow()}, "$inc": {"number": 1}},
        upsert=True,
    )


async def recent_question_ids(user_id: ObjectId, module: str, limit: int) -> list[ObjectId]:
    cursor = (
        get_db().practice_answers.find({"user_id": user_id, "module": module}, {"question_id": 1})
        .sort("created_at", -1).limit(limit)
    )
    return [doc["question_id"] async for doc in cursor]


async def recent_by_module(user_id: ObjectId, per_module: int) -> dict[str, list[dict[str, Any]]]:
    """module -> the learner's latest practice answers (percent and AI dimension marks), newest first."""
    pipeline = [
        {"$match": {"user_id": user_id}},
        {"$sort": {"created_at": -1}},
        {"$group": {"_id": "$module", "answers": {"$push": {"percent": "$percent", "dims": "$dims"}}}},
        {"$project": {"answers": {"$slice": ["$answers", per_module]}}},
    ]
    cursor = await get_db().practice_answers.aggregate(pipeline)
    return {row["_id"]: row["answers"] async for row in cursor}


async def count_answers_since(user_id: ObjectId, since: datetime | None) -> int:
    """Practice answers in the current limit period (course feature limits)."""
    return await get_db().practice_answers.count_documents({"user_id": user_id, **({"created_at": {"$gte": since}} if since else {})})
