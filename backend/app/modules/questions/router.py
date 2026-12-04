"""Question bank endpoints (platform staff)."""

from typing import Annotated, Any

from fastapi import APIRouter, Depends, Query, Response, status

from app.api.deps import require
from app.core.pagination import Page, Pagination, SearchQuery
from app.domain.questions import Application, Difficulty, QuestionStatus, QuestionType
from app.modules.questions import service
from app.modules.questions.schemas import (
    QuestionIn,
    QuestionOut,
    QuestionRowOut,
    QuestionTypeOut,
    StatusIn,
    TreeComponentOut,
)

router = APIRouter(prefix="/questions", tags=["question bank"])

User = dict[str, Any]
Read = Annotated[User, Depends(require("questions", "read"))]
Write = Annotated[User, Depends(require("questions", "write"))]
Full = Annotated[User, Depends(require("questions", "full"))]
Key = Annotated[str | None, Query(pattern=r"^[a-z][a-z0-9_]{1,39}$")]


@router.get("/types", response_model=list[QuestionTypeOut])
async def question_types(_: Read) -> list[QuestionTypeOut]:
    return service.question_types()


@router.get("/tree", response_model=list[TreeComponentOut])
async def catalogue_tree(_: Read) -> list[TreeComponentOut]:
    """Where a question can be placed: every component, module, area and topic."""
    return await service.tree()


@router.get("", response_model=Page[QuestionRowOut])
async def list_questions(
    _: Read,
    page: Pagination,
    search: SearchQuery = None,
    type: QuestionType | None = None,  # noqa: A002 - mirrors the field name
    component: Key = None,
    module: Key = None,
    area: Key = None,
    topic: Key = None,
    difficulty: Difficulty | None = None,
    status_: Annotated[QuestionStatus | None, Query(alias="status")] = None,
    application: Application | None = None,
) -> Page[QuestionRowOut]:
    query = service.build_filter(
        search=search, qtype=type.value if type else None, component=component, module=module, area=area,
        topic=topic, difficulty=difficulty, status=status_, application=application,
    )
    return await service.list_rows(query, page)


@router.post("", response_model=QuestionOut, status_code=status.HTTP_201_CREATED)
async def create_question(body: QuestionIn, actor: Write) -> QuestionOut:
    return await service.create(actor, body)


@router.get("/{question_id}", response_model=QuestionOut)
async def get_question(question_id: str, _: Read) -> QuestionOut:
    return await service.get(question_id)


@router.put("/{question_id}", response_model=QuestionOut)
async def update_question(question_id: str, body: QuestionIn, actor: Write) -> QuestionOut:
    return await service.update(actor, question_id, body)


@router.patch("/{question_id}/status", response_model=QuestionOut)
async def set_status(question_id: str, body: StatusIn, _: Write) -> QuestionOut:
    return await service.set_status(question_id, body.status)


@router.delete("/{question_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_question(question_id: str, _: Full) -> Response:
    await service.delete(question_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
