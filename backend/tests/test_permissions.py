"""Permission model: levels, scoping, escalation rules, and that every management
endpoint is actually guarded."""

import asyncio
from typing import Any

import pytest
from bson import ObjectId

from app.api import deps
from app.core.errors import ForbiddenError
from app.domain.permissions import (
    DEFAULT_GRANTS,
    FEATURES,
    MANAGEMENT_ROLES,
    allows,
    covers,
    effective,
    normalize,
)
from app.modules.access import service as access

PLATFORM = ObjectId()
ACME = ObjectId()


# ---------- pure rules ----------


def test_levels_are_ordered() -> None:
    assert allows("full", "write") and allows("write", "read") and allows("read", "read")
    assert not allows("read", "write") and not allows("none", "read")


def test_defaults_cover_every_feature_with_allowed_levels() -> None:
    for role in MANAGEMENT_ROLES:
        for feature in FEATURES:
            assert feature.key in DEFAULT_GRANTS[role], (role, feature.key)
            assert DEFAULT_GRANTS[role][feature.key] in feature.levels, (role, feature.key)


def test_normalize_drops_unknown_and_clamps_unsupported_levels() -> None:
    grants = normalize({"analytics": "full", "catalog": "write", "made_up": "full"})
    assert grants["analytics"] == "none"  # analytics only supports read
    assert grants["catalog"] == "write"
    assert "made_up" not in grants
    assert set(grants) == {f.key for f in FEATURES}


def test_scope_splits_platform_and_organisation_features() -> None:
    admin = DEFAULT_GRANTS["admin"]
    in_platform = effective(admin, in_platform_org=True)
    in_org = effective(admin, in_platform_org=False)
    assert in_platform["catalog"] == "full" and in_org["catalog"] == "none"
    assert in_org["groups"] == "full"
    # The application org manages its own (self-registered) students too, but not org staff.
    assert in_platform["groups"] == "full" and in_platform["staff"] == "none"
    # Course approvals work in every organisation.
    assert in_platform["enrollments"] == "write" and in_org["enrollments"] == "write"


def test_covers_detects_escalation() -> None:
    assert covers(DEFAULT_GRANTS["admin"], DEFAULT_GRANTS["manager"])
    assert not covers(DEFAULT_GRANTS["manager"], DEFAULT_GRANTS["admin"])


# ---------- effective access ----------


@pytest.fixture
def fake_access(monkeypatch: pytest.MonkeyPatch) -> None:
    async def global_org_id() -> ObjectId:
        return PLATFORM

    async def matrix() -> dict[str, Any]:
        return {role: normalize(DEFAULT_GRANTS[role]) for role in MANAGEMENT_ROLES}

    monkeypatch.setattr(access, "global_org_id", global_org_id)
    monkeypatch.setattr(access, "matrix", matrix)


def _user(role: str, org: ObjectId | None) -> dict[str, Any]:
    return {"_id": ObjectId(), "role": role, "institution_id": org, "email": "x@example.com"}


def _check(user: dict[str, Any], feature: str, level: str) -> bool:
    try:
        asyncio.run(access.check(user, feature, level))  # type: ignore[arg-type]
    except ForbiddenError:
        return False
    return True


def test_trainer_can_write_tests_but_not_groups(fake_access: None) -> None:
    trainer = _user("trainer", ACME)
    assert _check(trainer, "tests", "write")
    assert not _check(trainer, "tests", "full")
    assert _check(trainer, "groups", "read")
    assert not _check(trainer, "groups", "write")


def test_org_admin_has_no_platform_features(fake_access: None) -> None:
    assert not _check(_user("admin", ACME), "catalog", "read")
    assert not _check(_user("admin", ACME), "organizations", "read")


def test_platform_admin_manages_its_own_students(fake_access: None) -> None:
    """The application organisation holds the self-registered students: its staff get
    organisation features (batches, analytics, approvals) but never the customer staff screen."""
    admin = _user("admin", PLATFORM)
    assert _check(admin, "catalog", "full")
    assert _check(admin, "groups", "read")
    assert _check(admin, "enrollments", "write")
    assert not _check(admin, "staff", "read")


def test_customer_admin_approves_courses(fake_access: None) -> None:
    assert _check(_user("admin", ACME), "enrollments", "write")
    assert not _check(_user("admin", ACME), "courses", "read")


def test_learners_and_orphaned_staff_get_nothing(fake_access: None) -> None:
    assert not _check(_user("learner", ACME), "analytics", "read")
    assert not _check(_user("admin", None), "groups", "read")


def test_super_admin_always_passes(fake_access: None) -> None:
    assert _check(_user("super_admin", None), "catalog", "full")
    assert _check(_user("super_admin", None), "groups", "full")


def test_staff_cannot_assign_a_stronger_role(fake_access: None) -> None:
    manager, admin = _user("manager", ACME), _user("admin", ACME)
    assert not asyncio.run(access.can_assign(manager, "admin", platform_target=False))
    assert asyncio.run(access.can_assign(admin, "manager", platform_target=False))
    assert not asyncio.run(access.can_assign(admin, "super_admin", platform_target=False))


# ---------- staff rules ----------


def test_manager_cannot_create_an_admin(fake_access: None, monkeypatch: pytest.MonkeyPatch) -> None:
    from app.modules.staff import service as staff
    from app.modules.staff.schemas import StaffCreateIn

    async def no_user(_email: str) -> None:
        return None

    monkeypatch.setattr(staff.users_repo, "find_by_email", no_user)
    # give managers staff:write so the escalation rule, not the level, is what stops them
    async def matrix() -> dict[str, Any]:
        grants = {role: normalize(DEFAULT_GRANTS[role]) for role in MANAGEMENT_ROLES}
        grants["manager"]["staff"] = "write"
        return grants

    monkeypatch.setattr(access, "matrix", matrix)
    body = StaffCreateIn(email="new@example.com", full_name="New Person", role="admin")
    with pytest.raises(ForbiddenError):
        asyncio.run(staff.create_staff(_user("manager", ACME), body))


def test_org_staff_cannot_see_other_orgs_team(fake_access: None, monkeypatch: pytest.MonkeyPatch) -> None:
    from app.core.pagination import PageParams
    from app.modules.staff import service as staff

    seen: dict[str, Any] = {}

    async def list_users(*, query: dict[str, Any], skip: int, limit: int) -> tuple[list[Any], int]:
        seen.update(query)
        return [], 0

    monkeypatch.setattr(staff.users_repo, "list_users", list_users)
    # asks for "platform" but is pinned to its own organisation
    asyncio.run(staff.list_staff(_user("admin", ACME), "platform", None, None, PageParams()))
    assert seen["institution_id"] == ACME


# ---------- every management endpoint is guarded ----------

PUBLIC_OR_SELF = {
    ("GET", "/api/v1/catalog"),
    ("GET", "/api/v1/subscriptions/plans"),
    ("GET", "/api/v1/institutions/me"),  # scoped to the caller's own organisation
    ("PATCH", "/api/v1/users/me"),
    ("GET", "/api/v1/media/{token}"),  # question media, by unguessable link
    # students taking their own or assigned tests (checked per user in the service)
    ("GET", "/api/v1/tests/mine"),
    ("POST", "/api/v1/tests/self"),
    ("POST", "/api/v1/tests/module/{module_key}"),
    ("POST", "/api/v1/tests/{test_id}/start"),
    ("GET", "/api/v1/analytics/me/tree"),  # a student's own results
}
# Staff endpoints pick `staff` or `platform_staff` at runtime, inside the service.
SERVICE_CHECKED = {"/api/v1/staff", "/api/v1/staff/{user_id}", "/api/v1/staff/organizations"}
MANAGEMENT_PREFIXES = (
    "/api/v1/catalog", "/api/v1/institutions", "/api/v1/users", "/api/v1/access",
    "/api/v1/subscriptions", "/api/v1/staff", "/api/v1/questions", "/api/v1/passages",
    "/api/v1/media", "/api/v1/tests", "/api/v1/analytics",
)


def _guarded(dependant: Any) -> bool:
    for dep in dependant.dependencies:
        name = getattr(dep.call, "__qualname__", "")
        if name.startswith(("require.", "require_roles.")) or _guarded(dep):
            return True
    return False


def test_every_management_endpoint_has_a_permission_guard() -> None:
    from fastapi.routing import APIRoute

    from app.main import app

    missing = []
    for route in app.routes:
        if not isinstance(route, APIRoute) or not route.path.startswith(MANAGEMENT_PREFIXES):
            continue
        if route.path in SERVICE_CHECKED:
            continue
        for method in route.methods:
            if (method, route.path) in PUBLIC_OR_SELF:
                continue
            if not _guarded(route.dependant):
                missing.append(f"{method} {route.path}")
    assert not missing, f"Add require(feature, level) to: {missing}"


def test_require_rejects_unknown_features() -> None:
    with pytest.raises(ValueError):
        deps.require("not_a_feature", "read")
