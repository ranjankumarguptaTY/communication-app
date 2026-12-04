"""Catalogue rules: what admins may create, change, publish and delete."""

from typing import Any

from app.core.errors import ConflictError, NotFoundError, ValidationAppError
from app.domain.catalog import (
    DIMENSIONS,
    MIN_QUESTIONS_TO_PUBLISH,
    ModuleDef,
    SkillDef,
)
from app.modules.catalog import registry, repository
from app.modules.catalog.schemas import (
    AdminCatalogOut,
    AdminModuleOut,
    AdminSkillOut,
    CatalogOut,
    CatalogSkillOut,
    ModuleCreateIn,
    ModuleOut,
    ModuleUpdateIn,
    SkillCreateIn,
    SkillOut,
    SkillUpdateIn,
)
from app.modules.practice import repository as practice_repo
from app.modules.questions import repository as questions_repo

APPROVED = {"status": "approved"}


def module_out(module: ModuleDef) -> ModuleOut:
    return ModuleOut(
        key=module.key,
        skill=module.skill,
        title=module.title,
        description=module.description,
        tags=list(module.tags),
        dimensions=[d.value for d in module.dimensions],
        order=module.order,
        areas=[
            {"key": a.key, "title": a.title, "topics": [{"key": t.key, "title": t.title} for t in a.topics]}
            for a in module.areas
        ],
    )


def _skill_out(skill: SkillDef) -> SkillOut:
    return SkillOut(key=skill.key, title=skill.title, description=skill.description, order=skill.order)


# ---------- reads ----------


async def public_catalog() -> CatalogOut:
    snap = await registry.snapshot()
    published = snap.published
    skills = [
        CatalogSkillOut(
            **_skill_out(skill).model_dump(),
            modules=[module_out(m) for m in published if m.skill == skill.key],
        )
        for skill in snap.skills
        if skill.active
    ]
    return CatalogOut(
        skills=[s for s in skills if s.modules],
        module_count=len(published),
        dimensions=[d.value for d in DIMENSIONS],
    )


async def published_module_list() -> list[ModuleOut]:
    return [module_out(m) for m in await registry.published_modules()]


async def admin_catalog() -> AdminCatalogOut:
    snap = await registry.snapshot()
    counts = await questions_repo.counts_by("module", APPROVED)
    history = await practice_repo.modules_with_history() | set(await questions_repo.counts_by("module", {}))

    def admin_module(m: ModuleDef) -> AdminModuleOut:
        return AdminModuleOut(
            **module_out(m).model_dump(),
            active=m.active,
            question_count=counts.get(m.key, 0),
            in_use=m.key in history,
        )

    covered = {d for m in snap.published for d in m.dimensions}
    return AdminCatalogOut(
        skills=[
            AdminSkillOut(
                **_skill_out(skill).model_dump(),
                active=skill.active,
                modules=[admin_module(m) for m in snap.modules if m.skill == skill.key],
            )
            for skill in snap.skills
        ],
        dimensions=[d.value for d in DIMENSIONS],
        min_questions_to_publish=MIN_QUESTIONS_TO_PUBLISH,
        uncovered_dimensions=[d.value for d in DIMENSIONS if d not in covered],
    )


# ---------- skills ----------


async def create_skill(body: SkillCreateIn) -> AdminCatalogOut:
    await repository.insert_skill({**body.model_dump(), "active": True})
    registry.invalidate()
    return await admin_catalog()


async def update_skill(key: str, body: SkillUpdateIn) -> AdminCatalogOut:
    fields = body.model_dump(exclude_none=True)
    if not fields:
        raise ValidationAppError("Nothing to update.")
    if await repository.update_skill(key, fields) is None:
        raise NotFoundError("Skill not found.")
    registry.invalidate()
    return await admin_catalog()


async def delete_skill(key: str) -> AdminCatalogOut:
    if await repository.get_skill(key) is None:
        raise NotFoundError("Skill not found.")
    if await repository.count_modules(key) > 0:
        raise ConflictError("Move or delete this skill's modules first.")
    await repository.delete_skill(key)
    registry.invalidate()
    return await admin_catalog()


# ---------- modules ----------


async def _require_skill(key: str) -> None:
    if await repository.get_skill(key) is None:
        raise ValidationAppError(f"Unknown skill: {key}")


def _fields(body: ModuleCreateIn | ModuleUpdateIn) -> dict[str, Any]:
    fields = body.model_dump(exclude_none=True)
    if "areas" in fields:
        fields["areas"] = [a.model_dump() for a in body.areas or []]
    if "dimensions" in fields:
        fields["dimensions"] = [d.value for d in body.dimensions or []]
    return fields


async def _check_areas_in_use(module_key: str, areas: list[dict[str, Any]]) -> None:
    """An area or topic that questions are tagged with cannot be removed."""
    keep_areas = {a["key"] for a in areas}
    keep_topics = {(a["key"], t["key"]) for a in areas for t in a.get("topics", [])}
    for area, topic in await questions_repo.area_topic_pairs(module_key):
        if area not in keep_areas:
            raise ConflictError(f"Area '{area}' has questions; move them before removing it.")
        if topic is not None and (area, topic) not in keep_topics:
            raise ConflictError(f"Topic '{topic}' has questions; move them before removing it.")


async def create_module(body: ModuleCreateIn) -> AdminCatalogOut:
    await _require_skill(body.skill)
    # New modules start unpublished: they have no approved questions yet.
    await repository.insert_module({**_fields(body), "active": False})
    registry.invalidate()
    return await admin_catalog()


async def update_module(key: str, body: ModuleUpdateIn) -> AdminCatalogOut:
    if await repository.get_module(key) is None:
        raise NotFoundError("Module not found.")
    fields = _fields(body)
    if not fields:
        raise ValidationAppError("Nothing to update.")
    if "skill" in fields:
        await _require_skill(fields["skill"])
    if fields.get("active") is True:
        count = await questions_repo.count({"module": key, **APPROVED})
        if count < MIN_QUESTIONS_TO_PUBLISH:
            raise ValidationAppError(
                f"Approve at least {MIN_QUESTIONS_TO_PUBLISH} questions in the bank before publishing "
                f"(this module has {count})."
            )
    if "areas" in fields:
        await _check_areas_in_use(key, fields["areas"])
    await repository.update_module(key, fields)
    registry.invalidate()
    return await admin_catalog()


async def delete_module(key: str) -> AdminCatalogOut:
    if await repository.get_module(key) is None:
        raise NotFoundError("Module not found.")
    if await questions_repo.count({"module": key}) > 0 or await practice_repo.module_has_history(key):
        raise ConflictError("This module has questions or learner history. Unpublish it instead.")
    await repository.delete_module(key)
    registry.invalidate()
    return await admin_catalog()


# ---------- seeding ----------


async def seed_defaults(skills: tuple[SkillDef, ...], modules: tuple[ModuleDef, ...]) -> bool:
    """Insert the default catalogue into an empty database. Returns True if it seeded."""
    if await repository.count_skills() > 0 or await repository.count_modules() > 0:
        return False
    await repository.seed(
        [
            {"key": s.key, "title": s.title, "description": s.description, "order": s.order, "active": True}
            for s in skills
        ],
        [
            {
                **module_out(m).model_dump(),
                "active": m.active,
            }
            for m in modules
        ],
    )
    registry.invalidate()
    return True
