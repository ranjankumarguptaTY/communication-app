"""Aggregate API router."""

from fastapi import APIRouter

from app.modules.rci.router import router as rci_router
from app.modules.access.router import router as access_router
from app.modules.auth.router import router as auth_router
from app.modules.branches.router import router as branches_router
from app.modules.catalog.router import router as catalog_router
from app.modules.courses.router import router as courses_router
from app.modules.enrollments.router import router as enrollments_router
from app.modules.discussions.router import router as discussions_router
from app.modules.dictionary.router import router as dictionary_router
from app.modules.institutions.router import router as institutions_router
from app.modules.ielts.router import router as ielts_router
from app.modules.interview.router import router as interview_router
from app.modules.media.router import router as media_router
from app.modules.passages.router import router as passages_router
from app.modules.practice.bank_router import router as practice_bank_router
from app.modules.questions.bulk_router import router as questions_bulk_router
from app.modules.questions.router import router as questions_router
from app.modules.staff.router import router as staff_router
from app.modules.subscriptions.router import router as subscriptions_router
from app.modules.tests.router import router as tests_router
from app.modules.analytics.router import router as analytics_router
from app.modules.resumes.router import router as resumes_router
from app.modules.speech.router import router as speech_router
from app.modules.users.router import router as users_router

api_router = APIRouter()
for module_router in (
    auth_router,
    users_router,
    access_router,
    staff_router,
    subscriptions_router,
    catalog_router,
    courses_router,
    branches_router,
    enrollments_router,
    questions_bulk_router,
    questions_router,
    passages_router,
    media_router,
    practice_bank_router,
    tests_router,
    analytics_router,
    rci_router,
    resumes_router,
    interview_router,
    ielts_router,
    discussions_router,
    institutions_router,
    dictionary_router,
    speech_router,
):
    api_router.include_router(module_router)
