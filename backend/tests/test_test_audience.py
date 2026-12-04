"""Who a staff test reaches: the platform's tests go to every organisation, an organisation's to its own."""

import asyncio
from typing import Any

import pytest
from bson import ObjectId

from app.core.errors import ValidationAppError
from app.modules.tests import audience
from app.modules.tests.attempts import _visible_query
from app.modules.tests.schemas import Assignment

PLATFORM, ACME, NORTH = ObjectId(), ObjectId(), ObjectId()
ACME_BATCH = {"_id": ObjectId(), "name": "Batch A", "institution_id": ACME}
NORTH_BATCH = {"_id": ObjectId(), "name": "Batch A", "institution_id": NORTH}


@pytest.fixture(autouse=True)
def orgs(monkeypatch: pytest.MonkeyPatch) -> None:
    async def global_org_id() -> ObjectId:
        return PLATFORM

    async def get_group(group_id: ObjectId, institution_id: ObjectId | None) -> dict[str, Any] | None:
        found = next((g for g in (ACME_BATCH, NORTH_BATCH) if g["_id"] == group_id), None)
        return found if found and (institution_id is None or found["institution_id"] == institution_id) else None

    async def groups_for_picker(institution_id: ObjectId | None, limit: int = 100) -> list[dict[str, Any]]:
        return [g for g in (ACME_BATCH, NORTH_BATCH) if institution_id is None or g["institution_id"] == institution_id]

    async def learner_facets(institution_id: ObjectId | None) -> tuple[list[int], list[str]]:
        return ([2026, 2027], ["CSE", "ECE"]) if institution_id is None else ([2026], ["CSE"])

    async def names_for(ids: list[ObjectId]) -> dict[ObjectId, str]:
        return {i: {ACME: "Acme College", NORTH: "Northview"}.get(i, "?") for i in ids}

    monkeypatch.setattr(audience.access, "global_org_id", global_org_id)
    for name, fn in (("get_group", get_group), ("groups_for_picker", groups_for_picker),
                     ("learner_facets", learner_facets), ("names_for", names_for)):
        monkeypatch.setattr(audience.orgs_repo, name, fn)


def test_platform_tests_reach_everyone_organisation_tests_stay_home() -> None:
    assert asyncio.run(audience.audience_for(PLATFORM)) == "all"
    assert asyncio.run(audience.audience_for(ACME)) == "organization"


def test_a_student_sees_their_organisations_tests_and_platform_tests() -> None:
    q = _visible_query({"institution_id": ACME, "branch": "CSE", "group_ids": [ACME_BATCH["_id"]]}, "placement")
    assert q is not None and q["kind"] == "assigned" and q["status"] == "published"
    reach, who, course = q["$and"]
    assert reach == {"$or": [{"organization_id": ACME}, {"audience": "all"}]}
    assert {"assign.branches": "CSE"} in who["$or"] and {"assign.group_ids": {"$in": [ACME_BATCH["_id"]]}} in who["$or"]
    assert {"course": "placement"} in course["$or"]


def test_several_batches_and_branches_and_their_reach() -> None:
    both = Assignment(group_ids=[str(ACME_BATCH["_id"]), str(NORTH_BATCH["_id"])], branches=["CSE", "ECE"])
    stored = asyncio.run(audience.assignment(PLATFORM, "all", both))  # the platform may pick any organisation's batches
    assert stored["group_ids"] == [ACME_BATCH["_id"], NORTH_BATCH["_id"]] and stored["branches"] == ["CSE", "ECE"]
    with pytest.raises(ValidationAppError):  # an organisation only its own
        asyncio.run(audience.assignment(ACME, "organization", both))
    own = Assignment(group_ids=[str(ACME_BATCH["_id"])])
    assert asyncio.run(audience.assignment(ACME, "organization", own))["group_ids"] == [ACME_BATCH["_id"]]


def test_picker_options_follow_the_reach() -> None:
    platform = asyncio.run(audience.options(PLATFORM))
    assert platform.audience == "all" and platform.branches == ["CSE", "ECE"]
    assert sorted(b.label for b in platform.batches) == ["Acme College - Batch A", "Northview - Batch A"]
    acme = asyncio.run(audience.options(ACME))
    assert acme.audience == "organization" and [b.label for b in acme.batches] == ["Batch A"] and acme.branches == ["CSE"]
