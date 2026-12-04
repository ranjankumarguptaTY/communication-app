"""Assigning admins, managers and trainers to organisations.

Two ways in, one set of rules:
- platform staff (and the super admin) manage staff in any organisation,
  including the application's own team - gated by `platform_staff`;
- an organisation's own staff manage their own team only - gated by `staff`.
Nobody can hand out a role whose permissions they do not already hold.
"""

from typing import Any

from bson import ObjectId

from app.core.errors import ConflictError, ForbiddenError, NotFoundError, ValidationAppError
from app.core.pagination import Page, PageParams, search_filter
from app.core.security import generate_temp_password, hash_password
from app.db.utils import to_object_id
from app.domain.permissions import GLOBAL_ORG_KEY, MANAGEMENT_ROLES, Level
from app.modules.access import service as access
from app.modules.institutions import repository as orgs_repo
from app.modules.staff.schemas import (
    OrgOptionOut,
    StaffCreatedOut,
    StaffCreateIn,
    StaffOut,
    StaffUpdateIn,
)
from app.modules.users import repository as users_repo


async def _scope(actor: dict[str, Any], level: Level) -> ObjectId | None:
    """Checks permission; returns the organisation the actor is limited to (None = every org)."""
    if actor.get("role") == "super_admin" or await access.is_platform_member(actor):
        await access.check(actor, "platform_staff", level)
        return None
    await access.check(actor, "staff", level)
    if actor.get("institution_id") is None:
        raise ForbiddenError("Your account is not linked to an organisation.")
    return actor["institution_id"]


async def _resolve_org(target: str | None) -> ObjectId:
    if target is None:
        raise ValidationAppError("Choose an organisation.")
    if target == GLOBAL_ORG_KEY:
        return await access.global_org_id()
    oid = to_object_id(target, "Organisation")
    if await orgs_repo.get_institution(oid) is None:
        raise NotFoundError("Organisation not found.")
    return oid


async def _to_out(docs: list[dict[str, Any]]) -> list[StaffOut]:
    global_id = await access.global_org_id()
    names = await orgs_repo.names_for(list({d["institution_id"] for d in docs if d.get("institution_id")}))
    return [
        StaffOut(
            id=str(d["_id"]),
            email=d["email"],
            full_name=d["full_name"],
            role=d["role"],
            organization_id=GLOBAL_ORG_KEY if d["institution_id"] == global_id else str(d["institution_id"]),
            organization_name="Platform team" if d["institution_id"] == global_id else names.get(d["institution_id"], ""),
            is_platform=d["institution_id"] == global_id,
            is_active=d.get("is_active", True),
            created_at=d["created_at"],
        )
        for d in docs
    ]


async def list_staff(
    actor: dict[str, Any], organization: str | None, role: str | None, search: str | None, page: PageParams
) -> Page[StaffOut]:
    limited_to = await _scope(actor, "read")
    query: dict[str, Any] = {"role": {"$in": list(MANAGEMENT_ROLES)}, **search_filter(search, ("email", "full_name"))}
    if limited_to is not None:
        query["institution_id"] = limited_to
    elif organization:
        query["institution_id"] = await _resolve_org(organization)
    if role:
        query["role"] = role
    items, total = await users_repo.list_users(query=query, skip=page.skip, limit=page.size)
    return Page[StaffOut].build(await _to_out(items), total, page)


async def create_staff(actor: dict[str, Any], body: StaffCreateIn) -> StaffCreatedOut:
    limited_to = await _scope(actor, "write")
    org_id = limited_to if limited_to is not None else await _resolve_org(body.organization_id)
    platform_target = org_id == await access.global_org_id()
    if not await access.can_assign(actor, body.role, platform_target=platform_target):
        raise ForbiddenError("You can only assign a role whose permissions you already have.")
    if await users_repo.find_by_email(body.email) is not None:
        raise ConflictError("An account with this email already exists.")
    password = generate_temp_password()
    user = await users_repo.create(
        email=body.email,
        full_name=body.full_name,
        password_hash=hash_password(password),
        role=body.role,
        institution_id=org_id,
        must_change_password=True,
    )
    return StaffCreatedOut(staff=(await _to_out([user]))[0], temporary_password=password)


async def update_staff(actor: dict[str, Any], user_id: str, body: StaffUpdateIn) -> StaffOut:
    if body.role is None and body.is_active is None:
        raise ValidationAppError("Nothing to update.")
    limited_to = await _scope(actor, "full" if body.is_active is not None else "write")
    oid = to_object_id(user_id, "Staff member")
    if oid == actor["_id"]:
        raise ValidationAppError("You cannot change your own role or status.")
    target = await users_repo.find_by_id(oid)
    if target is None or target["role"] not in MANAGEMENT_ROLES:
        raise NotFoundError("Staff member not found.")
    if limited_to is not None and target.get("institution_id") != limited_to:
        raise NotFoundError("Staff member not found.")

    platform_target = target.get("institution_id") == await access.global_org_id()
    for role in {target["role"], body.role or target["role"]}:
        if not await access.can_assign(actor, role, platform_target=platform_target):
            raise ForbiddenError("You can only manage roles whose permissions you already have.")

    updated = await users_repo.update(oid, body.model_dump(exclude_none=True))
    if updated is None:
        raise NotFoundError("Staff member not found.")
    return (await _to_out([updated]))[0]


async def organization_options(actor: dict[str, Any], search: str | None) -> list[OrgOptionOut]:
    """Where staff can be placed: the platform team plus matching organisations (first 20)."""
    if await _scope(actor, "read") is not None:
        raise ForbiddenError("You can only manage your own organisation's team.")
    orgs, _ = await orgs_repo.list_institutions(search, PageParams(page=1, size=20))
    options = [OrgOptionOut(id=str(o["_id"]), name=o["name"], is_platform=False) for o in orgs]
    if not search or search.strip().lower() in "platform team":
        options.insert(0, OrgOptionOut(id=GLOBAL_ORG_KEY, name="Platform team", is_platform=True))
    return options
