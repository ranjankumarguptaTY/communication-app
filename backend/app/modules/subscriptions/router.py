"""Plans (public) and admin grants."""

from fastapi import APIRouter, Depends

from app.api.deps import require_roles
from app.core.config import get_settings
from app.core.errors import NotFoundError
from app.modules.subscriptions import service
from app.modules.subscriptions.schemas import (
    GrantSubscriptionIn,
    PlanCatalogOut,
    SubscriptionOut,
)

router = APIRouter(prefix="/subscriptions", tags=["subscriptions"])


@router.get("/plans", response_model=PlanCatalogOut)
async def list_plans() -> PlanCatalogOut:
    if not get_settings().billing_enabled:
        raise NotFoundError("Plans are not available yet.")
    return service.catalog()


@router.post(
    "/grant",
    response_model=SubscriptionOut,
    dependencies=[Depends(require_roles("super_admin"))],
)
async def grant_subscription(body: GrantSubscriptionIn) -> SubscriptionOut:
    return await service.grant(body.user_id, body.plan_id)
