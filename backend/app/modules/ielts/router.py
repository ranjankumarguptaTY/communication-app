"""IELTS test prep endpoints. Answering is AI-backed, so it is rate-limited."""

from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query, Request

from app.api.deps import ActiveSubscriber, in_course
from app.core.rate_limit import limiter
from app.modules.enrollments.service import CourseContext
from app.modules.ielts import service
from app.modules.ielts.schemas import IeltsAnswerIn, IeltsAnswerOut, IeltsOverviewOut
from app.modules.practice import rounds
from app.modules.questions.schemas import QuestionView

router = APIRouter(prefix="/ielts", tags=["ielts"])

# Any approved course: the overview shows which sections it opens; each section checks its feature.
Ielts = Annotated[CourseContext, Depends(in_course())]
SectionKey = Annotated[str, Path(pattern=r"^(listening|reading|writing|speaking)$")]


@router.get("", response_model=IeltsOverviewOut)
async def overview(user: ActiveSubscriber, course: Ielts) -> IeltsOverviewOut:
    return await service.overview(user, course)


@router.get("/{section}/next", response_model=QuestionView)
async def next_question(
    section: SectionKey,
    user: ActiveSubscriber,
    course: Ielts,
    skip: Annotated[list[str], Query(max_length=rounds.MAX_SKIPPED)] = [],  # noqa: B006 - FastAPI copies defaults
) -> QuestionView:
    """`skip`: questions the student skipped in this visit, kept out while others remain."""
    return await service.next_question(user, section, course, rounds.skipped_ids(skip))


@router.post("/{section}/answer", response_model=IeltsAnswerOut)
@limiter.limit("30/minute")
async def answer(
    request: Request, section: SectionKey, body: IeltsAnswerIn, user: ActiveSubscriber, course: Ielts
) -> IeltsAnswerOut:
    return await service.answer(user, section, body, course)
