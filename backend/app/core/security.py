"""Password hashing, JWT access tokens and opaque refresh tokens."""

import hashlib
import re
import secrets
import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

import jwt
from pwdlib import PasswordHash

from app.core.config import get_settings

_password_hash = PasswordHash.recommended()  # argon2id

PASSWORD_POLICY = re.compile(r"^(?=.*[a-z])(?=.*[A-Z])(?=.*\d).{10,128}$")
PASSWORD_POLICY_MESSAGE = (
    "Password must be 10-128 characters and include upper-case, lower-case and a digit."
)


def hash_password(password: str) -> str:
    return _password_hash.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return _password_hash.verify(password, password_hash)
    except Exception:  # malformed hash must never raise to the caller
        return False


def is_strong_password(password: str) -> bool:
    return bool(PASSWORD_POLICY.match(password))


def generate_temp_password() -> str:
    """A policy-compliant random password for bulk-onboarded users."""
    core = secrets.token_urlsafe(9)
    return f"Ar{core}7x"


def create_access_token(user_id: str, role: str) -> tuple[str, int]:
    settings = get_settings()
    now = datetime.now(UTC)
    expires_in = settings.access_token_minutes * 60
    payload: dict[str, Any] = {
        "sub": user_id,
        "role": role,
        "type": "access",
        "jti": uuid.uuid4().hex,
        "iat": now,
        "nbf": now,
        "exp": now + timedelta(seconds=expires_in),
        "iss": settings.jwt_issuer,
        "aud": settings.jwt_audience,
    }
    token = jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)
    return token, expires_in


def create_listen_token(question_id: str) -> str:
    """A signed link token for one question's spoken clip; it never carries the text."""
    settings = get_settings()
    now = datetime.now(UTC)
    payload = {"sub": question_id, "type": "listen", "iat": now, "exp": now + timedelta(hours=settings.listen_link_hours)}
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def decode_listen_token(token: str) -> str | None:
    """The question id inside a valid, unexpired listen token."""
    settings = get_settings()
    try:
        payload = jwt.decode(
            token, settings.jwt_secret, algorithms=[settings.jwt_algorithm],
            options={"require": ["exp", "sub", "type"]},
        )
    except jwt.PyJWTError:
        return None
    return str(payload["sub"]) if payload.get("type") == "listen" else None


def decode_access_token(token: str) -> dict[str, Any] | None:
    settings = get_settings()
    try:
        payload = jwt.decode(
            token,
            settings.jwt_secret,
            algorithms=[settings.jwt_algorithm],
            audience=settings.jwt_audience,
            issuer=settings.jwt_issuer,
            options={"require": ["exp", "sub", "type", "iat"]},
        )
    except jwt.PyJWTError:
        return None
    if payload.get("type") != "access":
        return None
    return payload


def new_refresh_token() -> str:
    return secrets.token_urlsafe(48)


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def new_verify_code() -> str:
    """Public certificate verification code, e.g. RCI-7Q2K-91XF."""
    alphabet = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
    body = "".join(secrets.choice(alphabet) for _ in range(8))
    return f"RCI-{body[:4]}-{body[4:]}"
