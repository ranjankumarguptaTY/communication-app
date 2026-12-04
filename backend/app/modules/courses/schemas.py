"""Course schemas."""

from typing import Annotated

from pydantic import BaseModel, Field

from app.domain.courses import CourseKey, Feature, Period


class FeatureGrantModel(BaseModel):
    """A feature the course gives; `limit` uses per `period` (None = unlimited)."""

    feature: Feature
    limit: Annotated[int, Field(ge=1, le=100_000)] | None = None
    period: Period = "week"


class CourseOut(BaseModel):
    key: str
    title: str
    description: str
    features: list[FeatureGrantModel]
    question_pools: list[str]
    open_for_registration: bool
    active: bool
    order: int


class OpenCourseOut(BaseModel):
    """What the public registration form shows."""

    key: str
    title: str
    description: str


class FeatureInfoOut(BaseModel):
    key: str
    label: str
    description: str
    unit: str | None  # what a limit counts; None = cannot be limited


Grants = Annotated[list[FeatureGrantModel], Field(min_length=1, max_length=20)]


class CourseIn(BaseModel):
    key: CourseKey
    title: str = Field(min_length=2, max_length=60)
    description: str = Field(default="", max_length=300)
    features: Grants
    question_pools: Annotated[list[CourseKey], Field(min_length=1, max_length=10)]
    open_for_registration: bool = True
    active: bool = True
    order: int = Field(default=0, ge=0, le=999)


class CourseUpdateIn(BaseModel):
    title: str | None = Field(default=None, min_length=2, max_length=60)
    description: str | None = Field(default=None, max_length=300)
    features: Grants | None = None
    question_pools: Annotated[list[CourseKey], Field(min_length=1, max_length=10)] | None = None
    open_for_registration: bool | None = None
    active: bool | None = None
    order: int | None = Field(default=None, ge=0, le=999)


class CoursesOut(BaseModel):
    courses: list[CourseOut]
    features: list[FeatureInfoOut]
