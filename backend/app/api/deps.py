"""Authentication / authorisation dependencies shared by all routers."""

from collections.abc import Awaitable, Callable
from typing import Annotated, Any

from fastapi import Depends, Header, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.config import get_settings
from app.core.errors import AuthError, ForbiddenError, PaymentRequiredError
from app.core.security import decode_access_token
from app.db.utils import to_object_id
from app.domain.courses import COURSE_KEY_PATTERN, Feature
from app.domain.permissions import FEATURES_BY_KEY, Level
from app.modules.access import service as access
from app.modules.enrollments import service as enrollments
from app.modules.enrollments import limits
from app.modules.enrollments.service import CourseContext
from app.modules.subscriptions import service as subscriptions
from app.modules.users import repository as users_repo

_bearer = HTTPBearer(auto_error=False)

# With a temporary password (staff and students added by an admin) only these work
# until the user sets their own: reading who they are, and changing the password.
TEMPORARY_PASSWORD_PATHS = ("/auth/me", "/auth/change-password")
SET_PASSWORD_FIRST = "Set your own password before you continue."


def allowed_with_temporary_password(path: str) -> bool:
    return path.rstrip("/").endswith(TEMPORARY_PASSWORD_PATHS)


async def get_current_user(
    request: Request,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
) -> dict[str, Any]:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise AuthError("Not authenticated.")
    payload = decode_access_token(credentials.credentials)
    if payload is None:
        raise AuthError("Invalid or expired token.")
    try:
        user_oid = to_object_id(payload["sub"])
    except Exception as exc:
        raise AuthError("Invalid token subject.") from exc
    user = await users_repo.find_by_id(user_oid)
    if user is None or not user.get("is_active", False):
        raise AuthError("Account is not active.")
    if user.get("must_change_password") and not allowed_with_temporary_password(request.url.path):
        raise ForbiddenError(SET_PASSWORD_FIRST)
    return user


CurrentUser = Annotated[dict[str, Any], Depends(get_current_user)]


def require_roles(*roles: str) -> Callable[..., Awaitable[dict[str, Any]]]:
    async def checker(user: CurrentUser) -> dict[str, Any]:
        if user["role"] not in roles:
            raise ForbiddenError("You do not have permission to perform this action.")
        return user

    return checker


async def require_active_subscription(user: CurrentUser) -> dict[str, Any]:
    """Learners need an active plan; admins always have access.

    While billing is switched off (BILLING_ENABLED=false) nobody is gated.
    """
    if not get_settings().billing_enabled or user["role"] == "super_admin":
        return user
    if not await subscriptions.has_active(user["_id"]):
        raise PaymentRequiredError("An active plan is required to use this feature.")
    return user


ActiveSubscriber = Annotated[dict[str, Any], Depends(require_active_subscription)]
SuperAdmin = Annotated[dict[str, Any], Depends(require_roles("super_admin"))]


def require(feature: str, level: Level) -> Callable[..., Awaitable[dict[str, Any]]]:
    """Guard an endpoint with the permission matrix: `Depends(require("groups", "write"))`.

    The super admin always passes; learners never do; admins, managers and trainers
    pass when their role's configured level for `feature` is at least `level`.
    """
    if feature not in FEATURES_BY_KEY:
        raise ValueError(f"Unknown feature {feature!r}: add it to app/domain/permissions.py")

    async def checker(user: CurrentUser) -> dict[str, Any]:
        await access.check(user, feature, level)
        return user

    return checker


def in_course(feature: Feature | None = None) -> Callable[..., Awaitable[CourseContext]]:
    """The course a student request runs under, checked against their approved enrollments.

    The client names the course in the `X-Course` header; with one approved course the
    header may be left out. `feature` (when given) must be part of that course. Staff pass
    with every question pool and feature.
    """

    async def checker(
        user: ActiveSubscriber,
        x_course: Annotated[str | None, Header(alias="X-Course", pattern=COURSE_KEY_PATTERN)] = None,
    ) -> CourseContext:
        return await enrollments.context(user, x_course, feature)

    return checker


def within_limit(feature: Feature) -> Callable[..., Awaitable[CourseContext]]:
    """`in_course(feature)`, and the course's usage limit for it is not used up yet."""

    async def checker(user: ActiveSubscriber, course: Annotated[CourseContext, Depends(in_course(feature))]) -> CourseContext:
        await limits.check(user, course, feature)
        return course

    return checker
