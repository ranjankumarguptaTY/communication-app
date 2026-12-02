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


async def for_user(user_id: ObjectId) -> list[dict[str, Any]]:
    cursor = get_db().certificates.find({"user_id": user_id}).sort("issued_at", -1)
    return await cursor.to_list(length=50)
