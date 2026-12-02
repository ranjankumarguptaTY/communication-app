"""Institution admin endpoints plus learner-facing mock access."""

from typing import Annotated
from urllib.parse import quote

from fastapi import APIRouter, Query, Response, status

from app.api.deps import ActiveSubscriber, CurrentUser, InstitutionAdmin, SuperAdmin
from app.db.utils import to_object_id
from app.modules.assessments.schemas import SessionOut
from app.modules.institutions import analytics, service
from app.modules.institutions.export import learners_to_xlsx
from app.modules.institutions.schemas import (
    BulkOnboardIn,
    BulkOnboardOut,
    CohortAnalyticsOut,
    CreatedInstitutionOut,
    CreateGroupIn,
    CreateInstitutionIn,
    CreateMockIn,
    GroupMembersIn,
    GroupOut,
    InstitutionOut,
    LearnerReportOut,
    MockOut,
)

router = APIRouter(prefix="/institutions", tags=["institutions"])

XLSX_MEDIA = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
GroupFilter = Annotated[str | None, Query(min_length=24, max_length=24)]


def _group_oid(group_id: str | None):  # noqa: ANN202
    return to_object_id(group_id, "Group") if group_id else None


# ---------- super admin ----------


@router.post("", response_model=CreatedInstitutionOut, status_code=status.HTTP_201_CREATED)
async def create_institution(body: CreateInstitutionIn, _: SuperAdmin) -> CreatedInstitutionOut:
    return await service.create_institution(body)


@router.get("", response_model=list[InstitutionOut])
async def list_institutions(_: SuperAdmin) -> list[InstitutionOut]:
    return await service.list_institutions()


# ---------- institution admin ----------


@router.get("/me", response_model=InstitutionOut)
async def my_institution(admin: InstitutionAdmin) -> InstitutionOut:
    return await service.my_institution(admin)


@router.get("/me/groups", response_model=list[GroupOut])
async def list_groups(admin: InstitutionAdmin) -> list[GroupOut]:
    return await service.list_groups(admin)


@router.post("/me/groups", response_model=GroupOut, status_code=status.HTTP_201_CREATED)
async def create_group(body: CreateGroupIn, admin: InstitutionAdmin) -> GroupOut:
    return await service.create_group(admin, body.name)


@router.delete("/me/groups/{group_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_group(group_id: str, admin: InstitutionAdmin) -> Response:
    await service.delete_group(admin, group_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/me/groups/{group_id}/members", status_code=status.HTTP_204_NO_CONTENT)
async def add_members(group_id: str, body: GroupMembersIn, admin: InstitutionAdmin) -> Response:
    await service.add_members(admin, group_id, body.user_ids)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/me/groups/{group_id}/members/remove", status_code=status.HTTP_204_NO_CONTENT)
async def remove_members(group_id: str, body: GroupMembersIn, admin: InstitutionAdmin) -> Response:
    await service.remove_members(admin, group_id, body.user_ids)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/me/learners/bulk", response_model=BulkOnboardOut)
async def bulk_onboard(body: BulkOnboardIn, admin: InstitutionAdmin) -> BulkOnboardOut:
    return await service.bulk_onboard(admin, body)


@router.get("/me/analytics", response_model=CohortAnalyticsOut)
async def cohort_analytics(admin: InstitutionAdmin, group_id: GroupFilter = None) -> CohortAnalyticsOut:
    return await analytics.cohort(service.institution_of(admin), _group_oid(group_id))


@router.get("/me/learners", response_model=LearnerReportOut)
async def learner_report(admin: InstitutionAdmin, group_id: GroupFilter = None) -> LearnerReportOut:
    return await analytics.learner_report(service.institution_of(admin), _group_oid(group_id))


@router.get("/me/learners/export")
async def export_learners(admin: InstitutionAdmin, group_id: GroupFilter = None) -> Response:
    institution = await service.my_institution(admin)
    report = await analytics.learner_report(service.institution_of(admin), _group_oid(group_id))
    content = learners_to_xlsx(report, f"{institution.name} — learner report")
    filename = quote(f"{institution.name}-learners.xlsx")
    return Response(
        content=content,
        media_type=XLSX_MEDIA,
        headers={"Content-Disposition": f"attachment; filename*=UTF-8''{filename}"},
    )


@router.get("/me/mocks", response_model=list[MockOut])
async def list_mocks(admin: InstitutionAdmin) -> list[MockOut]:
    return await service.list_mocks(admin)


@router.post("/me/mocks", response_model=MockOut, status_code=status.HTTP_201_CREATED)
async def create_mock(body: CreateMockIn, admin: InstitutionAdmin) -> MockOut:
    return await service.create_mock(admin, body)


# ---------- learner ----------


@router.get("/mocks/assigned", response_model=list[MockOut])
async def assigned_mocks(user: CurrentUser) -> list[MockOut]:
    return await service.available_mocks(user)


@router.post("/mocks/{mock_id}/start", response_model=SessionOut)
async def start_mock(mock_id: str, user: ActiveSubscriber) -> SessionOut:
    return await service.start_mock(user, mock_id)
