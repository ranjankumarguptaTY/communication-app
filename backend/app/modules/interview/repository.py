"""MongoDB access for `interviews`."""

from datetime import datetime
from typing import Any

from bson import ObjectId
from pymongo import ReturnDocument

from app.db.mongo import get_db
from app.db.utils import utcnow


async def insert(doc: dict[str, Any]) -> dict[str, Any]:
    doc = {**doc, "created_at": utcnow()}
    result = await get_db().interviews.insert_one(doc)
    doc["_id"] = result.inserted_id
    return doc


async def get_for_user(interview_id: ObjectId, user_id: ObjectId) -> dict[str, Any] | None:
    return await get_db().interviews.find_one({"_id": interview_id, "user_id": user_id})


async def set_answer(interview_id: ObjectId, index: int, answer: dict[str, Any]) -> dict[str, Any] | None:
    """Writes only if that question is still unanswered (guards double submission)."""
    fields = {f"questions.{index}.{key}": value for key, value in answer.items()}
    return await get_db().interviews.find_one_and_update(
        {"_id": interview_id, "status": "in_progress", f"questions.{index}.answered": False},
        {"$set": fields},
        return_document=ReturnDocument.AFTER,
    )


async def finish(interview_id: ObjectId, fields: dict[str, Any]) -> dict[str, Any] | None:
    return await get_db().interviews.find_one_and_update(
        {"_id": interview_id, "status": "in_progress"},
        {"$set": {**fields, "status": "completed", "completed_at": utcnow()}},
        return_document=ReturnDocument.AFTER,
    )


async def page_for_user(user_id: ObjectId, skip: int, limit: int) -> tuple[list[dict[str, Any]], int]:
    coll = get_db().interviews
    query = {"user_id": user_id}
    projection = {"role": 1, "mode": 1, "status": 1, "overall_score": 1, "created_at": 1}
    docs = await coll.find(query, projection).sort("created_at", -1).skip(skip).limit(limit).to_list(length=limit)
    return docs, await coll.count_documents(query)


async def recent_scores(user_id: ObjectId, limit: int) -> list[tuple[Any, float]]:
    """(created_at, overall score) of the learner's latest finished interviews."""
    query = {"user_id": user_id, "status": "completed", "overall_score": {"$ne": None}}
    cursor = get_db().interviews.find(query, {"overall_score": 1, "created_at": 1}).sort("created_at", -1).limit(limit)
    return [(d["created_at"], d["overall_score"]) async for d in cursor]


async def count_since(user_id: ObjectId, since: datetime | None) -> int:
    return await get_db().interviews.count_documents({"user_id": user_id, **({"created_at": {"$gte": since}} if since else {})})
