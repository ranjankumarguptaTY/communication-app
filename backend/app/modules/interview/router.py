"""AI HR interview endpoints."""

from typing import Annotated

from fastapi import APIRouter, Depends, Path, Request

from app.api.deps import ActiveSubscriber, CurrentUser, in_course, within_limit
from app.modules.enrollments.service import CourseContext
from app.core.pagination import Page, Pagination
from app.core.rate_limit import AI_LIMIT, limiter
from app.modules.interview import service
from app.modules.interview.schemas import (
    AnswerIn,
    InterviewOptionsOut,
    InterviewOut,
    InterviewSummaryOut,
    StartInterviewIn,
)

router = APIRouter(prefix="/interviews", tags=["interviews"])
InterviewPrep = Annotated[CourseContext, Depends(in_course("hr_interview"))]
NewSession = Annotated[CourseContext, Depends(within_limit("hr_interview"))]


@router.get("/options", response_model=InterviewOptionsOut)
async def options(_: CurrentUser) -> InterviewOptionsOut:
    return service.options()


@router.get("", response_model=Page[InterviewSummaryOut])
async def history(user: CurrentUser, params: Pagination) -> Page[InterviewSummaryOut]:
    return await service.history(user, params)


@router.post("", response_model=InterviewOut)
@limiter.limit("10/minute")
async def start(request: Request, body: StartInterviewIn, user: ActiveSubscriber, course: NewSession) -> InterviewOut:
    return await service.start(user, body, course.key)


@router.get("/{interview_id}", response_model=InterviewOut)
async def get(interview_id: str, user: CurrentUser) -> InterviewOut:
    return await service.get(user, interview_id)


@router.post("/{interview_id}/answers/{index}", response_model=InterviewOut)
@limiter.limit(AI_LIMIT)
async def answer(
    request: Request,
    interview_id: str,
    index: Annotated[int, Path(ge=0, le=20)],
    body: AnswerIn,
    user: ActiveSubscriber, _course: InterviewPrep,
) -> InterviewOut:
    return await service.answer(user, interview_id, index, body)


@router.post("/{interview_id}/finish", response_model=InterviewOut)
async def finish(interview_id: str, user: ActiveSubscriber, _course: InterviewPrep) -> InterviewOut:
    return await service.finish(user, interview_id)
