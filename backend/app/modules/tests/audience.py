"""Who a staff-made test reaches.

- Made by the super admin or the platform team (the application's own
  organisation): `audience: "all"` - every organisation's students.
- Made by an organisation's staff: `audience: "organization"` - only theirs.

Inside that reach, the test goes to every student, or to those in any of the
chosen batches, branches or pass-out years (never to named students). Platform
tests may choose batches of any organisation; organisation tests only their
own. Results are always recorded under the student's own organisation, so each
organisation's analytics include the platform tests its students took.
"""

from typing import Any, Literal

from bson import ObjectId

from app.core.errors import ValidationAppError
from app.modules.access import service as access
from app.modules.institutions import repository as orgs_repo
from app.modules.tests.schemas import AssignOptionsOut, Assignment, BatchOption

Audience = Literal["organization", "all"]
ALL: Audience = "all"
ORGANIZATION: Audience = "organization"
PLATFORM_LABEL = "Platform team"  # the application's own organisation, never shown by name


async def audience_for(org_id: ObjectId) -> Audience:
    """Tests made by the application's own organisation reach every organisation."""
    return ALL if org_id == await access.global_org_id() else ORGANIZATION


def reach(audience: str | None, org_id: ObjectId) -> ObjectId | None:
    """The organisation whose batches a test may use; None means any."""
    return None if audience == ALL else org_id


def visible_in(org_id: ObjectId) -> dict[str, Any]:
    """Tests a student of `org_id` may get: their organisation's, and platform tests."""
    return {"$or": [{"organization_id": org_id}, {"audience": ALL}]}


async def assignment(org_id: ObjectId, audience: str | None, assign: Assignment) -> dict[str, Any]:
    """The stored assignment; chosen batches must be inside the test's reach."""
    scope = reach(audience, org_id)
    group_ids = []
    for group_id in assign.group_ids:
        group = await orgs_repo.get_group(ObjectId(group_id), scope)
        if group is None:
            raise ValidationAppError("One of the chosen batches does not belong to your organisation.")
        group_ids.append(group["_id"])
    return {**assign.model_dump(), "group_ids": group_ids}


async def options(org_id: ObjectId) -> AssignOptionsOut:
    """Batches, branches and pass-out years staff can assign a new test to."""
    audience = await audience_for(org_id)
    scope = reach(audience, org_id)
    groups = await orgs_repo.groups_for_picker(scope)
    years, branches = await orgs_repo.learner_facets(scope)
    names: dict[ObjectId, str] = {}
    if scope is None:
        names = await orgs_repo.names_for(list({g["institution_id"] for g in groups}))
        names[org_id] = PLATFORM_LABEL

    def label(group: dict[str, Any]) -> str:
        return group["name"] if scope is not None else f"{names.get(group['institution_id'], 'Organisation')} - {group['name']}"

    return AssignOptionsOut(
        audience=audience,
        batches=[BatchOption(id=str(g["_id"]), label=label(g)) for g in groups],
        passout_years=years,
        branches=branches,
    )
