"""User profile and super-admin user management."""

import re
from typing import Any

from app.core.errors import NotFoundError, ValidationAppError
from app.db.utils import serialize, to_object_id
from app.modules.users import repository
from app.modules.users.schemas import AdminUserUpdateIn, UserListOut, UserOut


def to_user_out(doc: dict[str, Any]) -> UserOut:
    return UserOut.model_validate(serialize({k: v for k, v in doc.items() if k != "password_hash"}))


async def update_profile(user: dict[str, Any], full_name: str) -> UserOut:
    updated = await repository.update(user["_id"], {"full_name": full_name.strip()})
    if updated is None:
        raise NotFoundError("User not found.")
    return to_user_out(updated)


async def list_users(search: str | None, role: str | None, page: int, size: int) -> UserListOut:
    query: dict[str, Any] = {}
    if search:
        # Escape user input before using it in a regex (prevents ReDoS / injection)
        pattern = re.escape(search.strip()[:80])
        query["$or"] = [
            {"email": {"$regex": pattern, "$options": "i"}},
            {"full_name": {"$regex": pattern, "$options": "i"}},
        ]
    if role:
        query["role"] = role
    items, total = await repository.list_users(query=query, skip=(page - 1) * size, limit=size)
    return UserListOut(items=[to_user_out(item) for item in items], total=total)


async def admin_update(actor: dict[str, Any], user_id: str, body: AdminUserUpdateIn) -> UserOut:
    oid = to_object_id(user_id, "User")
    if oid == actor["_id"]:
        raise ValidationAppError("You cannot change your own role or status.")
    fields = body.model_dump(exclude_none=True)
    if not fields:
        raise ValidationAppError("Nothing to update.")
    updated = await repository.update(oid, fields)
    if updated is None:
        raise NotFoundError("User not found.")
    return to_user_out(updated)
