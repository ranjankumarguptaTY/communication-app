"""MongoDB access for `role_permissions` (one document per management role)."""

from typing import Any

from app.db.mongo import get_db
from app.db.utils import utcnow


async def all_roles() -> list[dict[str, Any]]:
    return await get_db().role_permissions.find({}, {"_id": 0}).to_list(length=None)


async def count() -> int:
    return await get_db().role_permissions.count_documents({})


async def upsert(role: str, grants: dict[str, str]) -> None:
    await get_db().role_permissions.update_one(
        {"role": role},
        {"$set": {"grants": grants, "updated_at": utcnow()}, "$setOnInsert": {"created_at": utcnow()}},
        upsert=True,
    )
