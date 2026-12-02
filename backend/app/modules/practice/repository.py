"""MongoDB access for exercises, attempts and module progress."""

from typing import Any

from bson import ObjectId
from pymongo import ReturnDocument, UpdateOne

from app.db.mongo import get_db
from app.db.utils import utcnow
from app.domain.catalog import ACCURACY_WINDOW

# ---------- exercises ----------


async def upsert_exercises(items: list[dict[str, Any]]) -> None:
    if not items:
        return
    ops = [UpdateOne({"key": item["key"]}, {"$set": item}, upsert=True) for item in items]
    await get_db().exercises.bulk_write(ops, ordered=False)


async def get_exercise(exercise_id: ObjectId) -> dict[str, Any] | None:
    return await get_db().exercises.find_one({"_id": exercise_id})


async def get_exercises(ids: list[ObjectId]) -> list[dict[str, Any]]:
    docs = await get_db().exercises.find({"_id": {"$in": ids}}).to_list(length=None)
    order = {oid: i for i, oid in enumerate(ids)}
    return sorted(docs, key=lambda d: order[d["_id"]])


async def random_exercises(module: str, count: int, exclude: list[ObjectId] | None = None) -> list[dict[str, Any]]:
    match: dict[str, Any] = {"module": module}
    if exclude:
        match["_id"] = {"$nin": exclude}
    pipeline = [{"$match": match}, {"$sample": {"size": count}}]
    return await get_db().exercises.aggregate(pipeline).to_list(length=count)


# ---------- attempts ----------


async def insert_attempt(doc: dict[str, Any]) -> dict[str, Any]:
    doc = {**doc, "created_at": utcnow()}
    result = await get_db().attempts.insert_one(doc)
    doc["_id"] = result.inserted_id
    return doc


async def recent_attempts(user_id: ObjectId, module: str | None, limit: int) -> list[dict[str, Any]]:
    query: dict[str, Any] = {"user_id": user_id}
    if module:
        query["module"] = module
    return await get_db().attempts.find(query).sort("created_at", -1).limit(limit).to_list(length=limit)


async def recent_exercise_ids(user_id: ObjectId, module: str, limit: int) -> list[ObjectId]:
    docs = await recent_attempts(user_id, module, limit)
    return [doc["exercise_id"] for doc in docs]


async def attempts_by_ids(ids: list[ObjectId]) -> list[dict[str, Any]]:
    return await get_db().attempts.find({"_id": {"$in": ids}}).to_list(length=None)


# ---------- progress ----------


async def get_progress(user_id: ObjectId, module: str) -> dict[str, Any] | None:
    return await get_db().module_progress.find_one({"user_id": user_id, "module": module})


async def list_progress(user_id: ObjectId) -> list[dict[str, Any]]:
    return await get_db().module_progress.find({"user_id": user_id}).to_list(length=None)


async def list_progress_for_users(user_ids: list[ObjectId]) -> list[dict[str, Any]]:
    return await get_db().module_progress.find({"user_id": {"$in": user_ids}}).to_list(length=None)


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
