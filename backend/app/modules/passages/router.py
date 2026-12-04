"""Passage endpoints - part of the question bank, so guarded by `questions`."""

from typing import Annotated, Any

from fastapi import APIRouter, Depends, Response, status

from app.api.deps import require
from app.core.pagination import Page, Pagination, SearchQuery
from app.modules.passages import service
from app.modules.passages.schemas import PassageIn, PassageOptionOut, PassageOut

router = APIRouter(prefix="/passages", tags=["question bank"])

User = dict[str, Any]
Read = Annotated[User, Depends(require("questions", "read"))]
Write = Annotated[User, Depends(require("questions", "write"))]
Full = Annotated[User, Depends(require("questions", "full"))]


@router.get("", response_model=Page[PassageOut])
async def list_passages(_: Read, page: Pagination, search: SearchQuery = None) -> Page[PassageOut]:
    return await service.list_page(search, page)


@router.get("/options", response_model=list[PassageOptionOut])
async def passage_options(_: Read, search: SearchQuery = None) -> list[PassageOptionOut]:
    return await service.options(search)


@router.post("", response_model=PassageOut, status_code=status.HTTP_201_CREATED)
async def create_passage(body: PassageIn, actor: Write) -> PassageOut:
    return await service.create(actor, body)


@router.get("/{passage_id}", response_model=PassageOut)
async def get_passage(passage_id: str, _: Read) -> PassageOut:
    return await service.get(passage_id)


@router.put("/{passage_id}", response_model=PassageOut)
async def update_passage(passage_id: str, body: PassageIn, _: Write) -> PassageOut:
    return await service.update(passage_id, body)


@router.delete("/{passage_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_passage(passage_id: str, _: Full) -> Response:
    await service.delete(passage_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
