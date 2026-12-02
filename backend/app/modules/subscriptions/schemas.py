"""Subscription and plan schemas."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, computed_field

SubscriptionSource = Literal["payment", "licence", "admin", "trial"]


class PlanOut(BaseModel):
    id: str
    name: str
    months: int
    price_inr: int
    popular: bool = False

    @computed_field  # type: ignore[prop-decorator]
    @property
    def monthly_inr(self) -> int:
        return round(self.price_inr / self.months)


class PlanCatalogOut(BaseModel):
    plans: list[PlanOut]
    gst_rate: float
    features: list[str]


class SubscriptionOut(BaseModel):
    id: str
    user_id: str
    plan_id: str
    source: SubscriptionSource
    starts_at: datetime
    ends_at: datetime


class GrantSubscriptionIn(BaseModel):
    user_id: str = Field(min_length=24, max_length=24)
    plan_id: str = Field(pattern=r"^m(3|6|12)$")
