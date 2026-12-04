"""Catalogue endpoints.

`GET /catalog` is public (the marketing site lists modules before sign-in) and
returns published items only. Management needs the `catalog` permission:
read to view drafts, write to create and edit, full to delete.
"""

from typing import Annotated, Any

from fastapi import APIRouter, Depends, Path

from app.api.deps import require
from app.domain.catalog import KEY_PATTERN
from app.modules.catalog import service
from app.modules.catalog.schemas import (
    AdminCatalogOut,
    CatalogOut,
    ModuleCreateIn,
    ModuleUpdateIn,
    SkillCreateIn,
    SkillUpdateIn,
)

router = APIRouter(prefix="/catalog", tags=["catalog"])

KeyPath = Annotated[str, Path(pattern=KEY_PATTERN)]
CatalogRead = Annotated[dict[str, Any], Depends(require("catalog", "read"))]
CatalogWrite = Annotated[dict[str, Any], Depends(require("catalog", "write"))]
CatalogFull = Annotated[dict[str, Any], Depends(require("catalog", "full"))]


@router.get("", response_model=CatalogOut)
async def public_catalog() -> CatalogOut:
    return await service.public_catalog()


@router.get("/admin", response_model=AdminCatalogOut)
async def admin_catalog(_: CatalogRead) -> AdminCatalogOut:
    return await service.admin_catalog()


@router.post("/skills", response_model=AdminCatalogOut, status_code=201)
async def create_skill(body: SkillCreateIn, _: CatalogWrite) -> AdminCatalogOut:
    return await service.create_skill(body)


@router.patch("/skills/{key}", response_model=AdminCatalogOut)
async def update_skill(key: KeyPath, body: SkillUpdateIn, _: CatalogWrite) -> AdminCatalogOut:
    return await service.update_skill(key, body)


@router.delete("/skills/{key}", response_model=AdminCatalogOut)
async def delete_skill(key: KeyPath, _: CatalogFull) -> AdminCatalogOut:
    return await service.delete_skill(key)


@router.post("/modules", response_model=AdminCatalogOut, status_code=201)
async def create_module(body: ModuleCreateIn, _: CatalogWrite) -> AdminCatalogOut:
    return await service.create_module(body)


@router.patch("/modules/{key}", response_model=AdminCatalogOut)
async def update_module(key: KeyPath, body: ModuleUpdateIn, _: CatalogWrite) -> AdminCatalogOut:
    return await service.update_module(key, body)


@router.delete("/modules/{key}", response_model=AdminCatalogOut)
async def delete_module(key: KeyPath, _: CatalogFull) -> AdminCatalogOut:
    return await service.delete_module(key)
