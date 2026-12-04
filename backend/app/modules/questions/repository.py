"""MongoDB access for `questions` (one document per question; edits update it in place)."""

from typing import Any

from bson import ObjectId
from pymongo import ReturnDocument
from pymongo.errors import BulkWriteError, DuplicateKeyError

from app.core.errors import ConflictError
from app.core.pagination import PageParams
from app.db.mongo import get_db
from app.db.utils import utcnow

# Fields a list row needs; keeps the answer key and long text out of list queries.
ROW_FIELDS = {
    "question_title": 1, "type": 1, "applications": 1, "difficulty_level": 1, "status": 1,
    "component": 1, "module": 1, "area": 1, "topic": 1, "marks": 1, "updated_at": 1,
}


def _col():  # type: ignore[no-untyped-def]
    return get_db().questions


def title_key(title: str) -> str:
    return " ".join(title.split()).casefold()


DUPLICATE = "A question with this title already exists in this module."


async def insert(doc: dict[str, Any]) -> dict[str, Any]:
    try:
        result = await _col().insert_one(doc)
    except DuplicateKeyError as exc:
        raise ConflictError(DUPLICATE) from exc
    doc["_id"] = result.inserted_id
    return doc


async def insert_many(docs: list[dict[str, Any]]) -> int:
    if not docs:
        return 0
    try:
        result = await _col().insert_many(docs, ordered=True)
    except BulkWriteError as exc:
        raise ConflictError(DUPLICATE) from exc
    return len(result.inserted_ids)


async def replace_fields(question_id: ObjectId, fields: dict[str, Any]) -> dict[str, Any] | None:
    try:
        return await _col().find_one_and_update(
            {"_id": question_id}, {"$set": {**fields, "updated_at": utcnow()}}, return_document=ReturnDocument.AFTER
        )
    except DuplicateKeyError as exc:
        raise ConflictError(DUPLICATE) from exc


async def set_clip_text(question_id: ObjectId, clip: dict[str, Any]) -> None:
    """Keep the text of a question's audio clip (not an edit: `updated_at` stays)."""
    await _col().update_one({"_id": question_id}, {"$set": {"clip_text": clip}})


async def get(question_id: ObjectId) -> dict[str, Any] | None:
    return await _col().find_one({"_id": question_id})


async def get_many(ids: list[ObjectId]) -> dict[ObjectId, dict[str, Any]]:
    if not ids:
        return {}
    return {doc["_id"]: doc async for doc in _col().find({"_id": {"$in": ids}})}


async def rows(query: dict[str, Any], params: PageParams) -> tuple[list[dict[str, Any]], int]:
    cursor = _col().find(query, ROW_FIELDS).sort("updated_at", -1).skip(params.skip).limit(params.size)
    return await cursor.to_list(length=params.size), await _col().count_documents(query)


async def delete(question_id: ObjectId) -> bool:
    return (await _col().delete_one({"_id": question_id})).deleted_count == 1


async def set_in_use(ids: list[ObjectId]) -> None:
    if ids:
        await _col().update_many({"_id": {"$in": ids}, "in_use": {"$ne": True}}, {"$set": {"in_use": True}})


async def sample(query: dict[str, Any], count: int, exclude: list[ObjectId] | None = None) -> list[dict[str, Any]]:
    """`count` random questions matching `query` (Mongo $sample, as TF's automatic selection)."""
    match = dict(query)
    if exclude:
        match["_id"] = {"$nin": exclude}
    cursor = await _col().aggregate([{"$match": match}, {"$sample": {"size": count}}])
    return await cursor.to_list(length=count)


async def count(query: dict[str, Any]) -> int:
    return await _col().count_documents(query)


async def counts_by(field: str, query: dict[str, Any]) -> dict[Any, int]:
    cursor = await _col().aggregate([{"$match": query}, {"$group": {"_id": f"${field}", "n": {"$sum": 1}}}])
    return {row["_id"]: row["n"] async for row in cursor}


async def area_topic_pairs(module: str) -> list[tuple[str, str | None]]:
    """Distinct (area, topic) pairs used by questions of a module."""
    cursor = await _col().aggregate([
        {"$match": {"module": module, "area": {"$ne": None}}},
        {"$group": {"_id": {"area": "$area", "topic": "$topic"}}},
    ])
    return [(row["_id"]["area"], row["_id"].get("topic")) async for row in cursor]


async def existing_title_keys(module_keys: list[tuple[str, str]]) -> set[tuple[str, str]]:
    """Which (module, title_key) pairs are already in the bank - for bulk upload."""
    if not module_keys:
        return set()
    ors = [{"module": m, "title_key": t} for m, t in module_keys]
    found: set[tuple[str, str]] = set()
    for start in range(0, len(ors), 500):
        async for doc in _col().find({"$or": ors[start : start + 500]}, {"module": 1, "title_key": 1}):
            found.add((doc["module"], doc["title_key"]))
    return found
