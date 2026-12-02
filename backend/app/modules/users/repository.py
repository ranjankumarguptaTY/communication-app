"""MongoDB access for the `users` collection."""

from datetime import datetime
from typing import Any

from bson import ObjectId
from pymongo import ReturnDocument
from pymongo.errors import DuplicateKeyError

from app.core.errors import ConflictError
from app.db.mongo import get_db
from app.db.utils import utcnow


def _col():  # noqa: ANN202 - collection type is verbose
    return get_db().users


async def find_by_email(email: str) -> dict[str, Any] | None:
    return await _col().find_one({"email": email.lower()})


async def find_by_id(user_id: ObjectId) -> dict[str, Any] | None:
    return await _col().find_one({"_id": user_id})


async def find_many_by_ids(user_ids: list[ObjectId]) -> list[dict[str, Any]]:
    return await _col().find({"_id": {"$in": user_ids}}).to_list(length=None)


async def create(
    *,
    email: str,
    full_name: str,
    password_hash: str,
    role: str = "learner",
    institution_id: ObjectId | None = None,
    group_ids: list[ObjectId] | None = None,
    must_change_password: bool = False,
) -> dict[str, Any]:
    now = utcnow()
    doc: dict[str, Any] = {
        "email": email.lower(),
        "full_name": full_name.strip(),
        "password_hash": password_hash,
        "role": role,
        "institution_id": institution_id,
        "group_ids": group_ids or [],
        "is_active": True,
        "must_change_password": must_change_password,
        "failed_logins": 0,
        "locked_until": None,
        "created_at": now,
        "updated_at": now,
    }
    try:
        result = await _col().insert_one(doc)
    except DuplicateKeyError as exc:
        raise ConflictError("An account with this email already exists.") from exc
    doc["_id"] = result.inserted_id
    return doc


async def update(user_id: ObjectId, fields: dict[str, Any]) -> dict[str, Any] | None:
    fields = {**fields, "updated_at": utcnow()}
    return await _col().find_one_and_update(
        {"_id": user_id}, {"$set": fields}, return_document=ReturnDocument.AFTER
    )


async def record_failed_login(user_id: ObjectId, lock_until: datetime | None) -> None:
    update_doc: dict[str, Any] = {"$inc": {"failed_logins": 1}}
    if lock_until is not None:
        update_doc["$set"] = {"locked_until": lock_until, "failed_logins": 0}
    await _col().update_one({"_id": user_id}, update_doc)


async def reset_failed_logins(user_id: ObjectId) -> None:
    await _col().update_one({"_id": user_id}, {"$set": {"failed_logins": 0, "locked_until": None}})


async def list_users(
    *, query: dict[str, Any], skip: int, limit: int
) -> tuple[list[dict[str, Any]], int]:
    cursor = _col().find(query, {"password_hash": 0}).sort("created_at", -1).skip(skip).limit(limit)
    items = await cursor.to_list(length=limit)
    total = await _col().count_documents(query)
    return items, total


async def exists_with_role(role: str) -> bool:
    return await _col().count_documents({"role": role}, limit=1) > 0


async def add_to_group(user_ids: list[ObjectId], group_id: ObjectId) -> None:
    await _col().update_many({"_id": {"$in": user_ids}}, {"$addToSet": {"group_ids": group_id}})


async def remove_from_group(user_ids: list[ObjectId], group_id: ObjectId) -> None:
    await _col().update_many({"_id": {"$in": user_ids}}, {"$pull": {"group_ids": group_id}})
