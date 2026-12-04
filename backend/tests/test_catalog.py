"""Configurable catalogue: input validation, publishing and deletion rules."""

import asyncio
from typing import Any

import pytest
from pydantic import ValidationError

from app.core.errors import ConflictError, ValidationAppError
from app.domain.catalog import MIN_QUESTIONS_TO_PUBLISH
from app.modules.catalog import registry, service
from app.modules.catalog.schemas import ModuleCreateIn, ModuleUpdateIn, SkillCreateIn

# ---------- schema validation ----------


@pytest.mark.parametrize("key", ["Speaking", "1st", "a", "has space", "dash-key", "x" * 41, "$where"])
def test_bad_keys_are_rejected(key: str) -> None:
    with pytest.raises(ValidationError):
        SkillCreateIn(key=key, title="Speaking")


def test_good_key_is_accepted() -> None:
    assert SkillCreateIn(key="public_speaking", title="Public speaking").key == "public_speaking"


def _module(**overrides: Any) -> ModuleCreateIn:
    payload: dict[str, Any] = {
        "key": "debate",
        "skill": "speaking",
        "title": "Debate",
        "dimensions": ["fluency"],
    }
    return ModuleCreateIn(**{**payload, **overrides})


def test_dimensions_are_deduplicated_and_validated() -> None:
    assert [d.value for d in _module(dimensions=["fluency", "fluency", "grammar"]).dimensions] == [
        "fluency",
        "grammar",
    ]
    with pytest.raises(ValidationError):
        _module(dimensions=["charisma"])
    with pytest.raises(ValidationError):
        _module(dimensions=[])


def test_tags_are_capped_and_deduplicated() -> None:
    assert _module(tags=["Fluency", "fluency", "Logic"]).tags == ["Fluency", "Logic"]
    with pytest.raises(ValidationError):
        _module(tags=[f"t{i}" for i in range(7)])


def test_update_cannot_change_key() -> None:
    fields = ModuleUpdateIn.model_validate({"key": "other", "kind": "mcq", "title": "Renamed"})
    assert fields.model_dump(exclude_none=True) == {"title": "Renamed"}


# ---------- registry ----------


def _skill(key: str, order: int, active: bool = True) -> dict[str, Any]:
    return {"key": key, "title": key.title(), "order": order, "active": active}


def _mod(key: str, skill: str, order: int, active: bool = True) -> dict[str, Any]:
    return {
        "key": key, "skill": skill, "title": key.title(),
        "dimensions": ["grammar"], "order": order, "active": active,
    }


@pytest.fixture
def fake_catalog(monkeypatch: pytest.MonkeyPatch) -> dict[str, list[dict[str, Any]]]:
    data: dict[str, list[dict[str, Any]]] = {
        "skills": [_skill("writing", 20), _skill("grammar", 10), _skill("hidden", 5, active=False)],
        "modules": [
            _mod("essay", "writing", 1),
            _mod("tenses", "grammar", 2),
            _mod("articles", "grammar", 1),
            _mod("draft", "grammar", 3, active=False),
            _mod("secret", "hidden", 1),
        ],
    }

    async def list_skills() -> list[dict[str, Any]]:
        return data["skills"]

    async def list_modules() -> list[dict[str, Any]]:
        return data["modules"]

    monkeypatch.setattr(registry.repository, "list_skills", list_skills)
    monkeypatch.setattr(registry.repository, "list_modules", list_modules)
    registry.invalidate()
    yield data
    registry.invalidate()


def test_published_modules_respect_flags_and_order(fake_catalog: dict[str, Any]) -> None:
    keys = [m.key for m in asyncio.run(registry.published_modules())]
    # grammar (order 10) before writing (20); within grammar by module order;
    # the unpublished module and the module under a hidden skill are left out.
    assert keys == ["articles", "tenses", "essay"]


def test_module_map_still_includes_unpublished(fake_catalog: dict[str, Any]) -> None:
    assert {"draft", "secret"} <= set(asyncio.run(registry.module_map()))


def test_cache_reloads_after_invalidate(fake_catalog: dict[str, Any]) -> None:
    assert len(asyncio.run(registry.published_modules())) == 3
    fake_catalog["modules"].append(_mod("idioms", "writing", 2))
    assert len(asyncio.run(registry.published_modules())) == 3  # still cached
    registry.invalidate()
    assert len(asyncio.run(registry.published_modules())) == 4


# ---------- publish and delete rules ----------


@pytest.fixture
def module_exists(monkeypatch: pytest.MonkeyPatch) -> None:
    async def get_module(_key: str) -> dict[str, Any]:
        return _mod("debate", "speaking", 1, active=False)

    monkeypatch.setattr(service.repository, "get_module", get_module)


def _question_count(monkeypatch: pytest.MonkeyPatch, count: int) -> None:
    """Approved questions the bank holds for the module."""

    async def count_questions(_query: dict[str, Any]) -> int:
        return count

    monkeypatch.setattr(service.questions_repo, "count", count_questions)


def test_cannot_publish_without_enough_questions(
    monkeypatch: pytest.MonkeyPatch, module_exists: None
) -> None:
    _question_count(monkeypatch, MIN_QUESTIONS_TO_PUBLISH - 1)
    with pytest.raises(ValidationAppError):
        asyncio.run(service.update_module("debate", ModuleUpdateIn(active=True)))


def test_cannot_delete_module_with_questions(
    monkeypatch: pytest.MonkeyPatch, module_exists: None
) -> None:
    _question_count(monkeypatch, 5)
    with pytest.raises(ConflictError):
        asyncio.run(service.delete_module("debate"))


def test_cannot_delete_module_with_learner_history(
    monkeypatch: pytest.MonkeyPatch, module_exists: None
) -> None:
    _question_count(monkeypatch, 0)

    async def has_history(_key: str) -> bool:
        return True

    monkeypatch.setattr(service.practice_repo, "module_has_history", has_history)
    with pytest.raises(ConflictError):
        asyncio.run(service.delete_module("debate"))


def test_cannot_delete_skill_that_still_has_modules(monkeypatch: pytest.MonkeyPatch) -> None:
    async def get_skill(_key: str) -> dict[str, Any]:
        return _skill("speaking", 1)

    async def count_modules(_skill: str | None = None) -> int:
        return 2

    monkeypatch.setattr(service.repository, "get_skill", get_skill)
    monkeypatch.setattr(service.repository, "count_modules", count_modules)
    with pytest.raises(ConflictError):
        asyncio.run(service.delete_skill("speaking"))


def test_new_module_needs_an_existing_skill(monkeypatch: pytest.MonkeyPatch) -> None:
    async def get_skill(_key: str) -> None:
        return None

    monkeypatch.setattr(service.repository, "get_skill", get_skill)
    with pytest.raises(ValidationAppError):
        asyncio.run(service.create_module(_module(skill="nope")))
