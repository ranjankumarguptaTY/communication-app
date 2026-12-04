"""Practice on the question bank. Answering is AI-backed, so it is rate-limited."""

from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query, Request

from app.api.deps import ActiveSubscriber, in_course, within_limit
from app.core.rate_limit import limiter
from app.modules.enrollments.service import CourseContext
from app.modules.practice import bank, rounds
from app.modules.questions.schemas import QuestionView

router = APIRouter(prefix="/practice/bank", tags=["practice"])

ModuleKey = Annotated[str, Path(pattern=r"^[a-z][a-z0-9_]{1,39}$")]
Practice = Annotated[CourseContext, Depends(in_course("practice"))]
PracticeAnswer = Annotated[CourseContext, Depends(within_limit("practice"))]


@router.get("", response_model=bank.OverviewOut)
async def overview(user: ActiveSubscriber, course: Practice) -> bank.OverviewOut:
    return await bank.overview(user, course.pools, course.course.key if course.course else "")


@router.get("/{module_key}/next", response_model=QuestionView)
async def next_question(
    module_key: ModuleKey,
    user: ActiveSubscriber,
    course: PracticeAnswer,
    skip: Annotated[list[str], Query(max_length=rounds.MAX_SKIPPED)] = [],  # noqa: B006 - FastAPI copies defaults
) -> QuestionView:
    """`skip`: questions the student skipped in this visit, kept out while others remain."""
    return await bank.next_question(user, module_key, course.pools, rounds.skipped_ids(skip))


@router.post("/{module_key}/answer", response_model=bank.PracticeAnswerOut)
@limiter.limit("30/minute")
async def answer(
    request: Request, module_key: ModuleKey, body: bank.PracticeAnswerIn, user: ActiveSubscriber, course: PracticeAnswer
) -> bank.PracticeAnswerOut:
    return await bank.answer(user, module_key, body, course.pools, course.key)
