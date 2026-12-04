"""Analytics: who a test counts as assigned to, roll-ups, filters, and the rows written on submit."""

from datetime import UTC, datetime
from typing import Any

import pytest
from bson import ObjectId

from app.core.errors import ValidationAppError
from app.core.pagination import PageParams
from app.modules.analytics import performance as perf
from app.modules.analytics import service, tree

G1, G2 = ObjectId(), ObjectId()


def student(**kw: Any) -> dict[str, Any]:
    return {"_id": ObjectId(), "full_name": "S", "group_ids": [], "passout_year": None, "branch": None, "level": "beginner", **kw}


def make_test(assign: dict[str, Any]) -> dict[str, Any]:
    return {"_id": ObjectId(), "assign": {"all_students": False, "group_ids": [], "passout_years": [], "branches": [], **assign}}


@pytest.mark.parametrize(
    ("who", "assign", "expected"),
    [
        (student(), {"all_students": True}, True),
        (student(group_ids=[G1]), {"group_ids": [G1]}, True),
        (student(group_ids=[G2]), {"group_ids": [G1]}, False),
        (student(passout_year=2026), {"passout_years": [2026]}, True),
        (student(passout_year=None), {"passout_years": [2026]}, False),
        (student(branch="CSE"), {"branches": ["CSE"]}, True),
        (student(branch=None), {"branches": ["CSE"]}, False),
        (student(), {}, False),
    ],
)
def test_assignment_rule(who: dict[str, Any], assign: dict[str, Any], expected: bool) -> None:
    assert perf.is_assigned(who, make_test(assign)) is expected


def test_filters_pick_the_next_level_and_never_take_raw_values() -> None:
    assert perf.Filters().level == "year"
    assert perf.Filters("2026").level == "branch"
    assert perf.Filters("2026", "CSE").level == "batch"
    assert perf.Filters("2026", "CSE", "none").level == "student"
    q = perf.Filters("none", "CSE", str(G1)).query()
    assert q == {"passout_year": None, "branch": "CSE", "group_ids": G1}
    assert perf.Filters("2026", "none", "none").query() == {"passout_year": 2026, "branch": None, "group_ids": {"$size": 0}}


def test_rollup_average_completion_and_levels() -> None:
    t1, t2 = make_test({"all_students": True}), make_test({"branches": ["CSE"]})
    a, b, c = student(branch="CSE"), student(branch="ECE", level="advanced"), student(branch="CSE")
    stats = perf._Stats()
    stats.add(a, [t1, t2], {"tests": [t1["_id"], t2["_id"]], "total": 150.0, "count": 2})
    stats.add(b, [t1, t2], {"tests": [t1["_id"]], "total": 90.0, "count": 1})
    stats.add(c, [t1, t2], None)
    out = stats.out("k", "K")
    assert out.students == 3 and out.attempted == 2 and out.tests_taken == 3
    assert out.average == 80.0  # (75 + 75 + 90) / 3
    assert out.completion == 60.0  # 3 done of 5 assigned (a: 2, b: 1, c: 2)
    assert out.levels.beginner == 2 and out.levels.advanced == 1


def test_no_assigned_tests_means_no_completion_figure() -> None:
    stats = perf._Stats()
    stats.add(student(), [], None)
    assert stats.out("k", "K").completion is None and stats.out("k", "K").average is None


def _attempt() -> dict[str, Any]:
    q = {"question_title": "Article", "type": "MCQ", "component": "grammar", "module": "articles", "area": None, "topic": None,
         "solution": {"answer_explanation": "Honest starts with a vowel sound."}}
    return {
        "_id": ObjectId(), "user_id": ObjectId(), "test_id": ObjectId(), "title": "T1", "kind": "assigned",
        "submitted_at": datetime.now(UTC),
        "items": [
            {"question_id": ObjectId(), "snapshot": q, "result": {"score": 0, "max_score": 2, "verdict": "wrong", "reason": "Not right.", "scored_by": "rules"}},
            {"question_id": ObjectId(), "snapshot": q, "result": {"score": 2, "max_score": 2, "verdict": "correct", "reason": "Right.", "scored_by": "rules"}},
            {"question_id": ObjectId(), "snapshot": q, "result": None},  # never graded: skipped
        ],
    }


def test_rows_written_on_submit_carry_the_catalogue_path_and_the_why() -> None:
    org = ObjectId()
    rows = service.rows_for(_attempt(), org)
    assert len(rows) == 2 and all(r["org_id"] == org for r in rows)
    assert rows[0]["component"] == "grammar" and rows[0]["module"] == "articles" and rows[0]["index"] == 0
    assert rows[0]["reason"] == "Not right. Honest starts with a vowel sound."
    assert rows[1]["reason"] == "Right."  # nothing added to a correct answer


def test_tree_path_parses_ids_and_none() -> None:
    tid = str(ObjectId())
    assert tree.Path(test_id=tid, component="grammar", area="none").query() == {
        "test_id": ObjectId(tid), "component": "grammar", "area": None,
    }


def test_questions_need_a_test() -> None:
    import asyncio

    with pytest.raises(ValidationAppError):
        asyncio.run(tree.tree({}, "question", tree.Path(), PageParams(), single_student=True))


def test_staff_scope_is_assigned_tests_of_the_organisation() -> None:
    org = ObjectId()
    assert tree.staff_scope(org, None, "tests") == {"org_id": org, "pillar": "tests", "kind": "assigned"}
    assert tree.staff_scope(org, [G1], "tests")["user_id"] == {"$in": [G1]}


def test_other_pillars_are_not_limited_to_assigned_tests() -> None:
    org = ObjectId()
    assert tree.staff_scope(org, None, "practice") == {"org_id": org, "pillar": "practice"}
    assert tree.student_scope({"_id": G1}, "ielts") == {"user_id": G1, "pillar": "ielts"}


def test_rows_from_tests_carry_their_pillar() -> None:
    from app.modules.analytics.pillars import discussion_row, verdict_for

    assert verdict_for(75) == "correct" and verdict_for(50) == "partly" and verdict_for(10) == "wrong"
    row = discussion_row({"_id": G1, "topic": "AI at work"}, {"_id": G1, "institution_id": ObjectId()}, 64, "Good points.", None)
    assert row["pillar"] == "interview" and row["verdict"] == "partly" and row["max_score"] == 100.0


def test_weak_spot_test_scope() -> None:
    """A test taken from analytics narrows one module to an area or a topic, nothing looser."""
    from pydantic import ValidationError

    from app.modules.tests.schemas import SelfTestIn

    ok = SelfTestIn(modules=["articles"], area="a_or_an", topic="vowel_sound")
    assert ok.area == "a_or_an" and ok.topic == "vowel_sound"
    for bad in (
        {"modules": ["articles", "tenses"], "area": "a_or_an"},  # which module?
        {"components": ["grammar"], "modules": ["articles"], "area": "a_or_an"},
        {"modules": ["articles"], "topic": "vowel_sound"},  # topic without its area
    ):
        with pytest.raises(ValidationError):
            SelfTestIn.model_validate(bad)
