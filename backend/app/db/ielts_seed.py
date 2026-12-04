"""Loads the starter IELTS content once: catalogue areas, the reading passage, the questions.

Idempotent: an area, passage or question that already exists (by key or title) is
left as it is, so admins can edit or delete the samples freely.
"""

import logging
from typing import Any

from app.content.ielts_samples import AREAS, PASSAGE_QUESTIONS, PASSAGE_TEXT, PASSAGE_TITLE, QUESTIONS
from app.db.utils import utcnow
from app.modules.catalog import registry as catalog_registry
from app.modules.catalog import repository as catalog_repo
from app.modules.passages import repository as passages_repo
from app.modules.questions import repository as questions_repo
from app.modules.questions.schemas import QuestionIn
from app.modules.questions.service import prepare

logger = logging.getLogger("rhetora.seed")

SYSTEM = {"_id": None, "full_name": "Rhetora starter content"}


async def _ensure_areas() -> bool:
    """Add each IELTS area to its module unless the module is missing or already has it."""
    changed = False
    for module_key, area in AREAS.items():
        module = await catalog_repo.get_module(module_key)
        if module is None or any(a.get("key") == area["key"] for a in module.get("areas", [])):
            continue
        await catalog_repo.update_module(module_key, {"areas": [*module.get("areas", []), area]})
        changed = True
    if changed:
        catalog_registry.invalidate()
    return changed


async def _passage_id() -> Any:
    found = await passages_repo.by_titles([PASSAGE_TITLE])
    if found:
        return next(iter(found.values()))
    doc = await passages_repo.create({"title": PASSAGE_TITLE, "text": PASSAGE_TEXT, "image_ids": []}, SYSTEM)
    return doc["_id"]


async def seed_ielts_content() -> int:
    """Returns how many questions were added."""
    await _ensure_areas()
    snap = await catalog_registry.snapshot()
    pending = [
        q for q in QUESTIONS
        if (module := snap.by_key.get(q["module"])) is not None
        and any(a.key == q["area"] for a in module.areas)
    ]
    existing = await questions_repo.existing_title_keys(
        [(q["module"], questions_repo.title_key(q["question_title"])) for q in pending]
    )
    pending = [q for q in pending if (q["module"], questions_repo.title_key(q["question_title"])) not in existing]
    if not pending:
        return 0
    passage = await _passage_id() if any(q["question_title"] in PASSAGE_QUESTIONS for q in pending) else None
    added = 0
    now = utcnow()
    for raw in pending:
        data = {**raw, "paragraph_id": str(passage) if raw["question_title"] in PASSAGE_QUESTIONS else None}
        try:
            doc = await prepare(QuestionIn.model_validate(data))
        except Exception:  # noqa: BLE001 - a sample that no longer fits the catalogue is skipped
            logger.exception("Skipped IELTS sample %r", raw["question_title"])
            continue
        doc.update(created_by=None, created_by_name=SYSTEM["full_name"], updated_by_name=SYSTEM["full_name"],
                   created_at=now, updated_at=now, in_use=False)
        await questions_repo.insert(doc)
        added += 1
    return added
