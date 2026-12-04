"""Profile and platform-wide account endpoints."""

from typing import Annotated, Any

from fastapi import APIRouter, Depends

from app.api.deps import CurrentUser, require
from app.core.pagination import Page, Pagination, SearchQuery
from app.domain.permissions import Role
from app.modules.users import service
from app.modules.users.schemas import AdminUserUpdateIn, ProfileOut, UpdateProfileIn, UserOut

router = APIRouter(prefix="/users", tags=["users"])

AccountsRead = Annotated[dict[str, Any], Depends(require("accounts", "read"))]
AccountsFull = Annotated[dict[str, Any], Depends(require("accounts", "full"))]


@router.get("/me/profile", response_model=ProfileOut)
async def my_profile(user: CurrentUser) -> ProfileOut:
    return await service.profile(user)


@router.patch("/me", response_model=UserOut)
async def update_me(body: UpdateProfileIn, user: CurrentUser) -> UserOut:
    return await service.update_profile(user, body.full_name)


@router.get("", response_model=Page[UserOut])
async def list_users(
    _: AccountsRead, page: Pagination, search: SearchQuery = None, role: Role | None = None
) -> Page[UserOut]:
    return await service.list_users(search, role, page)


@router.patch("/{user_id}", response_model=UserOut)
async def update_user(user_id: str, body: AdminUserUpdateIn, actor: AccountsFull) -> UserOut:
    return await service.set_active(actor, user_id, body.is_active)
