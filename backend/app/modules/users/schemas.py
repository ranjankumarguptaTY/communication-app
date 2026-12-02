"""User-facing schemas."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, EmailStr, Field

Role = Literal["learner", "institution_admin", "super_admin"]


class UserOut(BaseModel):
    id: str
    email: EmailStr
    full_name: str
    role: Role
    institution_id: str | None = None
    group_ids: list[str] = []
    is_active: bool = True
    must_change_password: bool = False
    created_at: datetime


class SubscriptionStatus(BaseModel):
    active: bool
    plan_id: str | None = None
    ends_at: datetime | None = None
    source: str | None = None


class MeOut(UserOut):
    subscription: SubscriptionStatus


class UpdateProfileIn(BaseModel):
    full_name: str = Field(min_length=2, max_length=80)


class AdminUserUpdateIn(BaseModel):
    role: Role | None = None
    is_active: bool | None = None


class UserListOut(BaseModel):
    items: list[UserOut]
    total: int
