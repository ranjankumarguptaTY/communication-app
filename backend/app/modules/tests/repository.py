"""MongoDB access for `tests` and `test_attempts`."""

from datetime import datetime
from typing import Any

from bson import ObjectId
from pymongo import ReturnDocument
from pymongo.errors import DuplicateKeyError

from app.core.pagination import PageParams
from app.db.mongo import get_db
from app.db.utils import utcnow

ATTEMPT_LIST_FIELDS = {"items": 0}


def _tests():  # type: ignore[no-untyped-def]
    return get_db().tests


def _attempts():  # type: ignore[no-untyped-def]
    return get_db().test_attempts


# ---------- tests ----------


async def insert_test(doc: dict[str, Any]) -> dict[str, Any]:
    result = await _tests().insert_one(doc)
    doc["_id"] = result.inserted_id
    return doc


async def get_test(test_id: ObjectId) -> dict[str, Any] | None:
    return await _tests().find_one({"_id": test_id})


async def update_test(test_id: ObjectId, fields: dict[str, Any]) -> dict[str, Any] | None:
    return await _tests().find_one_and_update(
        {"_id": test_id}, {"$set": {**fields, "updated_at": utcnow()}}, return_document=ReturnDocument.AFTER
    )


async def delete_test(test_id: ObjectId) -> None:
    await _tests().delete_one({"_id": test_id})


async def test_page(query: dict[str, Any], params: PageParams) -> tuple[list[dict[str, Any]], int]:
    cursor = _tests().find(query).sort("created_at", -1).skip(params.skip).limit(params.size)
    return await cursor.to_list(length=params.size), await _tests().count_documents(query)


# ---------- attempts ----------


async def insert_attempt(doc: dict[str, Any]) -> dict[str, Any] | None:
    """None when a concurrent request already created this user's attempt (unique index)."""
    try:
        result = await _attempts().insert_one(doc)
    except DuplicateKeyError:
        return None
    doc["_id"] = result.inserted_id
    return doc


async def find_attempt(test_id: ObjectId, user_id: ObjectId) -> dict[str, Any] | None:
    return await _attempts().find_one({"test_id": test_id, "user_id": user_id})


async def open_attempt_of_kind(user_id: ObjectId, kind: str) -> dict[str, Any] | None:
    return await _attempts().find_one({"user_id": user_id, "kind": kind, "status": "in_progress"})


async def get_attempt(attempt_id: ObjectId, user_id: ObjectId) -> dict[str, Any] | None:
    return await _attempts().find_one({"_id": attempt_id, "user_id": user_id})


async def save_item(attempt_id: ObjectId, index: int, fields: dict[str, Any]) -> bool:
    updates = {f"items.{index}.{k}": v for k, v in fields.items()}
    result = await _attempts().update_one({"_id": attempt_id, "status": "in_progress"}, {"$set": updates})
    return result.matched_count == 1


async def finish(attempt_id: ObjectId, fields: dict[str, Any]) -> dict[str, Any] | None:
    """Mark submitted exactly once (guards against double submission)."""
    return await _attempts().find_one_and_update(
        {"_id": attempt_id, "status": "in_progress"},
        {"$set": {**fields, "status": "submitted", "submitted_at": utcnow()}},
        return_document=ReturnDocument.AFTER,
    )


async def attempts_for(user_id: ObjectId, test_ids: list[ObjectId]) -> dict[ObjectId, dict[str, Any]]:
    if not test_ids:
        return {}
    cursor = _attempts().find({"user_id": user_id, "test_id": {"$in": test_ids}}, ATTEMPT_LIST_FIELDS)
    return {doc["test_id"]: doc async for doc in cursor}


async def attempt_page(query: dict[str, Any], params: PageParams) -> tuple[list[dict[str, Any]], int]:
    cursor = _attempts().find(query, ATTEMPT_LIST_FIELDS).sort("started_at", -1).skip(params.skip).limit(params.size)
    return await cursor.to_list(length=params.size), await _attempts().count_documents(query)


async def attempt_counts(test_ids: list[ObjectId]) -> dict[ObjectId, int]:
    if not test_ids:
        return {}
    cursor = await _attempts().aggregate(
        [{"$match": {"test_id": {"$in": test_ids}}}, {"$group": {"_id": "$test_id", "n": {"$sum": 1}}}]
    )
    return {row["_id"]: row["n"] async for row in cursor}


async def count_attempts(test_id: ObjectId) -> int:
    return await _attempts().count_documents({"test_id": test_id})


async def recent_percents(user_id: ObjectId, limit: int) -> list[float]:
    cursor = (
        _attempts().find({"user_id": user_id, "status": "submitted", "percent": {"$ne": None}}, {"percent": 1})
        .sort("submitted_at", -1).limit(limit)
    )
    return [doc["percent"] async for doc in cursor]


async def get_tests(ids: list[ObjectId]) -> dict[ObjectId, dict[str, Any]]:
    if not ids:
        return {}
    return {doc["_id"]: doc async for doc in _tests().find({"_id": {"$in": ids}})}


async def count_tests(query: dict[str, Any]) -> int:
    return await _tests().count_documents(query, limit=1)


async def set_attempt_fields(attempt_id: ObjectId, fields: dict[str, Any]) -> None:
    await _attempts().update_one({"_id": attempt_id}, {"$set": fields})


async def recent_percents_of_kind(user_id: ObjectId, kind: str, limit: int) -> list[float]:
    query = {"user_id": user_id, "kind": kind, "status": "submitted", "percent": {"$ne": None}}
    cursor = _attempts().find(query, {"percent": 1}).sort("submitted_at", -1).limit(limit)
    return [doc["percent"] async for doc in cursor]


async def count_own_attempts_since(user_id: ObjectId, since: datetime | None) -> int:
    """Module and own practice tests started in the current limit period (assigned tests never count)."""
    return await _attempts().count_documents({**{"user_id": user_id, **({"started_at": {"$gte": since}} if since else {})}, "kind": {"$in": ["module", "self"]}})
