"""MongoDB access for the `skills` and `modules` collections."""

from typing import Any

from pymongo import ASCENDING, ReturnDocument
from pymongo.errors import DuplicateKeyError

from app.core.errors import ConflictError
from app.db.mongo import get_db
from app.db.utils import utcnow

_PROJECTION = {"_id": 0}


# ---------- skills ----------


async def list_skills() -> list[dict[str, Any]]:
    cursor = get_db().skills.find({}, _PROJECTION).sort([("order", ASCENDING), ("title", ASCENDING)])
    return await cursor.to_list(length=None)


async def get_skill(key: str) -> dict[str, Any] | None:
    return await get_db().skills.find_one({"key": key}, _PROJECTION)


async def insert_skill(doc: dict[str, Any]) -> dict[str, Any]:
    now = utcnow()
    doc = {**doc, "created_at": now, "updated_at": now}
    try:
        await get_db().skills.insert_one(dict(doc))
    except DuplicateKeyError as exc:
        raise ConflictError("A skill with this key already exists.") from exc
    return doc


async def update_skill(key: str, fields: dict[str, Any]) -> dict[str, Any] | None:
    return await get_db().skills.find_one_and_update(
        {"key": key},
        {"$set": {**fields, "updated_at": utcnow()}},
        projection=_PROJECTION,
        return_document=ReturnDocument.AFTER,
    )


async def delete_skill(key: str) -> bool:
    result = await get_db().skills.delete_one({"key": key})
    return result.deleted_count == 1


async def count_skills() -> int:
    return await get_db().skills.count_documents({})


# ---------- modules ----------


async def list_modules() -> list[dict[str, Any]]:
    cursor = get_db().modules.find({}, _PROJECTION).sort([("order", ASCENDING), ("title", ASCENDING)])
    return await cursor.to_list(length=None)


async def get_module(key: str) -> dict[str, Any] | None:
    return await get_db().modules.find_one({"key": key}, _PROJECTION)


async def insert_module(doc: dict[str, Any]) -> dict[str, Any]:
    now = utcnow()
    doc = {**doc, "created_at": now, "updated_at": now}
    try:
        await get_db().modules.insert_one(dict(doc))
    except DuplicateKeyError as exc:
        raise ConflictError("A module with this key already exists.") from exc
    return doc


async def update_module(key: str, fields: dict[str, Any]) -> dict[str, Any] | None:
    return await get_db().modules.find_one_and_update(
        {"key": key},
        {"$set": {**fields, "updated_at": utcnow()}},
        projection=_PROJECTION,
        return_document=ReturnDocument.AFTER,
    )


async def delete_module(key: str) -> bool:
    result = await get_db().modules.delete_one({"key": key})
    return result.deleted_count == 1


async def count_modules(skill: str | None = None) -> int:
    query: dict[str, Any] = {} if skill is None else {"skill": skill}
    return await get_db().modules.count_documents(query)


async def seed(skills: list[dict[str, Any]], modules: list[dict[str, Any]]) -> None:
    now = utcnow()
    stamp = {"created_at": now, "updated_at": now}
    if skills:
        await get_db().skills.insert_many([{**doc, **stamp} for doc in skills])
    if modules:
        await get_db().modules.insert_many([{**doc, **stamp} for doc in modules])
