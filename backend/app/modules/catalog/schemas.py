"""Catalogue request/response schemas."""

from typing import Annotated

from pydantic import BaseModel, Field, StringConstraints, field_validator

from app.domain.catalog import KEY_PATTERN, Dimension

CatalogKey = Annotated[str, StringConstraints(strip_whitespace=True, pattern=KEY_PATTERN)]
Title = Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=60)]
Description = Annotated[str, StringConstraints(strip_whitespace=True, max_length=300)]
Tag = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=30)]
Order = Annotated[int, Field(ge=0, le=9999)]


def _unique_dimensions(value: list[Dimension] | None) -> list[Dimension] | None:
    if value is None:
        return None
    seen: list[Dimension] = []
    for dimension in value:
        if dimension not in seen:
            seen.append(dimension)
    return seen


def _unique_tags(value: list[str] | None) -> list[str] | None:
    if value is None:
        return None
    seen: dict[str, str] = {}
    for tag in value:
        seen.setdefault(tag.lower(), tag)
    return list(seen.values())


class TopicIn(BaseModel):
    key: CatalogKey
    title: Title


class AreaIn(BaseModel):
    key: CatalogKey
    title: Title
    topics: Annotated[list[TopicIn], Field(max_length=40)] = []

    @field_validator("topics")
    @classmethod
    def _unique_topics(cls, value: list[TopicIn]) -> list[TopicIn]:
        keys = [t.key for t in value]
        if len(set(keys)) != len(keys):
            raise ValueError("Topic keys must be unique within an area.")
        return value


def _unique_areas(value: list[AreaIn] | None) -> list[AreaIn] | None:
    if value is not None and len({a.key for a in value}) != len(value):
        raise ValueError("Area keys must be unique within a module.")
    return value


Areas = Annotated[list[AreaIn], Field(max_length=40)]


# ---------- skills ----------


class SkillCreateIn(BaseModel):
    key: CatalogKey
    title: Title
    description: Description = ""
    order: Order = 0


class SkillUpdateIn(BaseModel):
    title: Title | None = None
    description: Description | None = None
    order: Order | None = None
    active: bool | None = None


# ---------- modules ----------


class ModuleCreateIn(BaseModel):
    key: CatalogKey
    skill: CatalogKey
    title: Title
    description: Description = ""
    tags: Annotated[list[Tag], Field(max_length=6)] = []
    dimensions: Annotated[list[Dimension], Field(min_length=1, max_length=8)]
    order: Order = 0
    areas: Areas = []

    _dims = field_validator("dimensions")(_unique_dimensions)
    _tags = field_validator("tags")(_unique_tags)
    _areas = field_validator("areas")(_unique_areas)


class ModuleUpdateIn(BaseModel):
    """`key` is fixed once created: questions and progress are stored against it."""

    skill: CatalogKey | None = None
    title: Title | None = None
    description: Description | None = None
    tags: Annotated[list[Tag], Field(max_length=6)] | None = None
    dimensions: Annotated[list[Dimension], Field(min_length=1, max_length=8)] | None = None
    order: Order | None = None
    active: bool | None = None
    areas: Areas | None = None

    _dims = field_validator("dimensions")(_unique_dimensions)
    _tags = field_validator("tags")(_unique_tags)
    _areas = field_validator("areas")(_unique_areas)


# ---------- responses ----------


class SkillOut(BaseModel):
    key: str
    title: str
    description: str
    order: int


class ModuleOut(BaseModel):
    key: str
    skill: str
    title: str
    description: str
    tags: list[str]
    dimensions: list[str]
    order: int
    areas: list[AreaIn] = []


class CatalogSkillOut(SkillOut):
    modules: list[ModuleOut]


class CatalogOut(BaseModel):
    """What learners and the public site see: published skills and modules only."""

    skills: list[CatalogSkillOut]
    module_count: int
    dimensions: list[str]


class AdminModuleOut(ModuleOut):
    active: bool
    question_count: int  # approved questions in the bank
    in_use: bool


class AdminSkillOut(SkillOut):
    active: bool
    modules: list[AdminModuleOut]


class AdminCatalogOut(BaseModel):
    skills: list[AdminSkillOut]
    dimensions: list[str]
    min_questions_to_publish: int
    uncovered_dimensions: list[str]
