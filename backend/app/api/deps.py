"""Authentication / authorisation dependencies shared by all routers."""

from collections.abc import Awaitable, Callable
from typing import Annotated, Any

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.errors import AuthError, ForbiddenError, PaymentRequiredError
from app.core.security import decode_access_token
from app.db.utils import to_object_id
from app.modules.subscriptions import service as subscriptions
from app.modules.users import repository as users_repo

_bearer = HTTPBearer(auto_error=False)


async def get_current_user(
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
    return user


CurrentUser = Annotated[dict[str, Any], Depends(get_current_user)]


def require_roles(*roles: str) -> Callable[..., Awaitable[dict[str, Any]]]:
    async def checker(user: CurrentUser) -> dict[str, Any]:
        if user["role"] not in roles:
            raise ForbiddenError("You do not have permission to perform this action.")
        return user

    return checker


async def require_active_subscription(user: CurrentUser) -> dict[str, Any]:
    """Learners need an active plan; admins always have access."""
    if user["role"] == "super_admin":
        return user
    if not await subscriptions.has_active(user["_id"]):
        raise PaymentRequiredError("An active plan is required to use this feature.")
    return user


ActiveSubscriber = Annotated[dict[str, Any], Depends(require_active_subscription)]
InstitutionAdmin = Annotated[dict[str, Any], Depends(require_roles("institution_admin", "super_admin"))]
SuperAdmin = Annotated[dict[str, Any], Depends(require_roles("super_admin"))]
