"""Passages: shared reading texts. A passage in use by questions cannot be deleted."""

from typing import Any

from app.core.errors import ConflictError, NotFoundError, ValidationAppError
from app.core.pagination import Page, PageParams, search_filter
from app.db.utils import to_object_id
from app.modules.media import service as media
from app.modules.passages import repository
from app.modules.passages.schemas import PassageIn, PassageOptionOut, PassageOut
from app.modules.questions import repository as questions_repo


def to_out(doc: dict[str, Any], count: int = 0) -> PassageOut:
    return PassageOut(
        id=str(doc["_id"]), title=doc["title"], text=doc["text"], image_ids=doc.get("image_ids", []),
        question_count=count, created_at=doc["created_at"], updated_at=doc["updated_at"],
    )


async def _check_images(body: PassageIn) -> None:
    kinds = await media.kinds_of(body.image_ids)
    if any(kinds.get(t) != "image" for t in body.image_ids):
        raise ValidationAppError("An image is missing or is not an image file; upload it again.")


async def create(actor: dict[str, Any], body: PassageIn) -> PassageOut:
    await _check_images(body)
    return to_out(await repository.create(body.model_dump(), actor))


async def update(passage_id: str, body: PassageIn) -> PassageOut:
    await _check_images(body)
    oid = to_object_id(passage_id, "Passage")
    doc = await repository.update(oid, body.model_dump())
    if doc is None:
        raise NotFoundError("Passage not found.")
    return to_out(doc, await questions_repo.count({"paragraph_id": oid}))


async def get(passage_id: str) -> PassageOut:
    oid = to_object_id(passage_id, "Passage")
    doc = await repository.get(oid)
    if doc is None:
        raise NotFoundError("Passage not found.")
    return to_out(doc, await questions_repo.count({"paragraph_id": oid}))


async def list_page(search: str | None, page: PageParams) -> Page[PassageOut]:
    docs, total = await repository.page(search_filter(search, ("title",)), page)
    counts = await questions_repo.counts_by("paragraph_id", {"paragraph_id": {"$in": [d["_id"] for d in docs]}})
    return Page[PassageOut].build([to_out(d, counts.get(d["_id"], 0)) for d in docs], total, page)


async def options(search: str | None) -> list[PassageOptionOut]:
    docs, _ = await repository.page(search_filter(search, ("title",)), PageParams(page=1, size=20))
    return [PassageOptionOut(id=str(d["_id"]), title=d["title"]) for d in docs]


async def delete(passage_id: str) -> None:
    oid = to_object_id(passage_id, "Passage")
    if await questions_repo.count({"paragraph_id": oid}):
        raise ConflictError("Questions use this passage. Unlink or delete them first.")
    if not await repository.delete(oid):
        raise NotFoundError("Passage not found.")
