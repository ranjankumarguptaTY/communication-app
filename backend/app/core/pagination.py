"""Shared pagination and search for list endpoints.

Every endpoint that can return an unbounded number of rows takes `Pagination`
(page/size, size capped at MAX_PAGE_SIZE) and returns `Page[T]`.
"""

import math
import re
from dataclasses import dataclass
from typing import Annotated, Any, Generic, TypeVar

from fastapi import Depends, Query
from pydantic import BaseModel

T = TypeVar("T")

DEFAULT_PAGE_SIZE = 20
MAX_PAGE_SIZE = 100
MAX_PAGE = 10_000


@dataclass(frozen=True, slots=True)
class PageParams:
    page: int = 1
    size: int = DEFAULT_PAGE_SIZE

    @property
    def skip(self) -> int:
        return (self.page - 1) * self.size


def page_params(
    page: Annotated[int, Query(ge=1, le=MAX_PAGE)] = 1,
    size: Annotated[int, Query(ge=1, le=MAX_PAGE_SIZE)] = DEFAULT_PAGE_SIZE,
) -> PageParams:
    return PageParams(page=page, size=size)


Pagination = Annotated[PageParams, Depends(page_params)]
SearchQuery = Annotated[str | None, Query(max_length=80)]


class Page(BaseModel, Generic[T]):
    items: list[T]
    total: int
    page: int
    size: int
    pages: int

    @classmethod
    def build(cls, items: list[T], total: int, params: PageParams) -> "Page[T]":
        return cls(
            items=items,
            total=total,
            page=params.page,
            size=params.size,
            pages=max(1, math.ceil(total / params.size)) if params.size else 1,
        )


def search_filter(text: str | None, fields: tuple[str, ...]) -> dict[str, Any]:
    """Case-insensitive contains-match over `fields`. Input is escaped, so it can
    never become a regex or a query operator."""
    if not text or not text.strip():
        return {}
    pattern = re.escape(text.strip()[:80])
    return {"$or": [{field: {"$regex": pattern, "$options": "i"}} for field in fields]}
