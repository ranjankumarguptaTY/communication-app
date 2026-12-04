"""MongoDB access for `passages`."""

from typing import Any

from bson import ObjectId
from pymongo import ReturnDocument
from pymongo.errors import DuplicateKeyError

from app.core.errors import ConflictError
from app.core.pagination import PageParams
from app.db.mongo import get_db
from app.db.utils import utcnow


def _col():  # type: ignore[no-untyped-def]
    return get_db().passages


def title_key(title: str) -> str:
    return " ".join(title.split()).casefold()


async def create(fields: dict[str, Any], actor: dict[str, Any]) -> dict[str, Any]:
    now = utcnow()
    doc = {**fields, "title_key": title_key(fields["title"]), "created_by": actor["_id"], "created_at": now, "updated_at": now}
    try:
        result = await _col().insert_one(doc)
    except DuplicateKeyError as exc:
        raise ConflictError("A passage with this title already exists.") from exc
    doc["_id"] = result.inserted_id
    return doc


async def update(passage_id: ObjectId, fields: dict[str, Any]) -> dict[str, Any] | None:
    try:
        return await _col().find_one_and_update(
            {"_id": passage_id},
            {"$set": {**fields, "title_key": title_key(fields["title"]), "updated_at": utcnow()}},
            return_document=ReturnDocument.AFTER,
        )
    except DuplicateKeyError as exc:
        raise ConflictError("A passage with this title already exists.") from exc


async def get(passage_id: ObjectId) -> dict[str, Any] | None:
    return await _col().find_one({"_id": passage_id})


async def get_many(ids: list[ObjectId]) -> dict[ObjectId, dict[str, Any]]:
    if not ids:
        return {}
    return {doc["_id"]: doc async for doc in _col().find({"_id": {"$in": ids}})}


async def by_titles(titles: list[str]) -> dict[str, ObjectId]:
    """title_key -> id, for bulk upload."""
    keys = list({title_key(t) for t in titles})
    if not keys:
        return {}
    return {doc["title_key"]: doc["_id"] async for doc in _col().find({"title_key": {"$in": keys}}, {"title_key": 1})}


async def page(search_query: dict[str, Any], params: PageParams) -> tuple[list[dict[str, Any]], int]:
    cursor = _col().find(search_query).sort("updated_at", -1).skip(params.skip).limit(params.size)
    return await cursor.to_list(length=params.size), await _col().count_documents(search_query)


async def delete(passage_id: ObjectId) -> bool:
    return (await _col().delete_one({"_id": passage_id})).deleted_count == 1
