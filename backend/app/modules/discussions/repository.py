"""MongoDB access for `group_discussions`."""

from datetime import datetime
from typing import Any

from bson import ObjectId
from pymongo import ReturnDocument

from app.db.mongo import get_db
from app.db.utils import utcnow


async def insert(doc: dict[str, Any]) -> dict[str, Any]:
    doc = {**doc, "created_at": utcnow()}
    result = await get_db().group_discussions.insert_one(doc)
    doc["_id"] = result.inserted_id
    return doc


async def get_for_user(discussion_id: ObjectId, user_id: ObjectId) -> dict[str, Any] | None:
    return await get_db().group_discussions.find_one({"_id": discussion_id, "user_id": user_id})


async def append(
    discussion_id: ObjectId, expected_lines: int, lines: list[dict[str, Any]], student_turn: bool
) -> dict[str, Any] | None:
    """Adds lines only if nothing changed since the discussion was read (no double turns)."""
    update: dict[str, Any] = {"$push": {"lines": {"$each": lines}}}
    if student_turn:
        update["$inc"] = {"student_turns": 1}
    return await get_db().group_discussions.find_one_and_update(
        {"_id": discussion_id, "status": "in_progress", "lines": {"$size": expected_lines}},
        update,
        return_document=ReturnDocument.AFTER,
    )


async def finish(discussion_id: ObjectId, closing: dict[str, Any], fields: dict[str, Any]) -> dict[str, Any] | None:
    return await get_db().group_discussions.find_one_and_update(
        {"_id": discussion_id, "status": "in_progress"},
        {"$set": {**fields, "status": "completed", "completed_at": utcnow()}, "$push": {"lines": closing}},
        return_document=ReturnDocument.AFTER,
    )


async def page_for_user(user_id: ObjectId, skip: int, limit: int) -> tuple[list[dict[str, Any]], int]:
    coll = get_db().group_discussions
    query = {"user_id": user_id}
    projection = {"topic": 1, "status": 1, "overall_score": 1, "created_at": 1}
    docs = await coll.find(query, projection).sort("created_at", -1).skip(skip).limit(limit).to_list(length=limit)
    return docs, await coll.count_documents(query)


async def recent_scores(user_id: ObjectId, limit: int) -> list[tuple[Any, float]]:
    """(created_at, overall score) of the learner's latest finished group discussions."""
    query = {"user_id": user_id, "status": "completed", "overall_score": {"$ne": None}}
    coll = get_db().group_discussions
    cursor = coll.find(query, {"overall_score": 1, "created_at": 1}).sort("created_at", -1).limit(limit)
    return [(d["created_at"], d["overall_score"]) async for d in cursor]


async def count_since(user_id: ObjectId, since: datetime | None) -> int:
    return await get_db().group_discussions.count_documents({"user_id": user_id, **({"created_at": {"$gte": since}} if since else {})})
