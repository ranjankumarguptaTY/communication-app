"""Aggregate API router."""

from fastapi import APIRouter

from app.modules.aps.router import router as aps_router
from app.modules.assessments.router import router as assessments_router
from app.modules.auth.router import router as auth_router
from app.modules.dictionary.router import router as dictionary_router
from app.modules.institutions.router import router as institutions_router
from app.modules.interview.router import router as interview_router
from app.modules.practice.router import router as practice_router
from app.modules.subscriptions.router import router as subscriptions_router
from app.modules.users.router import router as users_router

api_router = APIRouter()
for module_router in (
    auth_router,
    users_router,
    subscriptions_router,
    practice_router,
    assessments_router,
    aps_router,
    interview_router,
    institutions_router,
    dictionary_router,
):
    api_router.include_router(module_router)
