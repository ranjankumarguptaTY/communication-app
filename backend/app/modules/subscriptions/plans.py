"""Public plan catalogue (prices in INR, GST exclusive)."""

from app.modules.subscriptions.schemas import PlanOut

GST_RATE = 0.18

PLANS: tuple[PlanOut, ...] = (
    PlanOut(id="m3", name="3 Months", months=3, price_inr=1500, popular=False),
    PlanOut(id="m6", name="6 Months", months=6, price_inr=2000, popular=True),
    PlanOut(id="m12", name="12 Months", months=12, price_inr=2500, popular=False),
)

PLANS_BY_ID = {plan.id: plan for plan in PLANS}

INCLUDED_FEATURES: tuple[str, ...] = (
    "Full access to all 11 modules",
    "Unlimited practice sessions",
    "AI-powered feedback",
    "Accuracy tracking & analytics",
    "Module assessments",
    "Dictionary with pronunciation",
    "APS Grand Assessment",
    "Official Articula certificate",
    "AI interview simulator",
    "Priority support",
)
