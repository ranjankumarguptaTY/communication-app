"""Subscription rules: activation, extension, status."""

from datetime import timedelta
from typing import Any

from bson import ObjectId

from app.core.errors import NotFoundError
from app.db.utils import serialize, to_object_id, utcnow
from app.modules.subscriptions import repository
from app.modules.subscriptions.plans import GST_RATE, INCLUDED_FEATURES, PLANS, PLANS_BY_ID
from app.modules.subscriptions.schemas import PlanCatalogOut, SubscriptionOut
from app.modules.users import repository as users_repo
from app.modules.users.schemas import SubscriptionStatus

DAYS_PER_MONTH = 30


def catalog() -> PlanCatalogOut:
    return PlanCatalogOut(plans=list(PLANS), gst_rate=GST_RATE, features=list(INCLUDED_FEATURES))


async def status_for(user_id: ObjectId) -> SubscriptionStatus:
    active = await repository.latest_active(user_id)
    if active is None:
        return SubscriptionStatus(active=False)
    return SubscriptionStatus(
        active=True, plan_id=active["plan_id"], ends_at=active["ends_at"], source=active["source"]
    )


async def has_active(user_id: ObjectId) -> bool:
    return await repository.latest_active(user_id) is not None


async def activate(
    user_id: ObjectId, *, plan_id: str, source: str, days: int | None = None
) -> dict[str, Any]:
    """Start a subscription, stacking it after any current one so no paid days are lost."""
    if days is None:
        plan = PLANS_BY_ID.get(plan_id)
        if plan is None:
            raise NotFoundError("Plan not found.")
        days = plan.months * DAYS_PER_MONTH
    now = utcnow()
    current = await repository.latest(user_id)
    starts_at = current["ends_at"] if current and current["ends_at"] > now else now
    return await repository.create(
        user_id=user_id,
        plan_id=plan_id,
        source=source,
        starts_at=starts_at,
        ends_at=starts_at + timedelta(days=days),
    )


async def grant(user_id: str, plan_id: str) -> SubscriptionOut:
    oid = to_object_id(user_id, "User")
    if await users_repo.find_by_id(oid) is None:
        raise NotFoundError("User not found.")
    doc = await activate(oid, plan_id=plan_id, source="admin")
    return SubscriptionOut.model_validate(serialize(doc))
