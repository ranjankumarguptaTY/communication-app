"""Staff (management users) schemas."""

from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, EmailStr, Field, StringConstraints

from app.domain.permissions import GLOBAL_ORG_KEY, ManagementRole

# An organisation id, or "platform" for the application's own team.
OrgTarget = Annotated[str, StringConstraints(pattern=rf"^([0-9a-f]{{24}}|{GLOBAL_ORG_KEY})$")]


class StaffOut(BaseModel):
    id: str
    email: EmailStr
    full_name: str
    role: ManagementRole
    organization_id: str
    organization_name: str
    is_platform: bool
    is_active: bool
    created_at: datetime


class StaffCreateIn(BaseModel):
    email: EmailStr
    full_name: str = Field(min_length=2, max_length=80)
    role: ManagementRole
    # Required when adding staff across organisations; ignored for your own team.
    organization_id: OrgTarget | None = None


class StaffCreatedOut(BaseModel):
    staff: StaffOut
    temporary_password: str


class StaffUpdateIn(BaseModel):
    role: ManagementRole | None = None
    is_active: bool | None = None


class OrgOptionOut(BaseModel):
    id: str
    name: str
    is_platform: bool
