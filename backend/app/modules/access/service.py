"""Who may do what: the role-permission matrix and per-user effective access.

The matrix and the application organisation's id are needed on nearly every
management request, so both are cached in-process and reloaded after an edit
here, or after TTL_SECONDS so other workers see edits too.
"""

import time
from typing import Any

from bson import ObjectId

from app.core.errors import ForbiddenError, ValidationAppError
from app.domain.permissions import (
    DEFAULT_GRANTS,
    FEATURES,
    FEATURES_BY_KEY,
    MANAGEMENT_ROLES,
    Grants,
    Level,
    allows,
    covers,
    effective,
    normalize,
)
from app.modules.access import repository
from app.modules.access.schemas import AccessMatrixOut, FeatureOut, RoleGrantsOut
from app.modules.institutions import repository as orgs_repo

TTL_SECONDS = 30.0

_matrix: dict[str, Grants] | None = None
_loaded_at = 0.0
_global_org_id: ObjectId | None = None


def invalidate() -> None:
    global _matrix
    _matrix = None


async def global_org_id() -> ObjectId:
    global _global_org_id
    if _global_org_id is None:
        _global_org_id = await orgs_repo.ensure_global_org()
    return _global_org_id


async def matrix() -> dict[str, Grants]:
    global _matrix, _loaded_at
    if _matrix is None or time.monotonic() - _loaded_at > TTL_SECONDS:
        stored = {doc["role"]: doc.get("grants", {}) for doc in await repository.all_roles()}
        _matrix = {
            role: normalize(stored.get(role, DEFAULT_GRANTS[role])) for role in MANAGEMENT_ROLES
        }
        _loaded_at = time.monotonic()
    return _matrix


def _all(level_for_feature: str) -> Grants:
    if level_for_feature == "max":
        return {f.key: f.levels[-1] for f in FEATURES}
    return {f.key: "none" for f in FEATURES}


async def role_grants(role: str, *, in_platform_org: bool) -> Grants:
    if role == "super_admin":
        return _all("max")
    if role not in MANAGEMENT_ROLES:
        return _all("none")
    return effective((await matrix())[role], in_platform_org=in_platform_org)


async def is_platform_member(user: dict[str, Any]) -> bool:
    org = user.get("institution_id")
    return org is not None and org == await global_org_id()


async def permissions_for(user: dict[str, Any]) -> Grants:
    """The levels this user actually has, per feature."""
    if user.get("role") in MANAGEMENT_ROLES and user.get("institution_id") is None:
        return _all("none")
    return await role_grants(user["role"], in_platform_org=await is_platform_member(user))


async def check(user: dict[str, Any], feature: str, level: Level) -> None:
    if user.get("role") == "super_admin":
        return
    granted = (await permissions_for(user)).get(feature, "none")
    if not allows(granted, level):
        raise ForbiddenError("You do not have permission to do this.")


async def can_assign(actor: dict[str, Any], role: str, *, platform_target: bool) -> bool:
    """Staff may only hand out a role whose permissions they already hold themselves."""
    if actor.get("role") == "super_admin":
        return True
    if role not in MANAGEMENT_ROLES:
        return False
    target = await role_grants(role, in_platform_org=platform_target)
    return covers(await permissions_for(actor), target)


# ---------- the matrix (super admin) ----------


def _features_out() -> list[FeatureOut]:
    return [
        FeatureOut(key=f.key, label=f.label, description=f.description, scope=f.scope, levels=list(f.levels))
        for f in FEATURES
    ]


async def matrix_out() -> AccessMatrixOut:
    current = await matrix()
    return AccessMatrixOut(
        features=_features_out(),
        roles=[RoleGrantsOut(role=role, grants=current[role]) for role in MANAGEMENT_ROLES],
    )


async def update_role(role: str, grants: dict[str, str]) -> AccessMatrixOut:
    if role not in MANAGEMENT_ROLES:
        raise ValidationAppError("Only admin, manager and trainer permissions can be configured.")
    for key, level in grants.items():
        feature = FEATURES_BY_KEY.get(key)
        if feature is None:
            raise ValidationAppError(f"Unknown feature: {key}")
        if level not in feature.levels:
            raise ValidationAppError(f"{feature.label} does not support '{level}'.")
    merged = {**(await matrix())[role], **grants}
    await repository.upsert(role, normalize(merged))
    invalidate()
    return await matrix_out()


async def seed_defaults() -> None:
    """Store default grants for roles that have none, and give every stored role the
    default level for features added since it was saved (choices already made are kept)."""
    await global_org_id()
    stored = {doc["role"]: doc.get("grants", {}) for doc in await repository.all_roles()}
    for role in MANAGEMENT_ROLES:
        current = stored.get(role)
        if current is None:
            await repository.upsert(role, normalize(DEFAULT_GRANTS[role]))
            continue
        missing = {key: level for key, level in DEFAULT_GRANTS[role].items() if key not in current}
        if missing:
            await repository.upsert(role, normalize({**current, **missing}))
    invalidate()
