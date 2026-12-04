"""Usage limits on course features: e.g. 20 IELTS reading answers a week for Placement.

A limit counts what the student did in the current period (today, this week from
Monday, this month, or all time, in UTC), across all their courses: the course
they are working in decides the limit. Staff are never limited.
"""

from collections.abc import Awaitable, Callable
from datetime import datetime
from typing import Any

from bson import ObjectId

from app.core.errors import ForbiddenError
from app.db.utils import utcnow
from app.domain.courses import FEATURES_BY_KEY, period_start
from app.modules.discussions import repository as discussions_repo
from app.modules.enrollments.schemas import FeatureUsageOut
from app.modules.enrollments.service import CourseContext, require_feature
from app.modules.ielts import repository as ielts_repo
from app.modules.interview import repository as interview_repo
from app.modules.practice import repository as practice_repo
from app.modules.tests import repository as tests_repo

Counter = Callable[[ObjectId, datetime | None], Awaitable[int]]


def _ielts(section: str) -> Counter:
    return lambda user_id, since: ielts_repo.count_since(user_id, section, since)


COUNTERS: dict[str, Counter] = {
    "practice": practice_repo.count_answers_since,
    "tests": tests_repo.count_own_attempts_since,
    "hr_interview": interview_repo.count_since,
    "group_discussion": discussions_repo.count_since,
    "ielts_listening": _ielts("listening"),
    "ielts_reading": _ielts("reading"),
    "ielts_writing": _ielts("writing"),
    "ielts_speaking": _ielts("speaking"),
}
PERIOD_TEXT = {"day": "today", "week": "this week", "month": "this month", "total": "in this course"}


class LimitReachedError(ForbiddenError):
    code = "limit_reached"


async def used(feature: str, user_id: ObjectId, period: str, now: datetime | None = None) -> int:
    counter = COUNTERS.get(feature)
    if counter is None:
        return 0
    return await counter(user_id, period_start(period, now or utcnow()))  # type: ignore[arg-type]


async def check(user: dict[str, Any], course: CourseContext, feature: str) -> None:
    """The student may use `feature` once more: their course has it and the limit is not reached."""
    require_feature(course, feature)
    grant = course.features[feature]
    if course.course is None or grant.limit is None:
        return
    count = await used(feature, user["_id"], grant.period)
    if count >= grant.limit:
        info = FEATURES_BY_KEY[feature]
        raise LimitReachedError(
            f"You have used all {grant.limit} {info.label} {info.unit} {PERIOD_TEXT[grant.period]} "
            f"in your {course.course.title} course."
        )


async def usage(user: dict[str, Any], course: CourseContext) -> list[FeatureUsageOut]:
    """Every feature of the course the student is working in, with what is left of each limit."""
    out = []
    for grant in course.features.values():
        count = await used(grant.feature, user["_id"], grant.period) if grant.limit is not None else 0
        out.append(
            FeatureUsageOut(
                feature=grant.feature, limit=grant.limit, period=grant.period, used=count,
                remaining=None if grant.limit is None else max(0, grant.limit - count),
            )
        )
    return out
