"""The course check every student request goes through, and course-key validation."""

import pytest
from pydantic import ValidationError

from app.core.errors import ForbiddenError
from app.domain.courses import DEFAULT_COURSES, CourseDef
from app.modules.auth.schemas import RegisterIn
from app.modules.enrollments.schemas import DecideIn
from app.modules.enrollments.service import CourseChoiceError, CoursePendingError, pick

COURSES: dict[str, CourseDef] = {c.key: c for c in DEFAULT_COURSES}


def _e(course: str, status: str) -> dict[str, str]:
    return {"course": course, "status": status}


def test_single_approved_course_needs_no_header() -> None:
    assert pick([_e("placement", "approved")], COURSES, None).key == "placement"


def test_several_approved_courses_need_a_choice() -> None:
    both = [_e("placement", "approved"), _e("ielts", "approved")]
    with pytest.raises(CourseChoiceError):
        pick(both, COURSES, None)
    assert pick(both, COURSES, "ielts").key == "ielts"


def test_pending_course_is_refused_with_its_own_code() -> None:
    with pytest.raises(CoursePendingError):
        pick([_e("ielts", "pending")], COURSES, None)
    with pytest.raises(CoursePendingError):
        pick([_e("placement", "approved"), _e("ielts", "pending")], COURSES, "ielts")


def test_rejected_or_unknown_course_is_forbidden() -> None:
    with pytest.raises(ForbiddenError):
        pick([_e("ielts", "rejected")], COURSES, "ielts")
    with pytest.raises(ForbiddenError):
        pick([_e("placement", "approved")], COURSES, "ielts")  # not enrolled
    with pytest.raises(ForbiddenError):
        pick([], COURSES, None)


def test_inactive_course_no_longer_opens() -> None:
    closed = {
        **COURSES,
        "ielts": CourseDef(key="ielts", title="IELTS", description="", features=(), question_pools=(), active=False),
    }
    with pytest.raises(ForbiddenError):
        pick([_e("ielts", "approved")], closed, "ielts")


def test_registration_requires_courses_year_and_branch() -> None:
    base = {"full_name": "Asha Rao", "email": "asha@example.com", "password": "Str0ng-pass-word"}
    with pytest.raises(ValidationError):
        RegisterIn.model_validate(base)
    with pytest.raises(ValidationError):  # operator-looking keys never pass the pattern
        RegisterIn.model_validate({**base, "courses": ["$ne"], "passout_year": 2026, "branch": "CSE"})
    ok = RegisterIn.model_validate({**base, "courses": ["placement", "ielts"], "passout_year": 2026, "branch": " CSE "})
    assert ok.branch == "CSE"


def test_decide_accepts_only_object_ids_and_final_statuses() -> None:
    with pytest.raises(ValidationError):
        DecideIn.model_validate({"ids": ["not-an-id"], "status": "approved"})
    with pytest.raises(ValidationError):
        DecideIn.model_validate({"ids": ["a" * 24], "status": "pending"})
    assert DecideIn.model_validate({"ids": ["a" * 24], "status": "rejected"}).note == ""


# ---------- course features and limits ----------

import asyncio  # noqa: E402
from datetime import UTC, datetime  # noqa: E402

from app.domain.courses import FeatureGrant, period_start  # noqa: E402
from app.modules.courses.registry import grants_from  # noqa: E402
from app.modules.courses.schemas import FeatureGrantModel  # noqa: E402
from app.modules.courses.service import _grants  # noqa: E402
from app.modules.enrollments import limits  # noqa: E402
from app.modules.enrollments.service import CourseContext, require_feature  # noqa: E402


def test_courses_saved_with_areas_get_features() -> None:
    grants = grants_from({"areas": ["communication_practice", "ielts_listening_reading"]})
    assert [g.feature for g in grants] == ["practice", "tests", "certificate", "ielts_listening", "ielts_reading"]
    assert all(g.limit is None for g in grants)
    stored = grants_from({"features": [{"feature": "ielts_reading", "limit": 5, "period": "day"}, {"feature": "nope"}]})
    assert stored == (FeatureGrant("ielts_reading", 5, "day"),)


def test_period_starts() -> None:
    now = datetime(2026, 12, 4, 15, 30, tzinfo=UTC)  # a Friday
    assert period_start("day", now) == datetime(2026, 12, 4, tzinfo=UTC)
    assert period_start("week", now) == datetime(2026, 11, 30, tzinfo=UTC)
    assert period_start("month", now) == datetime(2026, 12, 1, tzinfo=UTC)
    assert period_start("total", now) is None


def test_grants_reject_duplicates_and_drop_limits_that_cannot_apply() -> None:
    with pytest.raises(Exception):
        _grants([FeatureGrantModel(feature="practice"), FeatureGrantModel(feature="practice")])
    (grant,) = _grants([FeatureGrantModel(feature="certificate", limit=3)])
    assert grant.limit is None


def _ctx(*grants: FeatureGrant) -> CourseContext:
    return CourseContext(course=COURSES["placement"], pools=("placement",), features={g.feature: g for g in grants})


def test_feature_outside_the_course_is_forbidden() -> None:
    with pytest.raises(ForbiddenError):
        require_feature(_ctx(FeatureGrant("practice")), "ielts_writing")


def test_limit_is_enforced(monkeypatch: pytest.MonkeyPatch) -> None:
    async def counted(user_id: object, since: object) -> int:
        return 20

    monkeypatch.setitem(limits.COUNTERS, "ielts_reading", counted)
    user = {"_id": "u1"}
    with pytest.raises(limits.LimitReachedError, match="all 20 IELTS reading answers this week"):
        asyncio.run(limits.check(user, _ctx(FeatureGrant("ielts_reading", 20, "week")), "ielts_reading"))
    asyncio.run(limits.check(user, _ctx(FeatureGrant("ielts_reading", 21, "week")), "ielts_reading"))
    asyncio.run(limits.check(user, _ctx(FeatureGrant("ielts_reading")), "ielts_reading"))  # unlimited
