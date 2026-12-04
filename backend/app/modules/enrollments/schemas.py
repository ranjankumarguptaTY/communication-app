"""Enrollment schemas."""

from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, Field, StringConstraints

from app.domain.courses import CourseKey, EnrollmentStatus


class GrantOut(BaseModel):
    feature: str
    limit: int | None = None
    period: str = "week"


class FeatureUsageOut(BaseModel):
    """One feature of the course the student is working in, and how much of its limit is used."""

    feature: str
    limit: int | None
    period: str
    used: int
    remaining: int | None  # None = unlimited


class EnrollmentOut(BaseModel):
    """One of the signed-in student's courses."""

    course: str
    course_title: str
    status: EnrollmentStatus
    features: list[GrantOut]  # what the course opens once approved, with any limits
    requested_at: datetime | None = None
    decided_at: datetime | None = None
    note: str = ""


class StaffEnrollmentOut(BaseModel):
    """A course request on the approval screen."""

    id: str
    user_id: str
    full_name: str
    email: str
    passout_year: int | None = None
    branch: str | None = None
    course: str
    course_title: str
    status: EnrollmentStatus
    requested_at: datetime | None = None
    decided_at: datetime | None = None
    note: str = ""


class RequestCoursesIn(BaseModel):
    courses: Annotated[list[CourseKey], Field(min_length=1, max_length=10)]


class DecideIn(BaseModel):
    ids: Annotated[list[Annotated[str, StringConstraints(pattern=r"^[0-9a-f]{24}$")]], Field(min_length=1, max_length=100)]
    status: Literal["approved", "rejected"]
    note: str = Field(default="", max_length=300)


class DecideOut(BaseModel):
    updated: int
