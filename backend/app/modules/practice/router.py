"""Practice endpoints: modules, exercises, submissions, progress."""

from typing import Annotated

from fastapi import APIRouter, Query, Request

from app.api.deps import ActiveSubscriber, CurrentUser
from app.core.rate_limit import AI_LIMIT, limiter
from app.modules.practice import service
from app.modules.practice.schemas import (
    AttemptListOut,
    ExerciseOut,
    ModuleOut,
    PracticeResultOut,
    ProgressOut,
    SubmitIn,
)

router = APIRouter(prefix="/practice", tags=["practice"])


@router.get("/modules", response_model=list[ModuleOut])
async def list_modules(_: CurrentUser) -> list[ModuleOut]:
    return service.list_modules()


@router.get("/progress", response_model=list[ProgressOut])
async def progress(user: CurrentUser) -> list[ProgressOut]:
    return await service.progress_overview(user["_id"])


@router.get("/history", response_model=AttemptListOut)
async def history(
    user: CurrentUser,
    module: Annotated[str | None, Query(max_length=40)] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
) -> AttemptListOut:
    return AttemptListOut(items=await service.history(user["_id"], module, limit))


@router.get("/{module_key}/next", response_model=ExerciseOut)
async def next_exercise(module_key: str, user: ActiveSubscriber) -> ExerciseOut:
    return await service.next_exercise(user, module_key)


@router.post("/{module_key}/submit", response_model=PracticeResultOut)
@limiter.limit(AI_LIMIT)
async def submit(request: Request, module_key: str, body: SubmitIn, user: ActiveSubscriber) -> PracticeResultOut:
    return await service.submit_practice(user, module_key, body)
