"""MongoDB access for the `branches` collection."""

from typing import Any

from bson import ObjectId
from pymongo import ReturnDocument
from pymongo.errors import DuplicateKeyError

from app.core.errors import ConflictError
from app.core.pagination import PageParams, search_filter
from app.db.mongo import get_db
from app.db.utils import utcnow

OPTIONS_CAP = 200
DUPLICATE = "That branch is already in the list."


async def active_names() -> list[str]:
    cursor = get_db().branches.find({"active": True}, {"name": 1}).sort("key", 1).limit(OPTIONS_CAP)
    return [doc["name"] for doc in await cursor.to_list(length=OPTIONS_CAP)]


async def find_by_key(key: str) -> dict[str, Any] | None:
    return await get_db().branches.find_one({"key": key})


async def get(branch_id: ObjectId) -> dict[str, Any] | None:
    return await get_db().branches.find_one({"_id": branch_id})


async def page(search: str | None, params: PageParams) -> tuple[list[dict[str, Any]], int]:
    query = search_filter(search, ("name",))
    cursor = get_db().branches.find(query).sort("key", 1).skip(params.skip).limit(params.size)
    return await cursor.to_list(length=params.size), await get_db().branches.count_documents(query)


async def create(name: str, key: str) -> dict[str, Any]:
    doc = {"name": name, "key": key, "active": True, "created_at": utcnow()}
    try:
        result = await get_db().branches.insert_one(doc)
    except DuplicateKeyError as exc:
        raise ConflictError(DUPLICATE) from exc
    doc["_id"] = result.inserted_id
    return doc


async def update(branch_id: ObjectId, fields: dict[str, Any]) -> dict[str, Any] | None:
    try:
        return await get_db().branches.find_one_and_update(
            {"_id": branch_id}, {"$set": fields}, return_document=ReturnDocument.AFTER
        )
    except DuplicateKeyError as exc:
        raise ConflictError(DUPLICATE) from exc


async def delete(branch_id: ObjectId) -> bool:
    return (await get_db().branches.delete_one({"_id": branch_id})).deleted_count == 1


async def rename_on_students(old: str, new: str) -> int:
    """Students who registered under the old name follow the rename."""
    result = await get_db().users.update_many({"role": "learner", "branch": old}, {"$set": {"branch": new}})
    return result.modified_count


async def seed(names: list[tuple[str, str]]) -> int:
    """Adds the starter list only when there is no list yet."""
    if await get_db().branches.estimated_document_count() > 0:
        return 0
    now = utcnow()
    await get_db().branches.insert_many([{"name": n, "key": k, "active": True, "created_at": now} for n, k in names])
    return len(names)
