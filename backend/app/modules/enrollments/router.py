"""Course requests (students) and approvals (organisation staff)."""

from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request

from app.api.deps import ActiveSubscriber, CurrentUser, in_course, require
from app.core.pagination import Page, Pagination, SearchQuery
from app.core.rate_limit import limiter
from app.domain.courses import COURSE_KEY_PATTERN, EnrollmentStatus
from app.modules.enrollments import limits, service
from app.modules.enrollments.service import CourseContext
from app.modules.enrollments.schemas import (
    DecideIn,
    DecideOut,
    EnrollmentOut,
    FeatureUsageOut,
    RequestCoursesIn,
    StaffEnrollmentOut,
)

router = APIRouter(prefix="/enrollments", tags=["enrollments"])


@router.get("/me", response_model=list[EnrollmentOut])
async def mine(user: CurrentUser) -> list[EnrollmentOut]:
    return await service.mine(user)


@router.get("/me/usage", response_model=list[FeatureUsageOut])
async def my_usage(user: ActiveSubscriber, course: Annotated[CourseContext, Depends(in_course())]) -> list[FeatureUsageOut]:
    """The features of the course the student is working in, with what is left of each limit."""
    return await limits.usage(user, course)


@router.post("/me", response_model=list[EnrollmentOut])
@limiter.limit("10/minute")
async def request_courses(request: Request, body: RequestCoursesIn, user: CurrentUser) -> list[EnrollmentOut]:
    """Ask for more courses; each waits for approval."""
    return await service.request(user, body.courses)


@router.get("", response_model=Page[StaffEnrollmentOut])
async def requests(
    params: Pagination,
    search: SearchQuery = None,
    status: EnrollmentStatus | None = None,
    course: str | None = Query(default=None, pattern=COURSE_KEY_PATTERN),
    actor: dict = Depends(require("enrollments", "read")),  # type: ignore[type-arg]
) -> Page[StaffEnrollmentOut]:
    return await service.staff_page(actor, status, course, search, params)


@router.post("/decide", response_model=DecideOut)
async def decide(body: DecideIn, actor: dict = Depends(require("enrollments", "write"))) -> DecideOut:  # type: ignore[type-arg]
    return await service.decide(actor, body)
