"""BILLING_ENABLED switches the paywall and the plan catalogue on and off."""

import asyncio
from typing import Any

import pytest
from bson import ObjectId

from app.api import deps
from app.core.config import get_settings
from app.core.errors import NotFoundError, PaymentRequiredError
from app.modules.subscriptions import router as subscriptions_router


def _learner() -> dict[str, Any]:
    return {"_id": ObjectId(), "role": "learner", "is_active": True}


@pytest.fixture
def no_plan(monkeypatch: pytest.MonkeyPatch) -> None:
    async def has_active(_user_id: ObjectId) -> bool:
        return False

    monkeypatch.setattr(deps.subscriptions, "has_active", has_active)


def test_learner_without_plan_passes_when_billing_off(
    monkeypatch: pytest.MonkeyPatch, no_plan: None
) -> None:
    monkeypatch.setattr(get_settings(), "billing_enabled", False)
    user = _learner()
    assert asyncio.run(deps.require_active_subscription(user)) is user


def test_learner_without_plan_is_blocked_when_billing_on(
    monkeypatch: pytest.MonkeyPatch, no_plan: None
) -> None:
    monkeypatch.setattr(get_settings(), "billing_enabled", True)
    with pytest.raises(PaymentRequiredError):
        asyncio.run(deps.require_active_subscription(_learner()))


def test_super_admin_passes_when_billing_on(monkeypatch: pytest.MonkeyPatch, no_plan: None) -> None:
    monkeypatch.setattr(get_settings(), "billing_enabled", True)
    admin = {**_learner(), "role": "super_admin"}
    assert asyncio.run(deps.require_active_subscription(admin)) is admin


def test_plan_catalogue_hidden_when_billing_off(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(get_settings(), "billing_enabled", False)
    with pytest.raises(NotFoundError):
        asyncio.run(subscriptions_router.list_plans())


def test_plan_catalogue_served_when_billing_on(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(get_settings(), "billing_enabled", True)
    catalogue = asyncio.run(subscriptions_router.list_plans())
    assert catalogue.plans
