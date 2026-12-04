"""Permission-matrix schemas."""

from pydantic import BaseModel, Field

from app.domain.permissions import Level, ManagementRole, Scope


class FeatureOut(BaseModel):
    key: str
    label: str
    description: str
    scope: Scope
    levels: list[Level]


class RoleGrantsOut(BaseModel):
    role: ManagementRole
    grants: dict[str, Level]


class AccessMatrixOut(BaseModel):
    features: list[FeatureOut]
    roles: list[RoleGrantsOut]


class RoleGrantsIn(BaseModel):
    grants: dict[str, Level] = Field(min_length=1, max_length=50)
