"""Permission matrix endpoints. Only the super admin can read or change who may do what."""

from fastapi import APIRouter

from app.api.deps import SuperAdmin
from app.domain.permissions import ManagementRole
from app.modules.access import service
from app.modules.access.schemas import AccessMatrixOut, RoleGrantsIn

router = APIRouter(prefix="/access", tags=["access"])


@router.get("/matrix", response_model=AccessMatrixOut)
async def get_matrix(_: SuperAdmin) -> AccessMatrixOut:
    return await service.matrix_out()


@router.put("/matrix/{role}", response_model=AccessMatrixOut)
async def update_role(role: ManagementRole, body: RoleGrantsIn, _: SuperAdmin) -> AccessMatrixOut:
    return await service.update_role(role, dict(body.grants))
