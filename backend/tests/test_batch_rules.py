"""Batch rules: a new student joins the batch their branch and pass-out year point to."""

import asyncio
from typing import Any

import pytest
from bson import ObjectId

from app.core.errors import ValidationAppError
from app.domain import batch_rules
from app.modules.institutions import batch_rules as service
from app.modules.institutions.schemas import GroupRuleIn


def group(name: str, branch: str | None = None, year: int | None = None) -> dict[str, Any]:
    rule = service.rule_doc(GroupRuleIn(branch=branch, passout_year=year)) if branch or year else None
    return {"_id": ObjectId(), "name": name, "rule": rule}


CSE_27_A = group("CSE 2027 - A", "CSE", 2027)
CSE_27_B = group("CSE 2027 - B", "CSE", 2027)
MECH_27 = group("Mechanical 2027", "Mechanical", 2027)
CSE_ANY = group("All CSE", "CSE")
YEAR_26 = group("2026 batch", year=2026)
PLAIN = group("No rule")


def test_one_matching_batch_is_joined() -> None:
    assert batch_rules.place([MECH_27, CSE_ANY, PLAIN], "mechanical", 2027).join == MECH_27["_id"]


def test_the_most_specific_rule_wins() -> None:
    placed = batch_rules.place([CSE_ANY, CSE_27_A, YEAR_26], "CSE", 2027)
    assert placed.join == CSE_27_A["_id"] and placed.choices == []
    assert batch_rules.place([CSE_ANY, CSE_27_A], "CSE", 2028).join == CSE_ANY["_id"]
    assert batch_rules.place([CSE_ANY, YEAR_26], "ECE", 2026).join == YEAR_26["_id"]


def test_two_sections_leave_the_choice_to_staff() -> None:
    placed = batch_rules.place([CSE_27_A, CSE_27_B, CSE_ANY], "CSE", 2027)
    assert placed.join is None and placed.choices == [CSE_27_A["_id"], CSE_27_B["_id"]]


def test_no_match_or_no_rule_means_no_batch() -> None:
    assert batch_rules.place([CSE_27_A, PLAIN], "Aeronautical", 2027) == batch_rules.Placement()
    assert batch_rules.place([CSE_27_A], "CSE", None) == batch_rules.Placement()
    assert batch_rules.place([PLAIN], "CSE", 2027) == batch_rules.Placement()


def test_a_rule_needs_a_branch_or_a_year() -> None:
    with pytest.raises(ValidationAppError):
        service.rule_doc(GroupRuleIn())
    assert service.rule_doc(None) is None
    assert service.rule_doc(GroupRuleIn(branch="  AI  &  ML ")) == {
        "branch": "AI & ML", "branch_key": "ai & ml", "passout_year": None,
    }


def test_place_joins_or_waits(monkeypatch: pytest.MonkeyPatch) -> None:
    joined: list[tuple[list[ObjectId], ObjectId]] = []
    waiting: list[tuple[ObjectId, list[ObjectId]]] = []

    async def add_to_group(ids: list[ObjectId], group_id: ObjectId) -> None:
        joined.append((ids, group_id))

    async def set_batch_choices(user_id: ObjectId, choices: list[ObjectId]) -> None:
        waiting.append((user_id, choices))

    monkeypatch.setattr(service.users_repo, "add_to_group", add_to_group)
    monkeypatch.setattr(service.repository, "set_batch_choices", set_batch_choices)

    org = ObjectId()
    mech = {"_id": ObjectId(), "role": "learner", "institution_id": org, "branch": "Mechanical", "passout_year": 2027}
    cse = {"_id": ObjectId(), "role": "learner", "institution_id": org, "branch": "CSE", "passout_year": 2027}
    staff = {"_id": ObjectId(), "role": "trainer", "institution_id": org}
    groups = [CSE_27_A, CSE_27_B, MECH_27]

    asyncio.run(service.place(mech, groups))
    asyncio.run(service.place(cse, groups))
    asyncio.run(service.place(staff, groups))
    assert joined == [([mech["_id"]], MECH_27["_id"])]
    assert waiting == [(cse["_id"], [CSE_27_A["_id"], CSE_27_B["_id"]])]
