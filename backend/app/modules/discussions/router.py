"""AI group discussion endpoints (the student's own discussions only)."""

from typing import Annotated

from fastapi import APIRouter, Depends, Request

from app.api.deps import ActiveSubscriber, CurrentUser, in_course, within_limit
from app.modules.enrollments.service import CourseContext
from app.core.pagination import Page, Pagination
from app.core.rate_limit import AI_LIMIT, limiter
from app.modules.discussions import service
from app.modules.discussions.schemas import (
    DiscussionOptionsOut,
    DiscussionOut,
    DiscussionSummaryOut,
    StartDiscussionIn,
    TurnIn,
)

router = APIRouter(prefix="/discussions", tags=["discussions"])
InterviewPrep = Annotated[CourseContext, Depends(in_course("group_discussion"))]
NewSession = Annotated[CourseContext, Depends(within_limit("group_discussion"))]


@router.get("/options", response_model=DiscussionOptionsOut)
async def options(_: CurrentUser) -> DiscussionOptionsOut:
    return service.options()


@router.get("", response_model=Page[DiscussionSummaryOut])
async def history(user: CurrentUser, params: Pagination) -> Page[DiscussionSummaryOut]:
    return await service.history(user, params)


@router.post("", response_model=DiscussionOut, status_code=201)
@limiter.limit("10/minute")
async def start(request: Request, body: StartDiscussionIn, user: ActiveSubscriber, course: NewSession) -> DiscussionOut:
    return await service.start(user, body, course.key)


@router.get("/{discussion_id}", response_model=DiscussionOut)
async def get(discussion_id: str, user: CurrentUser) -> DiscussionOut:
    return await service.get(user, discussion_id)


@router.post("/{discussion_id}/turns", response_model=DiscussionOut)
@limiter.limit(AI_LIMIT)
async def turn(request: Request, discussion_id: str, body: TurnIn, user: ActiveSubscriber, _course: InterviewPrep) -> DiscussionOut:
    return await service.turn(user, discussion_id, body)


@router.post("/{discussion_id}/finish", response_model=DiscussionOut)
@limiter.limit(AI_LIMIT)
async def finish(request: Request, discussion_id: str, user: ActiveSubscriber, _course: InterviewPrep) -> DiscussionOut:
    return await service.finish(user, discussion_id)
