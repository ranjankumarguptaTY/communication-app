"""Registration, login, token rotation, logout and password change."""

import logging
import uuid
from datetime import timedelta
from typing import Any

from app.core.config import get_settings
from app.core.errors import AuthError, ValidationAppError
from app.core.security import (
    create_access_token,
    hash_password,
    hash_token,
    new_refresh_token,
    verify_password,
)
from app.db.utils import serialize, utcnow
from app.modules.auth import repository
from app.modules.access import service as access
from app.modules.branches import service as branches
from app.modules.auth.schemas import RegisterIn, TokenOut
from app.modules.enrollments import service as enrollments
from app.modules.institutions import batch_rules
from app.modules.institutions import repository as orgs_repo
from app.modules.subscriptions import service as subscriptions
from app.modules.users import repository as users_repo
from app.modules.users.schemas import MeOut, OrganizationRef

logger = logging.getLogger("rhetora.auth")

# Pre-computed hash so failed lookups take as long as real verifications (timing safety)
_DUMMY_HASH = hash_password("Dummy-password-1")

INVALID_CREDENTIALS = "Invalid email or password."


async def build_me(user: dict[str, Any]) -> MeOut:
    status = await subscriptions.status_for(user["_id"])
    data = serialize({k: v for k, v in user.items() if k != "password_hash"}) or {}
    organization = None
    if user.get("institution_id") is not None:
        org = await orgs_repo.get_institution(user["institution_id"])
        if org is not None:
            organization = OrganizationRef(
                id=str(org["_id"]), name=org["name"], is_platform=bool(org.get("is_global"))
            )
    return MeOut.model_validate(
        {
            **data,
            "subscription": status,
            "organization": organization,
            "permissions": await access.permissions_for(user),
            "enrollments": await enrollments.mine(user),
        }
    )


async def _issue_tokens(user: dict[str, Any], family_id: str | None = None) -> tuple[TokenOut, str]:
    settings = get_settings()
    access_token, expires_in = create_access_token(str(user["_id"]), user["role"])
    refresh_token = new_refresh_token()
    await repository.store(
        token_hash=hash_token(refresh_token),
        user_id=user["_id"],
        family_id=family_id or uuid.uuid4().hex,
        expires_at=utcnow() + timedelta(days=settings.refresh_token_days),
    )
    token_out = TokenOut(access_token=access_token, expires_in=expires_in, user=await build_me(user))
    return token_out, refresh_token


async def register(body: RegisterIn) -> tuple[TokenOut, str]:
    """A student signs up: they join the application organisation and ask for courses.

    The account works at once; each course opens when the organisation approves it.
    """
    courses = await enrollments.open_keys(body.courses)
    branch = await branches.resolve(body.branch, body.branch_other)
    org_id = await access.global_org_id()
    user = await users_repo.create(
        email=body.email, full_name=body.full_name, password_hash=hash_password(body.password),
        institution_id=org_id, profile={"passout_year": body.passout_year, "branch": branch},
    )
    await enrollments.request(user, courses)
    await batch_rules.place(user)  # the batch their branch and pass-out year point to
    trial_days = get_settings().signup_trial_days
    if trial_days > 0:
        await subscriptions.activate(user["_id"], plan_id="trial", source="trial", days=trial_days)
    logger.info("New account registered id=%s", user["_id"])
    return await _issue_tokens(user)


async def login(email: str, password: str) -> tuple[TokenOut, str]:
    settings = get_settings()
    user = await users_repo.find_by_email(email)
    if user is None:
        verify_password(password, _DUMMY_HASH)
        raise AuthError(INVALID_CREDENTIALS)

    locked_until = user.get("locked_until")
    if locked_until and locked_until > utcnow():
        raise AuthError("Account temporarily locked after repeated failed logins. Try again later.")

    if not verify_password(password, user["password_hash"]):
        failed = user.get("failed_logins", 0) + 1
        lock = (
            utcnow() + timedelta(minutes=settings.lockout_minutes)
            if failed >= settings.max_failed_logins
            else None
        )
        await users_repo.record_failed_login(user["_id"], lock)
        logger.warning("Failed login for user id=%s", user["_id"])
        raise AuthError(INVALID_CREDENTIALS)

    if not user.get("is_active", False):
        raise AuthError("Account is disabled.")

    await users_repo.reset_failed_logins(user["_id"])
    return await _issue_tokens(user)


async def refresh(refresh_token: str | None) -> tuple[TokenOut, str]:
    if not refresh_token:
        raise AuthError("Missing refresh token.")
    token_hash = hash_token(refresh_token)
    stored = await repository.find(token_hash)
    if stored is None or stored["expires_at"] <= utcnow():
        raise AuthError("Session expired. Please sign in again.")

    if not await repository.revoke(token_hash):
        # A revoked token was presented again: likely theft. Kill the whole family.
        await repository.revoke_family(stored["family_id"])
        logger.warning("Refresh token reuse detected for user id=%s", stored["user_id"])
        raise AuthError("Session expired. Please sign in again.")

    user = await users_repo.find_by_id(stored["user_id"])
    if user is None or not user.get("is_active", False):
        raise AuthError("Account is not active.")
    return await _issue_tokens(user, family_id=stored["family_id"])


async def logout(refresh_token: str | None) -> None:
    if not refresh_token:
        return
    stored = await repository.find(hash_token(refresh_token))
    if stored is not None:
        await repository.revoke_family(stored["family_id"])


async def change_password(user: dict[str, Any], current: str, new: str) -> None:
    if not verify_password(current, user["password_hash"]):
        raise AuthError("Current password is incorrect.")
    if current == new:
        raise ValidationAppError("New password must be different from the current one.")
    await users_repo.update(
        user["_id"], {"password_hash": hash_password(new), "must_change_password": False}
    )
    await repository.revoke_all_for_user(user["_id"])
