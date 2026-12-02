"""Profile and super-admin user management endpoints."""

from typing import Annotated

from fastapi import APIRouter, Query

from app.api.deps import CurrentUser, SuperAdmin
from app.modules.users import service
from app.modules.users.schemas import (
    AdminUserUpdateIn,
    Role,
    UpdateProfileIn,
    UserListOut,
    UserOut,
)

router = APIRouter(prefix="/users", tags=["users"])


@router.patch("/me", response_model=UserOut)
async def update_me(body: UpdateProfileIn, user: CurrentUser) -> UserOut:
    return await service.update_profile(user, body.full_name)


@router.get("", response_model=UserListOut)
async def list_users(
    _: SuperAdmin,
    search: Annotated[str | None, Query(max_length=80)] = None,
    role: Role | None = None,
    page: Annotated[int, Query(ge=1)] = 1,
    size: Annotated[int, Query(ge=1, le=100)] = 20,
) -> UserListOut:
    return await service.list_users(search, role, page, size)


@router.patch("/{user_id}", response_model=UserOut)
async def update_user(user_id: str, body: AdminUserUpdateIn, actor: SuperAdmin) -> UserOut:
    return await service.admin_update(actor, user_id, body)
