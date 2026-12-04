"""The branch list on registration, "Other", and the temporary-password lock."""

import asyncio
from typing import Any

import pytest
from bson import ObjectId
from fastapi.security import HTTPAuthorizationCredentials
from starlette.requests import Request

from app.api import deps
from app.core.errors import ForbiddenError, ValidationAppError
from app.core.security import create_access_token
from app.domain import branches as rules
from app.modules.branches import service
from app.modules.branches.schemas import BranchIn

LISTED = {
    "cse": {"_id": ObjectId(), "name": "CSE", "key": "cse", "active": True},
    "civil": {"_id": ObjectId(), "name": "Civil", "key": "civil", "active": False},
}


@pytest.fixture(autouse=True)
def listed(monkeypatch: pytest.MonkeyPatch) -> None:
    async def find_by_key(key: str) -> dict[str, Any] | None:
        return LISTED.get(key)

    monkeypatch.setattr(service.repository, "find_by_key", find_by_key)


def resolve(branch: str, other: bool = False) -> str:
    return asyncio.run(service.resolve(branch, other))


def test_a_listed_branch_is_stored_under_its_listed_spelling() -> None:
    assert resolve("CSE") == "CSE"
    assert resolve("  cse ") == "CSE"
    assert resolve("cse", other=True) == "CSE"  # typed under Other but it is listed


def test_only_listed_branches_without_other() -> None:
    with pytest.raises(ValidationAppError):
        resolve("Aeronautical")
    with pytest.raises(ValidationAppError):
        resolve("Civil")  # hidden from the form


def test_other_keeps_the_typed_name_cleaned() -> None:
    assert resolve("  Aeronautical   Engineering ", other=True) == "Aeronautical Engineering"
    assert resolve("Civil", other=True) == "Civil"


@pytest.mark.parametrize("typed", ["", "   ", "Other", "other", "<script>", "$where", "x" * 61])
def test_other_rejects_empty_or_odd_names(typed: str) -> None:
    with pytest.raises(ValidationAppError):
        resolve(typed, other=True)


def test_other_is_never_a_list_entry() -> None:
    with pytest.raises(ValidationAppError):
        asyncio.run(service.create(BranchIn(name="Other")))
    assert rules.key(" AI  &  ML ") == "ai & ml"


def _request(path: str) -> Request:
    return Request({"type": "http", "method": "GET", "scheme": "http", "server": ("test", 80),
                    "path": path, "query_string": b"", "headers": []})


def test_a_temporary_password_opens_only_the_password_change(monkeypatch: pytest.MonkeyPatch) -> None:
    user = {"_id": ObjectId(), "role": "trainer", "is_active": True, "must_change_password": True}

    async def find_by_id(_: ObjectId) -> dict[str, Any]:
        return user

    monkeypatch.setattr(deps.users_repo, "find_by_id", find_by_id)
    token, _ = create_access_token(str(user["_id"]), "trainer")
    credentials = HTTPAuthorizationCredentials(scheme="Bearer", credentials=token)

    for path in ("/api/v1/auth/me", "/api/v1/auth/change-password"):
        assert asyncio.run(deps.get_current_user(_request(path), credentials)) is user
    with pytest.raises(ForbiddenError):
        asyncio.run(deps.get_current_user(_request("/api/v1/tests"), credentials))

    user["must_change_password"] = False
    assert asyncio.run(deps.get_current_user(_request("/api/v1/tests"), credentials)) is user
