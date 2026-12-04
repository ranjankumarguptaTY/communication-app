"""Organisation endpoints.

Each endpoint states the feature and level it needs; see app/domain/permissions.py.
"""

from typing import Annotated, Any
from urllib.parse import quote

from fastapi import APIRouter, Depends, Query, Response, status

from app.api.deps import CurrentUser, require
from app.core.pagination import Page, Pagination, SearchQuery
from app.db.utils import to_object_id
from app.domain.students import Level as StudentLevel
from app.modules.institutions import analytics, service
from app.modules.institutions.export import learners_to_xlsx
from app.modules.institutions.schemas import (
    AppliedRuleOut,
    BulkOnboardIn,
    BulkOnboardOut,
    CohortAnalyticsOut,
    CreatedInstitutionOut,
    CreateGroupIn,
    CreateInstitutionIn,
    FacetsOut,
    GroupMembersIn,
    GroupOut,
    GroupRuleUpdateIn,
    InstitutionOut,
    LearnerProfileIn,
    LearnerRowOut,
    WaitingStudentOut,
)

router = APIRouter(prefix="/institutions", tags=["organisations"])

User = dict[str, Any]
OrgsRead = Annotated[User, Depends(require("organizations", "read"))]
OrgsWrite = Annotated[User, Depends(require("organizations", "write"))]
AnalyticsRead = Annotated[User, Depends(require("analytics", "read"))]
GroupsRead = Annotated[User, Depends(require("groups", "read"))]
GroupsWrite = Annotated[User, Depends(require("groups", "write"))]
GroupsFull = Annotated[User, Depends(require("groups", "full"))]
LearnersRead = Annotated[User, Depends(require("learners", "read"))]
LearnersWrite = Annotated[User, Depends(require("learners", "write"))]

XLSX_MEDIA = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
GroupFilter = Annotated[str | None, Query(min_length=24, max_length=24)]


def _group_oid(group_id: str | None):  # noqa: ANN202
    return to_object_id(group_id, "Group") if group_id else None


# ---------- organisations (platform) ----------


@router.post("", response_model=CreatedInstitutionOut, status_code=status.HTTP_201_CREATED)
async def create_institution(body: CreateInstitutionIn, _: OrgsWrite) -> CreatedInstitutionOut:
    return await service.create_institution(body)


@router.get("", response_model=Page[InstitutionOut])
async def list_institutions(_: OrgsRead, page: Pagination, search: SearchQuery = None) -> Page[InstitutionOut]:
    return await service.list_institutions(search, page)


# ---------- the caller's own organisation ----------


@router.get("/me", response_model=InstitutionOut)
async def my_institution(actor: CurrentUser) -> InstitutionOut:
    return await service.my_institution(actor)


@router.get("/me/groups", response_model=Page[GroupOut])
async def list_groups(actor: GroupsRead, page: Pagination, search: SearchQuery = None) -> Page[GroupOut]:
    return await service.list_groups(actor, search, page)


@router.post("/me/groups", response_model=GroupOut, status_code=status.HTTP_201_CREATED)
async def create_group(body: CreateGroupIn, actor: GroupsWrite) -> GroupOut:
    return await service.create_group(actor, body)


@router.get("/me/groups/waiting", response_model=Page[WaitingStudentOut])
async def waiting_for_batch(actor: GroupsRead, page: Pagination) -> Page[WaitingStudentOut]:
    """New students whose branch and year match more than one batch: staff pick one."""
    return await service.waiting_for_batch(actor, page)


@router.put("/me/groups/{group_id}/rule", response_model=GroupOut)
async def set_group_rule(group_id: str, body: GroupRuleUpdateIn, actor: GroupsWrite) -> GroupOut:
    return await service.set_group_rule(actor, group_id, body)


@router.post("/me/groups/{group_id}/apply-rule", response_model=AppliedRuleOut)
async def apply_group_rule(group_id: str, actor: GroupsWrite) -> AppliedRuleOut:
    """Adds students who are in no batch and fit the rule."""
    return await service.apply_group_rule(actor, group_id)


@router.delete("/me/groups/{group_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_group(group_id: str, actor: GroupsFull) -> Response:
    await service.delete_group(actor, group_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/me/groups/{group_id}/members", status_code=status.HTTP_204_NO_CONTENT)
async def add_members(group_id: str, body: GroupMembersIn, actor: GroupsWrite) -> Response:
    await service.add_members(actor, group_id, body.user_ids)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/me/groups/{group_id}/members/remove", status_code=status.HTTP_204_NO_CONTENT)
async def remove_members(group_id: str, body: GroupMembersIn, actor: GroupsWrite) -> Response:
    await service.remove_members(actor, group_id, body.user_ids)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/me/learners/bulk", response_model=BulkOnboardOut)
async def bulk_onboard(body: BulkOnboardIn, actor: LearnersWrite) -> BulkOnboardOut:
    return await service.bulk_onboard(actor, body)


@router.get("/me/analytics", response_model=CohortAnalyticsOut)
async def cohort_analytics(actor: AnalyticsRead, group_id: GroupFilter = None) -> CohortAnalyticsOut:
    return await analytics.cohort(await service.org_of(actor), _group_oid(group_id))


@router.get("/me/learners", response_model=Page[LearnerRowOut])
async def learner_report(
    actor: LearnersRead,
    page: Pagination,
    search: SearchQuery = None,
    group_id: GroupFilter = None,
    passout_year: Annotated[int | None, Query(ge=2000, le=2100)] = None,
    branch: Annotated[str | None, Query(max_length=60)] = None,
    level: StudentLevel | None = None,
) -> Page[LearnerRowOut]:
    filters = {
        k: v for k, v in (("passout_year", passout_year), ("branch", branch), ("level", level)) if v is not None
    }
    return await analytics.learner_page(await service.org_of(actor), _group_oid(group_id), search, page, filters)


@router.get("/me/learners/facets", response_model=FacetsOut)
async def learner_facets(actor: LearnersRead) -> FacetsOut:
    return await service.facets(actor)


@router.patch("/me/learners/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def update_learner(user_id: str, body: LearnerProfileIn, actor: LearnersWrite) -> Response:
    await service.update_learner_profile(actor, user_id, body)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/me/learners/export")
async def export_learners(actor: LearnersRead, group_id: GroupFilter = None) -> Response:
    institution = await service.my_institution(actor)
    rows = await analytics.learner_export_rows(await service.org_of(actor), _group_oid(group_id))
    content = learners_to_xlsx(rows, f"{institution.name} - learner report")
    filename = quote(f"{institution.name}-learners.xlsx")
    return Response(
        content=content,
        media_type=XLSX_MEDIA,
        headers={"Content-Disposition": f"attachment; filename*=UTF-8''{filename}"},
    )
