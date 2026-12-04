"""Staff endpoints. Which permission applies (`platform_staff` or `staff`) depends on
whether the caller works for the platform or for one organisation, so the check
happens in the service."""

from typing import Annotated

from fastapi import APIRouter, Query, status

from app.api.deps import CurrentUser
from app.core.pagination import Page, Pagination, SearchQuery
from app.domain.permissions import ManagementRole
from app.modules.staff import service
from app.modules.staff.schemas import (
    OrgOptionOut,
    OrgTarget,
    StaffCreatedOut,
    StaffCreateIn,
    StaffOut,
    StaffUpdateIn,
)

router = APIRouter(prefix="/staff", tags=["staff"])


@router.get("", response_model=Page[StaffOut])
async def list_staff(
    actor: CurrentUser,
    page: Pagination,
    search: SearchQuery = None,
    role: ManagementRole | None = None,
    organization: Annotated[OrgTarget | None, Query()] = None,
) -> Page[StaffOut]:
    return await service.list_staff(actor, organization, role, search, page)


@router.post("", response_model=StaffCreatedOut, status_code=status.HTTP_201_CREATED)
async def create_staff(body: StaffCreateIn, actor: CurrentUser) -> StaffCreatedOut:
    return await service.create_staff(actor, body)


@router.patch("/{user_id}", response_model=StaffOut)
async def update_staff(user_id: str, body: StaffUpdateIn, actor: CurrentUser) -> StaffOut:
    return await service.update_staff(actor, user_id, body)


@router.get("/organizations", response_model=list[OrgOptionOut])
async def organization_options(actor: CurrentUser, search: SearchQuery = None) -> list[OrgOptionOut]:
    return await service.organization_options(actor, search)
