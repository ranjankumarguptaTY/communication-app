"""Courses and enrollments: what a student signed up for, and what that opens.

Courses are data (the `courses` collection, managed by admins). What a course can
open is a fixed list of FEATURES, because each feature is a set of screens in the
app (and a menu item for the student). An admin picks, per course, which features
it gives and - optionally - a usage limit for each (e.g. 20 IELTS reading answers
a week for Placement students). A student asks for one or more courses when
registering; each request is an enrollment that the student's organisation
approves before the course opens.
"""

from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Annotated, Literal

from pydantic import StringConstraints

COURSE_KEY_PATTERN = r"^[a-z][a-z0-9_]{1,29}$"
CourseKey = Annotated[str, StringConstraints(pattern=COURSE_KEY_PATTERN)]

Feature = Literal[
    "practice", "tests", "hr_interview", "group_discussion", "certificate",
    "ielts_listening", "ielts_reading", "ielts_writing", "ielts_speaking",
]
Period = Literal["day", "week", "month", "total"]
PERIODS: tuple[Period, ...] = ("day", "week", "month", "total")


@dataclass(frozen=True, slots=True)
class FeatureDef:
    key: str
    label: str
    description: str
    # What a limit counts ("answers", "tests"...), or None when the feature cannot be limited.
    unit: str | None


FEATURES: tuple[FeatureDef, ...] = (
    FeatureDef("practice", "Communication practice", "LSRW and grammar practice, one question at a time.", "answers"),
    FeatureDef("tests", "Tests", "Assigned tests, module tests and the student's own practice tests "
               "(a limit counts module and own tests only).", "tests"),
    FeatureDef("hr_interview", "AI HR interview", "Mock HR rounds for any role, with an optional resume and JD.", "interviews"),
    FeatureDef("group_discussion", "AI group discussion", "Discussions with three AI participants and a moderator.", "discussions"),
    FeatureDef("certificate", "RCI certificate", "The communication index and its verifiable certificate.", None),
    FeatureDef("ielts_listening", "IELTS listening", "IELTS listening practice with an estimated band.", "answers"),
    FeatureDef("ielts_reading", "IELTS reading", "IELTS academic reading practice with an estimated band.", "answers"),
    FeatureDef("ielts_writing", "IELTS writing", "IELTS Task 1 and Task 2 writing with an estimated band.", "answers"),
    FeatureDef("ielts_speaking", "IELTS speaking", "IELTS speaking parts 1-3 with an estimated band.", "answers"),
)
FEATURES_BY_KEY: dict[str, FeatureDef] = {f.key: f for f in FEATURES}
FEATURE_KEYS: tuple[str, ...] = tuple(f.key for f in FEATURES)

# Courses saved before features existed listed "areas"; each area becomes these features.
LEGACY_AREAS: dict[str, tuple[str, ...]] = {
    "communication_practice": ("practice", "tests", "certificate"),
    "interview_prep": ("hr_interview", "group_discussion"),
    "ielts_listening_reading": ("ielts_listening", "ielts_reading"),
    "ielts_writing_speaking": ("ielts_writing", "ielts_speaking"),
}

EnrollmentStatus = Literal["pending", "approved", "rejected"]
ENROLLMENT_STATUSES: tuple[EnrollmentStatus, ...] = ("pending", "approved", "rejected")


@dataclass(frozen=True, slots=True)
class FeatureGrant:
    """One feature a course gives, with an optional limit per period."""

    feature: str
    limit: int | None = None  # None = unlimited
    period: Period = "week"


@dataclass(frozen=True, slots=True)
class CourseDef:
    key: str
    title: str
    description: str
    features: tuple[FeatureGrant, ...]
    # Question pools the course draws from: the `applications` a question must carry.
    question_pools: tuple[str, ...]
    open_for_registration: bool = True
    active: bool = True
    order: int = 0

    def grant(self, feature: str) -> FeatureGrant | None:
        return next((g for g in self.features if g.feature == feature), None)

    @property
    def feature_keys(self) -> tuple[str, ...]:
        return tuple(g.feature for g in self.features)


def period_start(period: Period, now: datetime) -> datetime | None:
    """When the current period began (UTC): today, this Monday, the 1st; None for all time."""
    midnight = now.replace(hour=0, minute=0, second=0, microsecond=0)
    if period == "day":
        return midnight
    if period == "week":
        return midnight - timedelta(days=midnight.weekday())
    if period == "month":
        return midnight.replace(day=1)
    return None


def _grants(*keys: str, limits: dict[str, tuple[int, Period]] | None = None) -> tuple[FeatureGrant, ...]:
    limits = limits or {}
    return tuple(FeatureGrant(k, *limits[k]) if k in limits else FeatureGrant(k) for k in keys)


# Seeded on first start; afterwards admins edit them (requirement A1/A2).
DEFAULT_COURSES: tuple[CourseDef, ...] = (
    CourseDef(
        key="placement",
        title="Placement",
        description="Communication practice and interview prep, with IELTS listening and reading.",
        features=_grants(
            "practice", "tests", "hr_interview", "group_discussion", "certificate", "ielts_listening", "ielts_reading",
            limits={"ielts_listening": (20, "week"), "ielts_reading": (20, "week")},
        ),
        question_pools=("placement",),
        order=1,
    ),
    CourseDef(
        key="ielts",
        title="IELTS",
        description="Everything in Placement, plus full IELTS test prep with band scores.",
        features=_grants(*FEATURE_KEYS),
        question_pools=("placement", "ielts"),
        order=2,
    ),
)
