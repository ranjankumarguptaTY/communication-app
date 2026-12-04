"""Read-through cache of courses: needed on most student requests (course access checks)."""

import time
from dataclasses import asdict
from typing import Any

from app.domain.courses import FEATURES_BY_KEY, LEGACY_AREAS, PERIODS, CourseDef, FeatureGrant
from app.modules.courses import repository

TTL_SECONDS = 30.0

_cache: dict[str, CourseDef] | None = None
_loaded_at = 0.0


def grants_from(doc: dict[str, Any]) -> tuple[FeatureGrant, ...]:
    """The course's feature grants; a course saved before features gets them from its areas."""
    if "features" not in doc:
        keys = [f for area in doc.get("areas", []) for f in LEGACY_AREAS.get(area, ())]
        return tuple(FeatureGrant(k) for k in dict.fromkeys(keys))
    grants = []
    for g in doc["features"]:
        if g.get("feature") in FEATURES_BY_KEY:
            period = g.get("period") if g.get("period") in PERIODS else "week"
            grants.append(FeatureGrant(g["feature"], g.get("limit"), period))
    return tuple(grants)


def from_doc(doc: dict[str, Any]) -> CourseDef:
    return CourseDef(
        key=doc["key"],
        title=doc["title"],
        description=doc.get("description", ""),
        features=grants_from(doc),
        question_pools=tuple(doc.get("question_pools", [])),
        open_for_registration=doc.get("open_for_registration", True),
        active=doc.get("active", True),
        order=doc.get("order", 0),
    )


def to_doc(course: CourseDef) -> dict[str, Any]:
    data = asdict(course)
    return {**data, "features": [asdict(g) for g in course.features], "question_pools": list(course.question_pools)}


def invalidate() -> None:
    global _cache
    _cache = None


async def courses() -> dict[str, CourseDef]:
    """Every course by key, active or not, in display order."""
    global _cache, _loaded_at
    if _cache is None or time.monotonic() - _loaded_at > TTL_SECONDS:
        _cache = {doc["key"]: from_doc(doc) for doc in await repository.all_courses()}
        _loaded_at = time.monotonic()
    return _cache


async def get(key: str) -> CourseDef | None:
    return (await courses()).get(key)


async def keys() -> set[str]:
    return set(await courses())
