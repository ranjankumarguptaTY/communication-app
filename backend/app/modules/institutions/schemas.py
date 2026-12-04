"""Institution, group, bulk-onboarding, and analytics schemas."""

from datetime import datetime

from typing import Annotated

from pydantic import BaseModel, EmailStr, Field, StringConstraints

from app.domain.branches import BranchName
from app.domain.courses import CourseKey
from app.domain.students import Branch, Level, PassoutYear

CourseList = Annotated[list[CourseKey], Field(min_length=1, max_length=10)]


class InstitutionOut(BaseModel):
    id: str
    name: str
    contact_email: EmailStr
    seats: int
    created_at: datetime


class CreateInstitutionIn(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    contact_email: EmailStr
    seats: int = Field(ge=1, le=100_000)
    admin_full_name: str = Field(min_length=2, max_length=80)


class CreatedInstitutionOut(BaseModel):
    institution: InstitutionOut
    admin_email: EmailStr
    temporary_password: str


class GroupRuleIn(BaseModel):
    """New students of this branch and/or pass-out year join the batch by themselves."""

    branch: BranchName | None = None
    passout_year: PassoutYear | None = None


class GroupRuleOut(BaseModel):
    branch: str | None = None
    passout_year: int | None = None


class GroupOut(BaseModel):
    id: str
    name: str
    institution_id: str
    member_count: int = 0
    rule: GroupRuleOut | None = None
    created_at: datetime


class CreateGroupIn(BaseModel):
    name: str = Field(min_length=2, max_length=80)
    rule: GroupRuleIn | None = None


class GroupRuleUpdateIn(BaseModel):
    """`rule: null` removes the rule."""

    rule: GroupRuleIn | None = None


class AppliedRuleOut(BaseModel):
    added: int


class BatchChoiceOut(BaseModel):
    id: str
    name: str


class WaitingStudentOut(BaseModel):
    """A new student whose branch and year match more than one batch."""

    id: str
    full_name: str
    email: EmailStr
    branch: str | None = None
    passout_year: int | None = None
    choices: list[BatchChoiceOut]


class GroupMembersIn(BaseModel):
    user_ids: list[str] = Field(min_length=1, max_length=500)


class BulkLearnerIn(BaseModel):
    email: EmailStr
    full_name: str = Field(min_length=2, max_length=80)
    passout_year: PassoutYear | None = None
    branch: Branch | None = None


class BulkOnboardIn(BaseModel):
    learners: list[BulkLearnerIn] = Field(min_length=1, max_length=500)
    group_id: str | None = None
    plan_id: str = Field(default="m12", pattern=r"^m(3|6|12)$")
    courses: CourseList = ["placement"]  # approved at once: staff are enrolling them


class OnboardedLearnerOut(BaseModel):
    email: EmailStr
    status: str  # created | existing | error
    temporary_password: str | None = None
    message: str | None = None


class BulkOnboardOut(BaseModel):
    created: int
    skipped: int
    seats_remaining: int
    learners: list[OnboardedLearnerOut]


class ModuleStatOut(BaseModel):
    module: str
    title: str
    average_accuracy: float
    completed: int


class CohortAnalyticsOut(BaseModel):
    learners: int
    active_learners: int
    average_accuracy: float
    modules_completed: int
    certificates_issued: int
    average_rci: float | None = None
    by_module: list[ModuleStatOut]


class LearnerRowOut(BaseModel):
    id: str
    full_name: str
    email: EmailStr
    group_ids: list[str]
    modules_completed: int
    average_accuracy: float
    rci_score: int | None = None
    courses: list[str] = []  # approved courses
    passout_year: int | None = None
    branch: str | None = None
    level: Level | None = None


class LearnerProfileIn(BaseModel):
    """Staff edit a student's courses, pass-out year, branch, batch (group) or level."""

    courses: CourseList | None = None
    passout_year: PassoutYear | None = None
    branch: Branch | None = None
    level: Level | None = None
    group_ids: Annotated[list[Annotated[str, StringConstraints(pattern=r"^[0-9a-f]{24}$")]], Field(max_length=10)] | None = None


class FacetsOut(BaseModel):
    """Distinct pass-out years and branches in the organisation, for filters and test assignment."""

    passout_years: list[int]
    branches: list[str]

