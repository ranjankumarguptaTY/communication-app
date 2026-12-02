"""Password hashing, policy and token tests."""

import jwt
import pytest

from app.core.config import get_settings
from app.core.security import (
    create_access_token,
    decode_access_token,
    generate_temp_password,
    hash_password,
    is_strong_password,
    new_verify_code,
    verify_password,
)


def test_password_round_trip() -> None:
    hashed = hash_password("Correct-Horse-1")
    assert hashed != "Correct-Horse-1"
    assert verify_password("Correct-Horse-1", hashed)
    assert not verify_password("wrong", hashed)


def test_verify_password_never_raises_on_garbage() -> None:
    assert verify_password("anything", "not-a-hash") is False


@pytest.mark.parametrize(
    "password,expected",
    [
        ("Str0ngEnough", True),
        ("short1A", False),
        ("alllowercase1", False),
        ("ALLUPPERCASE1", False),
        ("NoDigitsHere", False),
    ],
)
def test_password_policy(password: str, expected: bool) -> None:
    assert is_strong_password(password) is expected


def test_generated_temp_password_meets_policy() -> None:
    for _ in range(20):
        assert is_strong_password(generate_temp_password())


def test_access_token_round_trip() -> None:
    token, expires_in = create_access_token("507f1f77bcf86cd799439011", "learner")
    assert expires_in > 0
    payload = decode_access_token(token)
    assert payload is not None
    assert payload["sub"] == "507f1f77bcf86cd799439011"
    assert payload["role"] == "learner"


def test_token_signed_with_another_key_is_rejected() -> None:
    settings = get_settings()
    forged = jwt.encode(
        {"sub": "x", "type": "access", "exp": 9999999999, "iat": 1,
         "iss": settings.jwt_issuer, "aud": settings.jwt_audience},
        "another-secret-entirely",
        algorithm="HS256",
    )
    assert decode_access_token(forged) is None


def test_refresh_token_is_not_accepted_as_access_token() -> None:
    settings = get_settings()
    token = jwt.encode(
        {"sub": "x", "type": "refresh", "exp": 9999999999, "iat": 1,
         "iss": settings.jwt_issuer, "aud": settings.jwt_audience},
        settings.jwt_secret,
        algorithm="HS256",
    )
    assert decode_access_token(token) is None


def test_verify_codes_are_unique_and_formatted() -> None:
    codes = {new_verify_code() for _ in range(200)}
    assert len(codes) == 200
    assert all(code.startswith("ART-") and len(code) == 13 for code in codes)
