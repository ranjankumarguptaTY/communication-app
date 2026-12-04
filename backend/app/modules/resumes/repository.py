"""MongoDB access for `resumes` (one per student)."""

from typing import Any

from bson import ObjectId

from app.db.mongo import get_db
from app.db.utils import utcnow


async def get(user_id: ObjectId) -> dict[str, Any] | None:
    return await get_db().resumes.find_one({"user_id": user_id})


async def save(user_id: ObjectId, fields: dict[str, Any]) -> dict[str, Any]:
    doc = {**fields, "user_id": user_id, "uploaded_at": utcnow()}
    await get_db().resumes.replace_one({"user_id": user_id}, doc, upsert=True)
    return doc


async def delete(user_id: ObjectId) -> bool:
    result = await get_db().resumes.delete_one({"user_id": user_id})
    return result.deleted_count > 0
