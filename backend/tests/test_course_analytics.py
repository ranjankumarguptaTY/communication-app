"""Admin analytics by course: every result carries its course; performance groups and filters by it."""

from datetime import datetime
from typing import Any

import pytest
from bson import ObjectId

from app.core.pagination import PageParams
from app.modules.analytics import performance as perf
from app.modules.analytics import service

ORG = ObjectId()
CSE = {"_id": ObjectId(), "full_name": "Asha", "group_ids": [], "passout_year": 2026, "branch": "CSE", "level": "beginner"}
ECE = {"_id": ObjectId(), "full_name": "Ravi", "group_ids": [], "passout_year": 2027, "branch": "ECE", "level": "advanced"}
TEST = {"_id": ObjectId(), "assign": {"all_students": True}}


class FakeRepo:
    """Two students; only CSE is enrolled in `ielts`; results differ by course."""

    def __init__(self) -> None:
        self.courses_seen: list[str | None] = []

    async def cohort(self, org_id: ObjectId, query: dict[str, Any]) -> list[dict[str, Any]]:
        students = [CSE, ECE]
        if "_id" in query:
            students = [s for s in students if s["_id"] == query["_id"]]
        return students

    async def course_student_ids(self, org_id: ObjectId, course: str) -> list[ObjectId]:
        return [CSE["_id"]] if course == "ielts" else [CSE["_id"], ECE["_id"]]

    async def open_assigned_tests(self, org_id: ObjectId, now: datetime, course: str | None = None) -> list[dict[str, Any]]:
        self.courses_seen.append(course)
        return [TEST]

    async def assigned_attempts(self, ids: list[ObjectId], course: str | None = None) -> dict[ObjectId, dict[str, Any]]:
        total = 40.0 if course == "ielts" else 80.0
        return {i: {"tests": [TEST["_id"]], "total": total, "count": 1} for i in ids}

    async def pillar_scores(self, ids: list[ObjectId], course: str | None = None) -> dict[ObjectId, dict[str, float]]:
        return {}

    async def group_names(self, org_id: ObjectId) -> dict[ObjectId, str]:
        return {}

    async def student_courses(self, user_id: ObjectId) -> list[str]:
        return ["placement", "ielts"]


@pytest.fixture
def repo(monkeypatch: pytest.MonkeyPatch) -> FakeRepo:
    fake = FakeRepo()
    for name in ("cohort", "course_student_ids", "open_assigned_tests", "assigned_attempts", "pillar_scores", "group_names", "student_courses"):
        monkeypatch.setattr(perf.repository, name, getattr(fake, name))

    async def no_bands(ids: list[ObjectId], course: str | None = None) -> dict[ObjectId, dict[str, float]]:
        return {}

    class Course:
        def __init__(self, title: str) -> None:
            self.title = title

    async def courses() -> dict[str, Course]:
        return {"placement": Course("Placement"), "ielts": Course("IELTS")}

    monkeypatch.setattr(perf.ielts_repo, "bands_for_users", no_bands)
    monkeypatch.setattr(perf.courses_registry, "courses", courses)
    return fake


def test_group_by_wins_over_the_path_and_user_filter_is_an_id() -> None:
    assert perf.Filters(group_by="branch").level == "branch"
    assert perf.Filters("2026", group_by="student").level == "student"
    assert perf.Filters(user_id=str(CSE["_id"])).query() == {"_id": CSE["_id"]}


async def test_overall_groups_by_branch(repo: FakeRepo) -> None:
    out = await perf.performance(ORG, perf.Filters(group_by="branch"), PageParams(page=1, size=20))
    assert out.level == "branch" and [n.key for n in out.nodes] == ["CSE", "ECE"]
    assert out.scope.students == 2 and out.scope.average == 80.0
    assert repo.courses_seen == [None]  # all courses


async def test_course_filter_keeps_its_students_and_its_results(repo: FakeRepo) -> None:
    out = await perf.performance(ORG, perf.Filters(course="ielts", group_by="student"), PageParams(page=1, size=20))
    assert [n.label for n in out.nodes] == ["Asha"]  # Ravi is not enrolled in IELTS
    assert out.scope.average == 40.0 and repo.courses_seen == ["ielts"]


async def test_one_student_course_by_course(repo: FakeRepo) -> None:
    out = await perf.student_courses(ORG, str(CSE["_id"]))
    assert out.overall.label == "All courses" and out.overall.average == 80.0
    assert [(c.key, c.label, c.average) for c in out.courses] == [("placement", "Placement", 80.0), ("ielts", "IELTS", 40.0)]


async def test_unknown_student_is_not_found(repo: FakeRepo) -> None:
    with pytest.raises(Exception, match="Student not found"):
        await perf.student_courses(ORG, str(ObjectId()))


def test_test_result_rows_carry_their_course() -> None:
    attempt = {
        "_id": ObjectId(), "user_id": ObjectId(), "test_id": ObjectId(), "course": "placement",
        "items": [{"question_id": ObjectId(), "snapshot": {"component": "grammar"}, "result": {"score": 1, "max_score": 1}}],
    }
    rows = service.rows_for(attempt, ORG)
    assert rows and all(r["course"] == "placement" for r in rows)
