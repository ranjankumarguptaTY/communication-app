"""Profile updates and the platform-wide account list."""

from typing import Any

from app.core.errors import ForbiddenError, NotFoundError, ValidationAppError
from app.core.pagination import Page, PageParams, search_filter
from app.db.utils import serialize, to_object_id
from app.modules.users import repository
from app.modules.enrollments import repository as enrollments_repo
from app.modules.institutions import repository as orgs_repo
from app.modules.users.schemas import LevelChangeOut, ProfileOut, UserOut


def to_user_out(doc: dict[str, Any]) -> UserOut:
    return UserOut.model_validate(serialize({k: v for k, v in doc.items() if k != "password_hash"}))


async def update_profile(user: dict[str, Any], full_name: str) -> UserOut:
    updated = await repository.update(user["_id"], {"full_name": full_name.strip()})
    if updated is None:
        raise NotFoundError("User not found.")
    if updated.get("role") == "learner":
        await enrollments_repo.sync_student(updated)  # approval lists show the new name
    return to_user_out(updated)


async def profile(user: dict[str, Any]) -> ProfileOut:
    """Batch names and level history: only what the profile screen adds to /auth/me."""
    if user.get("role") != "learner":
        return ProfileOut()
    history = [
        LevelChangeOut(level=h["level"], at=h["at"], source=h.get("source", ""))
        for h in reversed(user.get("level_history", [])[-10:])
    ]
    return ProfileOut(batches=await orgs_repo.group_names(user.get("group_ids", [])), level_history=history)


async def list_users(search: str | None, role: str | None, page: PageParams) -> Page[UserOut]:
    query: dict[str, Any] = search_filter(search, ("email", "full_name"))
    if role:
        query["role"] = role
    items, total = await repository.list_users(query=query, skip=page.skip, limit=page.size)
    return Page[UserOut].build([to_user_out(item) for item in items], total, page)


async def set_active(actor: dict[str, Any], user_id: str, is_active: bool) -> UserOut:
    oid = to_object_id(user_id, "User")
    if oid == actor["_id"]:
        raise ValidationAppError("You cannot suspend your own account.")
    target = await repository.find_by_id(oid)
    if target is None:
        raise NotFoundError("User not found.")
    if target["role"] == "super_admin" and actor["role"] != "super_admin":
        raise ForbiddenError("Only a super admin can change a super admin account.")
    updated = await repository.update(oid, {"is_active": is_active})
    if updated is None:
        raise NotFoundError("User not found.")
    return to_user_out(updated)
