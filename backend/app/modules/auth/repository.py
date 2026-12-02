"""Refresh-token storage (hashed, with rotation families)."""

from datetime import datetime
from typing import Any

from bson import ObjectId

from app.db.mongo import get_db
from app.db.utils import utcnow


async def store(*, token_hash: str, user_id: ObjectId, family_id: str, expires_at: datetime) -> None:
    await get_db().refresh_tokens.insert_one(
        {
            "token_hash": token_hash,
            "user_id": user_id,
            "family_id": family_id,
            "expires_at": expires_at,
            "revoked": False,
            "created_at": utcnow(),
        }
    )


async def find(token_hash: str) -> dict[str, Any] | None:
    return await get_db().refresh_tokens.find_one({"token_hash": token_hash})


async def revoke(token_hash: str) -> bool:
    """Atomically revoke one token. Returns False if it was already revoked (reuse)."""
    result = await get_db().refresh_tokens.update_one(
        {"token_hash": token_hash, "revoked": False}, {"$set": {"revoked": True}}
    )
    return result.modified_count == 1


async def revoke_family(family_id: str) -> None:
    await get_db().refresh_tokens.update_many({"family_id": family_id}, {"$set": {"revoked": True}})


async def revoke_all_for_user(user_id: ObjectId) -> None:
    await get_db().refresh_tokens.update_many({"user_id": user_id}, {"$set": {"revoked": True}})
