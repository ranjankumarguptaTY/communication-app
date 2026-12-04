"""User-facing schemas."""

from datetime import datetime
from pydantic import BaseModel, EmailStr, Field

from app.domain.permissions import Level, Role
from app.modules.enrollments.schemas import EnrollmentOut
from app.domain.students import Level as StudentLevel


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
    # learners only
    passout_year: int | None = None
    branch: str | None = None
    level: StudentLevel | None = None


class SubscriptionStatus(BaseModel):
    active: bool
    plan_id: str | None = None
    ends_at: datetime | None = None
    source: str | None = None


class OrganizationRef(BaseModel):
    id: str
    name: str
    is_platform: bool


class MeOut(UserOut):
    subscription: SubscriptionStatus
    organization: OrganizationRef | None = None
    # Effective level per feature; drives what the UI shows. The API enforces it independently.
    permissions: dict[str, Level]
    # Students: every course they asked for, with its status. Empty for staff.
    enrollments: list[EnrollmentOut] = []


class LevelChangeOut(BaseModel):
    level: StudentLevel
    at: datetime
    source: str = ""  # start | test | staff


class ProfileOut(BaseModel):
    """Extra details for the signed-in user's profile screen."""

    batches: list[str] = []
    level_history: list[LevelChangeOut] = []  # newest first


class UpdateProfileIn(BaseModel):
    full_name: str = Field(min_length=2, max_length=80)


class AdminUserUpdateIn(BaseModel):
    """Suspend or restore an account. Roles are managed through staff, not here."""

    is_active: bool
