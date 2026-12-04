"""Choosing questions for a test.

Manual sections use the ids picked by staff; automatic sections draw random
approved questions per difficulty (Mongo $sample, as TF's automatic mode) - 
the requested count is honoured exactly, or the save fails with the shortfall.
Either way the chosen ids are frozen into the test when it is saved.
"""

from typing import Any

from bson import ObjectId

from app.core.errors import ValidationAppError
from app.domain.questions import DIFFICULTIES
from app.domain.students import DIFFICULTY_FOR_LEVEL, DEFAULT_LEVEL
from app.modules.catalog import registry
from app.modules.questions import repository as questions_repo
from app.modules.tests.schemas import SectionIn, SectionRules, SelfTestIn


def approved(apps: list[str]) -> dict[str, Any]:
    return {"status": "approved", "applications": {"$in": apps}}


def rules_query(rules: SectionRules, apps: list[str]) -> dict[str, Any]:
    query = approved(apps)
    for field in ("component", "module", "area", "topic"):
        value = getattr(rules, field)
        if value:
            query[field] = value
    if rules.type:
        query["type"] = rules.type.value
    return query


async def available(rules: SectionRules, apps: list[str]) -> dict[str, int]:
    counts = await questions_repo.counts_by("difficulty_level", rules_query(rules, apps))
    return {d: counts.get(d, 0) for d in DIFFICULTIES}


async def resolve_sections(sections: list[SectionIn], apps: list[str]) -> list[dict[str, Any]]:
    chosen: list[ObjectId] = []
    resolved = []
    for section in sections:
        if section.mode == "manual":
            ids = [ObjectId(i) for i in dict.fromkeys(section.question_ids)]
            found = await questions_repo.get_many(ids)
            usable = [i for i in ids if i in found and found[i]["status"] == "approved" and set(found[i]["applications"]) & set(apps)]
            if len(usable) != len(ids):
                raise ValidationAppError(
                    f"Section '{section.name}': {len(ids) - len(usable)} question(s) are not approved for placement or no longer exist."
                )
            ids = [i for i in ids if i not in chosen]
        else:
            assert section.rules is not None
            ids = []
            base = rules_query(section.rules, apps)
            for difficulty in DIFFICULTIES:
                wanted = getattr(section.rules.counts, difficulty)
                if not wanted:
                    continue
                picks = await questions_repo.sample({**base, "difficulty_level": difficulty}, wanted, exclude=chosen + ids)
                if len(picks) < wanted:
                    raise ValidationAppError(
                        f"Section '{section.name}' needs {wanted} {difficulty} question(s); "
                        f"the bank has {len(picks)} that match and are not already used."
                    )
                ids.extend(p["_id"] for p in picks)
        if not ids:
            raise ValidationAppError(f"Section '{section.name}' has no questions left after removing repeats.")
        chosen.extend(ids)
        resolved.append({"name": section.name, "question_ids": ids})
    return resolved


async def self_test_questions(
    user: dict[str, Any], body: SelfTestIn, pools: tuple[str, ...]
) -> tuple[list[ObjectId], str | None]:
    """Random questions for a student's own practice test. Returns (ids, difficulty used)."""
    snap = await registry.snapshot()
    published = {m.key: m for m in snap.published}
    modules = [m for m in body.modules if m in published]
    modules += [m.key for m in published.values() if m.skill in body.components and m.key not in modules]
    if not modules:
        raise ValidationAppError("None of the chosen skills or modules are open for practice yet.")
    query: dict[str, Any] = {**approved(list(pools)), "module": {"$in": modules}}
    if body.area:
        module = published[modules[0]]
        area = next((a for a in module.areas if a.key == body.area), None)
        if area is None or (body.topic and not any(t.key == body.topic for t in area.topics)):
            raise ValidationAppError("That area or topic is not part of the module.")
        query["area"] = body.area
        if body.topic:
            query["topic"] = body.topic

    difficulty: str | None = None
    if body.difficulty == "my_level":
        difficulty = DIFFICULTY_FOR_LEVEL.get(user.get("level") or DEFAULT_LEVEL, "easy")
    elif body.difficulty != "mixed":
        difficulty = body.difficulty

    picks: list[dict[str, Any]] = []
    if difficulty:
        picks = await questions_repo.sample({**query, "difficulty_level": difficulty}, body.count)
    if len(picks) < body.count:  # top up from any difficulty rather than refuse
        picks += await questions_repo.sample(query, body.count - len(picks), exclude=[p["_id"] for p in picks])
    if len(picks) < 3:
        raise ValidationAppError(
            "There are not enough approved questions on this yet. Go one level up and take a test there."
            if body.area
            else "There are not enough approved questions in these skills yet. Try more skills."
        )
    return [p["_id"] for p in picks], difficulty
