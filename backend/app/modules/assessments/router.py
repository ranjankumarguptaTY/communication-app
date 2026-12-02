"""Assessment endpoints."""

from typing import Annotated

from fastapi import APIRouter, Query, Request

from app.api.deps import ActiveSubscriber, CurrentUser
from app.core.rate_limit import AI_LIMIT, limiter
from app.modules.assessments import service
from app.modules.assessments.schemas import (
    AnswerAckOut,
    SessionKind,
    SessionOut,
    SessionResultOut,
    SessionSummaryOut,
)
from app.modules.practice.schemas import SubmitIn

router = APIRouter(prefix="/assessments", tags=["assessments"])


@router.get("", response_model=list[SessionSummaryOut])
async def history(
    user: CurrentUser,
    kind: SessionKind | None = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
) -> list[SessionSummaryOut]:
    return await service.history(user, kind, limit)


@router.post("/module/{module_key}/start", response_model=SessionOut)
async def start_module(module_key: str, user: ActiveSubscriber) -> SessionOut:
    return await service.start_module_assessment(user, module_key)


@router.post("/aps/start", response_model=SessionOut)
async def start_aps(user: ActiveSubscriber) -> SessionOut:
    return await service.start_aps(user)


@router.get("/{session_id}", response_model=SessionOut)
async def get_session(session_id: str, user: CurrentUser) -> SessionOut:
    return await service.get_session(user, session_id)


@router.post("/{session_id}/answer", response_model=AnswerAckOut)
@limiter.limit(AI_LIMIT)
async def answer(request: Request, session_id: str, body: SubmitIn, user: ActiveSubscriber) -> AnswerAckOut:
    return await service.answer(user, session_id, body)


@router.post("/{session_id}/complete", response_model=SessionResultOut)
async def complete(session_id: str, user: CurrentUser) -> SessionResultOut:
    return await service.complete(user, session_id)


@router.get("/{session_id}/result", response_model=SessionResultOut)
async def result(session_id: str, user: CurrentUser) -> SessionResultOut:
    return await service.result(user, session_id)
