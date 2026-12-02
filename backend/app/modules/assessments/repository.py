"""MongoDB access for `assessment_sessions`."""

from typing import Any

from bson import ObjectId
from pymongo import ReturnDocument

from app.db.mongo import get_db
from app.db.utils import utcnow


async def insert(doc: dict[str, Any]) -> dict[str, Any]:
    result = await get_db().assessment_sessions.insert_one(doc)
    doc["_id"] = result.inserted_id
    return doc


async def get_for_user(session_id: ObjectId, user_id: ObjectId) -> dict[str, Any] | None:
    return await get_db().assessment_sessions.find_one({"_id": session_id, "user_id": user_id})


async def find_open(user_id: ObjectId, kind: str, ref: dict[str, Any]) -> dict[str, Any] | None:
    return await get_db().assessment_sessions.find_one(
        {"user_id": user_id, "kind": kind, "status": "in_progress", "expires_at": {"$gt": utcnow()}, **ref}
    )


async def set_item_answer(session_id: ObjectId, index: int, attempt_id: ObjectId, score: int) -> dict[str, Any] | None:
    return await get_db().assessment_sessions.find_one_and_update(
        {"_id": session_id, "status": "in_progress"},
        {"$set": {f"items.{index}.attempt_id": attempt_id, f"items.{index}.score": score}},
        return_document=ReturnDocument.AFTER,
    )


async def complete(session_id: ObjectId, fields: dict[str, Any]) -> dict[str, Any] | None:
    """Mark completed only once (guards against double submission)."""
    return await get_db().assessment_sessions.find_one_and_update(
        {"_id": session_id, "status": "in_progress"},
        {"$set": {**fields, "completed_at": utcnow()}},
        return_document=ReturnDocument.AFTER,
    )


async def complete_meta(session_id: ObjectId, certificate_code: str) -> dict[str, Any] | None:
    return await get_db().assessment_sessions.find_one_and_update(
        {"_id": session_id},
        {"$set": {"certificate_code": certificate_code}},
        return_document=ReturnDocument.AFTER,
    )


async def list_for_user(user_id: ObjectId, kind: str | None, limit: int) -> list[dict[str, Any]]:
    query: dict[str, Any] = {"user_id": user_id}
    if kind:
        query["kind"] = kind
    cursor = get_db().assessment_sessions.find(query, {"items": 0}).sort("started_at", -1).limit(limit)
    return await cursor.to_list(length=limit)


async def completed_for_mock(mock_id: ObjectId) -> list[dict[str, Any]]:
    cursor = get_db().assessment_sessions.find(
        {"kind": "mock", "mock_id": mock_id, "status": "completed"}, {"items": 0}
    )
    return await cursor.to_list(length=None)


async def latest_aps_for_users(user_ids: list[ObjectId]) -> list[dict[str, Any]]:
    pipeline = [
        {"$match": {"user_id": {"$in": user_ids}, "kind": "aps", "status": "completed"}},
        {"$sort": {"completed_at": -1}},
        {"$group": {"_id": "$user_id", "aps_score": {"$first": "$aps_score"}}},
    ]
    return await get_db().assessment_sessions.aggregate(pipeline).to_list(length=None)
