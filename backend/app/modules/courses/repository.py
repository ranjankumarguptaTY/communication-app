"""MongoDB access for `courses`."""

from collections.abc import Callable
from typing import Any

from pymongo import ReturnDocument
from pymongo.errors import DuplicateKeyError

from app.core.errors import ConflictError
from app.db.mongo import get_db
from app.db.utils import utcnow


async def all_courses() -> list[dict[str, Any]]:
    """Courses are few (one per product line), so the whole list is read at once."""
    return await get_db().courses.find({}).sort([("order", 1), ("title", 1)]).to_list(length=200)


async def get(key: str) -> dict[str, Any] | None:
    return await get_db().courses.find_one({"key": key})


async def insert(doc: dict[str, Any]) -> dict[str, Any]:
    now = utcnow()
    doc = {**doc, "created_at": now, "updated_at": now}
    try:
        result = await get_db().courses.insert_one(doc)
    except DuplicateKeyError as exc:
        raise ConflictError("A course with this key already exists.") from exc
    doc["_id"] = result.inserted_id
    return doc


async def update(key: str, fields: dict[str, Any]) -> dict[str, Any] | None:
    return await get_db().courses.find_one_and_update(
        {"key": key}, {"$set": {**fields, "updated_at": utcnow()}}, return_document=ReturnDocument.AFTER
    )


async def seed(docs: list[dict[str, Any]]) -> int:
    """Insert the default courses that do not exist yet; returns how many were added."""
    added = 0
    for doc in docs:
        result = await get_db().courses.update_one(
            {"key": doc["key"]}, {"$setOnInsert": {**doc, "created_at": utcnow(), "updated_at": utcnow()}}, upsert=True
        )
        added += 1 if result.upserted_id is not None else 0
    return added


async def migrate_areas(to_features: Callable[[dict[str, Any]], list[dict[str, Any]]]) -> int:
    """Courses saved with `areas` (before features existed) get `features`; returns how many."""
    changed = 0
    async for doc in get_db().courses.find({"features": {"$exists": False}}):
        await get_db().courses.update_one(
            {"_id": doc["_id"]}, {"$set": {"features": to_features(doc), "updated_at": utcnow()}, "$unset": {"areas": ""}}
        )
        changed += 1
    return changed
