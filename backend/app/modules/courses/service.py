"""Courses: admin management, the public list for registration, seeding."""

from app.core.errors import NotFoundError, ValidationAppError
from dataclasses import asdict

from app.domain.courses import DEFAULT_COURSES, FEATURES, FEATURES_BY_KEY, CourseDef, FeatureGrant
from app.modules.courses import registry, repository
from app.modules.courses.schemas import (
    CourseIn,
    CourseOut,
    CoursesOut,
    CourseUpdateIn,
    FeatureGrantModel,
    FeatureInfoOut,
    OpenCourseOut,
)


def to_out(course: CourseDef) -> CourseOut:
    return CourseOut(
        key=course.key, title=course.title, description=course.description,
        features=[FeatureGrantModel(**asdict(g)) for g in course.features],
        question_pools=list(course.question_pools), open_for_registration=course.open_for_registration,
        active=course.active, order=course.order,
    )


async def list_all() -> CoursesOut:
    return CoursesOut(
        courses=[to_out(c) for c in (await registry.courses()).values()],
        features=[FeatureInfoOut(key=f.key, label=f.label, description=f.description, unit=f.unit) for f in FEATURES],
    )


async def open_courses(include_closed: bool = False) -> list[OpenCourseOut]:
    """Active courses students may pick when they register (staff: every active course)."""
    return [
        OpenCourseOut(key=c.key, title=c.title, description=c.description)
        for c in (await registry.courses()).values()
        if c.active and (include_closed or c.open_for_registration)
    ]


async def _check_pools(key: str, pools: list[str]) -> None:
    known = await registry.keys() | {key}
    unknown = sorted(set(pools) - known)
    if unknown:
        raise ValidationAppError(f"Unknown question pool(s): {', '.join(unknown)}. Use course keys.")


def _grants(items: list[FeatureGrantModel]) -> tuple[FeatureGrant, ...]:
    """One grant per feature; a feature that cannot be limited never carries a limit."""
    seen: dict[str, FeatureGrant] = {}
    for g in items:
        if g.feature in seen:
            raise ValidationAppError(f"{FEATURES_BY_KEY[g.feature].label} is listed twice.")
        limit = g.limit if FEATURES_BY_KEY[g.feature].unit else None
        seen[g.feature] = FeatureGrant(g.feature, limit, g.period)
    return tuple(seen.values())


async def create(body: CourseIn) -> CourseOut:
    await _check_pools(body.key, body.question_pools)
    course = CourseDef(
        key=body.key, title=body.title.strip(), description=body.description.strip(),
        features=_grants(body.features), question_pools=tuple(dict.fromkeys(body.question_pools)),
        open_for_registration=body.open_for_registration, active=body.active, order=body.order,
    )
    await repository.insert(registry.to_doc(course))
    registry.invalidate()
    return to_out(course)


async def update(key: str, body: CourseUpdateIn) -> CourseOut:
    fields = body.model_dump(exclude_none=True, exclude={"features"})
    if body.features is not None:
        fields["features"] = [asdict(g) for g in _grants(body.features)]
    if not fields:
        raise ValidationAppError("Nothing to update.")
    if "question_pools" in fields:
        await _check_pools(key, fields["question_pools"])
        fields["question_pools"] = list(dict.fromkeys(fields["question_pools"]))
    for text in ("title", "description"):
        if text in fields:
            fields[text] = fields[text].strip()
    doc = await repository.update(key, fields)
    if doc is None:
        raise NotFoundError("Course not found.")
    registry.invalidate()
    return to_out(registry.from_doc(doc))


async def seed_defaults() -> int:
    added = await repository.seed([registry.to_doc(c) for c in DEFAULT_COURSES])
    migrated = await repository.migrate_areas(
        lambda doc: [asdict(g) for g in registry.grants_from(doc)]
    )
    registry.invalidate()
    return added + migrated
