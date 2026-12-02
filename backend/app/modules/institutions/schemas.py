"""Institution, group, bulk-onboarding, mock and analytics schemas."""

from datetime import datetime

from pydantic import BaseModel, EmailStr, Field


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


class GroupOut(BaseModel):
    id: str
    name: str
    institution_id: str
    member_count: int = 0
    created_at: datetime


class CreateGroupIn(BaseModel):
    name: str = Field(min_length=2, max_length=80)


class GroupMembersIn(BaseModel):
    user_ids: list[str] = Field(min_length=1, max_length=500)


class BulkLearnerIn(BaseModel):
    email: EmailStr
    full_name: str = Field(min_length=2, max_length=80)


class BulkOnboardIn(BaseModel):
    learners: list[BulkLearnerIn] = Field(min_length=1, max_length=500)
    group_id: str | None = None
    plan_id: str = Field(default="m12", pattern=r"^m(3|6|12)$")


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


class MockSectionIn(BaseModel):
    module: str = Field(max_length=40)
    count: int = Field(ge=1, le=10)


class CreateMockIn(BaseModel):
    title: str = Field(min_length=2, max_length=120)
    minutes: int = Field(ge=5, le=240)
    sections: list[MockSectionIn] = Field(min_length=1, max_length=11)
    group_ids: list[str] = Field(default_factory=list, max_length=50)
    emails: list[EmailStr] = Field(default_factory=list, max_length=500)


class MockOut(BaseModel):
    id: str
    title: str
    minutes: int
    sections: list[MockSectionIn]
    group_ids: list[str]
    emails: list[EmailStr]
    item_count: int
    attempt_count: int = 0
    created_at: datetime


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
    average_aps: float | None = None
    by_module: list[ModuleStatOut]


class LearnerRowOut(BaseModel):
    id: str
    full_name: str
    email: EmailStr
    group_ids: list[str]
    modules_completed: int
    average_accuracy: float
    aps_score: int | None = None


class LearnerReportOut(BaseModel):
    items: list[LearnerRowOut]
    total: int
