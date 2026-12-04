"""Roles, features and access levels - the permission model.

Every management feature is listed in FEATURES. The super admin decides, per
management role, which level each feature gets (stored in `role_permissions`);
DEFAULT_GRANTS seeds that matrix on first start.

Adding a feature? Add it here (with the levels that make sense), give it a
default per role, and guard its endpoints with `require(feature, level)`.
The admin permission screen picks it up automatically.
"""

from dataclasses import dataclass
from typing import Literal

Level = Literal["none", "read", "write", "full"]
LEVELS: tuple[Level, ...] = ("none", "read", "write", "full")
LEVEL_RANK: dict[str, int] = {level: rank for rank, level in enumerate(LEVELS)}

Role = Literal["super_admin", "admin", "manager", "trainer", "learner"]
ManagementRole = Literal["admin", "manager", "trainer"]
MANAGEMENT_ROLES: tuple[ManagementRole, ...] = ("admin", "manager", "trainer")
ROLES: tuple[Role, ...] = ("super_admin", "admin", "manager", "trainer", "learner")

# platform: staff of the application organisation. organization: staff of an organisation's
# own students (customer orgs, and the application org for self-registered students).
# any: both - e.g. approving course requests, which every organisation does for its students.
Scope = Literal["platform", "organization", "any"]

# The hidden top-level organisation that represents the application itself.
# Staff placed in it work on platform features; it is never listed as an organisation.
GLOBAL_ORG_KEY = "platform"


@dataclass(frozen=True, slots=True)
class Feature:
    key: str
    label: str
    description: str
    scope: Scope
    levels: tuple[Level, ...] = LEVELS


FEATURES: tuple[Feature, ...] = (
    # ---- platform: effective for staff of the application organisation ----
    Feature(
        "organizations", "Organisations",
        "See and create customer organisations.", "platform", ("none", "read", "write"),
    ),
    Feature("catalog", "Skills and modules", "Manage the practice catalogue.", "platform"),
    Feature(
        "questions", "Question bank",
        "Questions and passages; write can add, edit and bulk upload, full can delete.", "platform",
    ),
    Feature(
        "accounts", "All accounts",
        "Search every account; full access can suspend and restore.", "platform",
        ("none", "read", "full"),
    ),
    Feature(
        "courses", "Courses",
        "Courses students register for (Placement, IELTS, ...) and what each opens.", "platform",
    ),
    Feature(
        "platform_staff", "Staff (all organisations)",
        "Add admins, managers and trainers to any organisation.", "platform",
    ),
    Feature(
        "branches", "Branches",
        "The branch list students pick from when they register; full access can delete.", "platform",
    ),
    # ---- organisation: effective inside the member's own organisation ----
    Feature(
        "analytics", "Analytics", "Cohort overview and module performance.", "organization",
        ("none", "read"),
    ),
    Feature("groups", "Groups", "Batches of learners; full access can delete.", "organization"),
    Feature(
        "learners", "Learners",
        "Learner reports and exports; write can onboard learners.", "organization",
        ("none", "read", "write"),
    ),
    Feature(
        "tests", "Tests",
        "Timed tests assigned to students; read sees results, full can delete.", "organization",
    ),
    Feature(
        "staff", "Team", "Admins, managers and trainers of the organisation.", "organization",
    ),
    # ---- any organisation, for its own students ----
    Feature(
        "enrollments", "Course approvals",
        "Approve or reject students' course requests in your organisation.", "any",
        ("none", "read", "write"),
    ),
)

FEATURES_BY_KEY: dict[str, Feature] = {feature.key: feature for feature in FEATURES}

Grants = dict[str, Level]

DEFAULT_GRANTS: dict[ManagementRole, Grants] = {
    "admin": {
        "organizations": "write", "catalog": "full", "questions": "full", "accounts": "full",
        "platform_staff": "full", "analytics": "read", "groups": "full", "learners": "write", "tests": "full",
        "staff": "full", "courses": "full", "enrollments": "write", "branches": "full",
    },
    "manager": {
        "organizations": "read", "catalog": "read", "questions": "write", "accounts": "read",
        "platform_staff": "read", "analytics": "read", "groups": "write", "learners": "write", "tests": "write",
        "staff": "read", "courses": "read", "enrollments": "write", "branches": "write",
    },
    "trainer": {
        "organizations": "none", "catalog": "read", "questions": "write", "accounts": "none",
        "platform_staff": "none", "analytics": "read", "groups": "read", "learners": "read", "tests": "write",
        "staff": "none", "courses": "none", "enrollments": "read", "branches": "none",
    },
}


def allows(granted: str, required: Level) -> bool:
    return LEVEL_RANK.get(granted, 0) >= LEVEL_RANK[required]


def normalize(grants: dict[str, str]) -> Grants:
    """Every feature present, unknown keys dropped, levels clamped to what the feature allows."""
    out: Grants = {}
    for feature in FEATURES:
        level = grants.get(feature.key, "none")
        out[feature.key] = level if level in feature.levels else "none"  # type: ignore[assignment]
    return out


# Organisation features the application org's staff do not get: they manage staff
# through `platform_staff`, across every organisation.
_NOT_FOR_PLATFORM_ORG = frozenset({"staff"})


def effective(grants: Grants, *, in_platform_org: bool) -> Grants:
    """What a member actually gets.

    Customer-organisation staff: organisation features (for their students) and `any`.
    Application-organisation staff: platform features, plus organisation features for the
    application org's own students (students who registered themselves), plus `any`.
    """

    def counts(feature: Feature) -> bool:
        if feature.scope == "any":
            return True
        if feature.scope == "platform":
            return in_platform_org
        return not in_platform_org or feature.key not in _NOT_FOR_PLATFORM_ORG

    return {feature.key: (grants.get(feature.key, "none") if counts(feature) else "none") for feature in FEATURES}


def covers(holder: Grants, target: Grants) -> bool:
    """True when `holder` has at least every level in `target` - used to stop escalation."""
    return all(allows(holder.get(key, "none"), level) for key, level in target.items())
