"""Branches: the public list for registration, and admin management."""

from fastapi import APIRouter, Depends, Response, status

from app.api.deps import require
from app.core.pagination import Page, Pagination, SearchQuery
from app.modules.branches import service
from app.modules.branches.schemas import BranchIn, BranchOut, BranchUpdateIn

router = APIRouter(prefix="/branches", tags=["branches"])


@router.get("/options", response_model=list[str])
async def branch_options() -> list[str]:
    """Public: the branches a student can pick on the registration form."""
    return await service.options()


@router.get("", response_model=Page[BranchOut], dependencies=[Depends(require("branches", "read"))])
async def list_branches(page: Pagination, search: SearchQuery = None) -> Page[BranchOut]:
    return await service.list_page(search, page)


@router.post(
    "", response_model=BranchOut, status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require("branches", "write"))],
)
async def create_branch(body: BranchIn) -> BranchOut:
    return await service.create(body)


@router.patch("/{branch_id}", response_model=BranchOut, dependencies=[Depends(require("branches", "write"))])
async def update_branch(branch_id: str, body: BranchUpdateIn) -> BranchOut:
    return await service.update(branch_id, body)


@router.delete(
    "/{branch_id}", status_code=status.HTTP_204_NO_CONTENT, dependencies=[Depends(require("branches", "full"))]
)
async def delete_branch(branch_id: str) -> Response:
    await service.delete(branch_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
