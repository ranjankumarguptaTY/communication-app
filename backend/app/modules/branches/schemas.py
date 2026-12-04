"""Branch request/response models."""

from datetime import datetime

from pydantic import BaseModel

from app.domain.branches import BranchName


class BranchOut(BaseModel):
    id: str
    name: str
    active: bool
    created_at: datetime


class BranchIn(BaseModel):
    name: BranchName


class BranchUpdateIn(BaseModel):
    name: BranchName | None = None
    active: bool | None = None
