"""MongoDB access for `certificates`."""

from typing import Any

from bson import ObjectId
from pymongo.errors import DuplicateKeyError

from app.core.security import new_verify_code
from app.db.mongo import get_db
from app.db.utils import utcnow


async def create_certificate(doc: dict[str, Any]) -> dict[str, Any]:
    for _ in range(5):  # retry on the (very unlikely) code collision
        candidate = {**doc, "verify_code": new_verify_code(), "issued_at": utcnow()}
        try:
            result = await get_db().certificates.insert_one(candidate)
        except DuplicateKeyError:
            continue
        candidate["_id"] = result.inserted_id
        return candidate
    raise RuntimeError("Could not allocate a certificate code")


async def by_code(code: str) -> dict[str, Any] | None:
    return await get_db().certificates.find_one({"verify_code": code})


async def count_for_users(user_ids: list[ObjectId]) -> int:
    if not user_ids:
        return 0
    return await get_db().certificates.count_documents({"user_id": {"$in": user_ids}})


async def for_user(user_id: ObjectId) -> list[dict[str, Any]]:
    cursor = get_db().certificates.find({"user_id": user_id}).sort("issued_at", -1)
    return await cursor.to_list(length=50)


async def latest_for_users(user_ids: list[ObjectId]) -> dict[ObjectId, int]:
    """Each student's most recent RCI score."""
    if not user_ids:
        return {}
    cursor = await get_db().certificates.aggregate(
        [
            {"$match": {"user_id": {"$in": user_ids}}},
            {"$sort": {"issued_at": -1}},
            {"$group": {"_id": "$user_id", "rci_score": {"$first": "$rci_score"}}},
        ]
    )
    return {row["_id"]: row["rci_score"] async for row in cursor}
