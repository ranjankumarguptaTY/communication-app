"""Read-through cache of the catalogue for the rest of the backend.

Practice, assessments, RCI and analytics all need the module list on almost
every request, so it is held in memory and reloaded after an admin edit in this
process, or after `TTL_SECONDS` so other workers pick edits up too.
"""

import logging
import time
from dataclasses import dataclass
from typing import Any

from app.core.errors import NotFoundError
from app.domain.catalog import AreaDef, Dimension, ModuleDef, SkillDef, TopicDef
from app.modules.catalog import repository

logger = logging.getLogger("rhetora.catalog")

TTL_SECONDS = 30.0


@dataclass(frozen=True, slots=True)
class Snapshot:
    skills: tuple[SkillDef, ...]
    modules: tuple[ModuleDef, ...]  # every module, published or not

    @property
    def by_key(self) -> dict[str, ModuleDef]:
        return {module.key: module for module in self.modules}

    @property
    def published(self) -> tuple[ModuleDef, ...]:
        """Modules learners can see: the module and its skill are both active."""
        live_skills = {skill.key: skill.order for skill in self.skills if skill.active}
        live = [m for m in self.modules if m.active and m.skill in live_skills]
        return tuple(sorted(live, key=lambda m: (live_skills[m.skill], m.order, m.title)))


_cache: Snapshot | None = None
_loaded_at = 0.0


def skill_from_doc(doc: dict[str, Any]) -> SkillDef:
    return SkillDef(
        key=doc["key"],
        title=doc["title"],
        description=doc.get("description", ""),
        order=doc.get("order", 0),
        active=doc.get("active", True),
    )


def module_from_doc(doc: dict[str, Any]) -> ModuleDef:
    known = {d.value for d in Dimension}
    return ModuleDef(
        key=doc["key"],
        title=doc["title"],
        description=doc.get("description", ""),
        skill=doc["skill"],
        tags=tuple(doc.get("tags", [])),
        dimensions=tuple(Dimension(d) for d in doc.get("dimensions", []) if d in known),
        order=doc.get("order", 0),
        active=doc.get("active", False),
        areas=tuple(
            AreaDef(
                key=a["key"], title=a["title"],
                topics=tuple(TopicDef(key=t["key"], title=t["title"]) for t in a.get("topics", [])),
            )
            for a in doc.get("areas", [])
        ),
    )


def invalidate() -> None:
    global _cache
    _cache = None


async def snapshot() -> Snapshot:
    global _cache, _loaded_at
    if _cache is None or time.monotonic() - _loaded_at > TTL_SECONDS:
        skills = tuple(skill_from_doc(doc) for doc in await repository.list_skills())
        modules = tuple(module_from_doc(doc) for doc in await repository.list_modules())
        _cache, _loaded_at = Snapshot(skills=skills, modules=modules), time.monotonic()
    return _cache


async def published_modules() -> tuple[ModuleDef, ...]:
    return (await snapshot()).published


async def module_map() -> dict[str, ModuleDef]:
    """Every module, including unpublished ones (old attempts still need their definition)."""
    return (await snapshot()).by_key


async def get_module(key: str) -> ModuleDef | None:
    return (await module_map()).get(key)


async def require_module(key: str) -> ModuleDef:
    """Any module, published or not - for scoring work that is already under way."""
    module = await get_module(key)
    if module is None:
        raise NotFoundError("Module not found.")
    return module


async def require_published(key: str) -> ModuleDef:
    """A module learners may start something new in."""
    module = next((m for m in await published_modules() if m.key == key), None)
    if module is None:
        raise NotFoundError("Module not found.")
    return module
