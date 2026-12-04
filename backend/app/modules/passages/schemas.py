"""Passage (TF `Paragraph`) schemas: a reading text several questions can share."""

from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, Field, StringConstraints

MediaToken = Annotated[str, StringConstraints(pattern=r"^[A-Za-z0-9_-]{16,64}$")]


class PassageIn(BaseModel):
    title: Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=200)]
    text: Annotated[str, StringConstraints(strip_whitespace=True, min_length=20, max_length=20000)]
    image_ids: Annotated[list[MediaToken], Field(max_length=5)] = []


class PassageOut(PassageIn):
    id: str
    question_count: int = 0
    created_at: datetime
    updated_at: datetime


class PassageOptionOut(BaseModel):
    id: str
    title: str
