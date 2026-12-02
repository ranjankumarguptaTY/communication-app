"""MongoDB access for `interviews`."""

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


async def list_for_user(user_id: ObjectId, limit: int) -> list[dict[str, Any]]:
    cursor = (
        get_db().interviews.find({"user_id": user_id}, {"questions": 0})
        .sort("created_at", -1)
        .limit(limit)
    )
    return await cursor.to_list(length=limit)
