"""Question bank rules. One document per question; an edit updates it in place.

Tests and attempts keep working after an edit: an attempt stores a snapshot of
each question when it starts, so a later edit never changes a running or
finished attempt's answer key.
"""

from typing import Any

from bson import ObjectId

from app.core.errors import ConflictError, NotFoundError, ValidationAppError
from app.core.pagination import Page, PageParams, search_filter
from app.db.utils import to_object_id, utcnow
from app.domain.questions import (
    BANK_BLANK_TYPES,
    MATCH_TYPES,
    ORDER_TYPES,
    OPTION_TYPES,
    SPOKEN_TYPES,
    TEXT_BLANK_TYPES,
    TYPE_LABELS,
    WRITTEN_TYPES,
    QuestionType,
    evaluation_type,
)
from app.modules.courses import registry as course_registry
from app.modules.catalog import registry
from app.modules.media import service as media
from app.modules.passages import repository as passages_repo
from app.modules.questions import repository, validation
from app.modules.questions.schemas import (
    QuestionIn,
    QuestionOut,
    QuestionRowOut,
    QuestionTypeOut,
    TreeAreaOut,
    TreeComponentOut,
    TreeModuleOut,
    TreeTopicOut,
)

T = QuestionType


def family(qtype: QuestionType) -> str:
    if qtype in OPTION_TYPES or qtype == T.SELECT_IN_PASSAGE:
        return "options"
    if qtype in TEXT_BLANK_TYPES:
        return "typed_blanks"
    if qtype == T.FILL_IN_THE_BLANKS or qtype in BANK_BLANK_TYPES:
        return "choice_blanks"
    if qtype in MATCH_TYPES:
        return "matching"
    if qtype in ORDER_TYPES:
        return "ordering"
    if qtype in WRITTEN_TYPES:
        return "written"
    if qtype in SPOKEN_TYPES:
        return "spoken"
    return "other"


def question_types() -> list[QuestionTypeOut]:
    return [
        QuestionTypeOut(type=t, label=TYPE_LABELS[t], family=family(t), evaluation_type=evaluation_type(t))
        for t in QuestionType
    ]


def to_out(doc: dict[str, Any]) -> QuestionOut:
    data = {k: v for k, v in doc.items() if k not in ("_id", "title_key", "created_by", "updated_by")}
    if data.get("paragraph_id"):
        data["paragraph_id"] = str(data["paragraph_id"])
    return QuestionOut(id=str(doc["_id"]), **data)


def to_row(doc: dict[str, Any]) -> QuestionRowOut:
    return QuestionRowOut(
        id=str(doc["_id"]),
        question_title=doc["question_title"],
        type=doc["type"],
        type_label=TYPE_LABELS[QuestionType(doc["type"])],
        applications=doc["applications"],
        difficulty_level=doc["difficulty_level"],
        status=doc["status"],
        component=doc["component"],
        module=doc["module"],
        area=doc.get("area"),
        topic=doc.get("topic"),
        marks=doc.get("marks", 1),
        updated_at=doc["updated_at"],
    )


async def check_applications(applications: list[str]) -> None:
    """Every application is a course key."""
    unknown = sorted(set(applications) - await course_registry.keys())
    if unknown:
        raise ValidationAppError(f"Unknown course(s): {', '.join(unknown)}.")


async def check_placement(q: QuestionIn) -> None:
    """Component, module, area and topic must exist and belong together."""
    snap = await registry.snapshot()
    if q.component not in {s.key for s in snap.skills}:
        raise ValidationAppError(f"Unknown component: {q.component}")
    module = snap.by_key.get(q.module)
    if module is None or module.skill != q.component:
        raise ValidationAppError(f"Module '{q.module}' is not in component '{q.component}'.")
    if q.area is not None:
        area = next((a for a in module.areas if a.key == q.area), None)
        if area is None:
            raise ValidationAppError(f"Area '{q.area}' is not in module '{q.module}'.")
        if q.topic is not None and q.topic not in {t.key for t in area.topics}:
            raise ValidationAppError(f"Topic '{q.topic}' is not in area '{q.area}'.")


async def check_references(q: QuestionIn) -> None:
    tokens = list(q.resource.image_ids) + ([q.resource.audio_id] if q.resource.audio_id else [])
    kinds = await media.kinds_of(tokens)
    for token in q.resource.image_ids:
        if kinds.get(token) != "image":
            raise ValidationAppError("An image is missing or is not an image file; upload it again.")
    if q.resource.audio_id and kinds.get(q.resource.audio_id) != "audio":
        raise ValidationAppError("The audio clip is missing or is not an audio file; upload it again.")
    if q.paragraph_id and await passages_repo.get(ObjectId(q.paragraph_id)) is None:
        raise ValidationAppError("The linked passage no longer exists.")


def to_document(q: QuestionIn) -> dict[str, Any]:
    doc = q.model_dump()
    doc["paragraph_id"] = ObjectId(q.paragraph_id) if q.paragraph_id else None
    doc["type"] = q.type.value
    doc["evaluation_type"] = evaluation_type(q.type)
    doc["title_key"] = repository.title_key(q.question_title)
    return doc


async def prepare(q: QuestionIn) -> dict[str, Any]:
    q = validation.check(q)
    await check_applications(q.applications)
    await check_placement(q)
    await check_references(q)
    return to_document(q)


async def create(actor: dict[str, Any], body: QuestionIn) -> QuestionOut:
    doc = await prepare(body)
    now = utcnow()
    doc.update(
        created_by=actor["_id"], created_by_name=actor.get("full_name", ""), updated_by_name=actor.get("full_name", ""),
        created_at=now, updated_at=now, in_use=False,
    )
    return to_out(await repository.insert(doc))


async def update(actor: dict[str, Any], question_id: str, body: QuestionIn) -> QuestionOut:
    """Same question, new content: no copy, no version."""
    oid = to_object_id(question_id, "Question")
    if await repository.get(oid) is None:
        raise NotFoundError("Question not found.")
    doc = await prepare(body)
    doc.update(updated_by=actor["_id"], updated_by_name=actor.get("full_name", ""))
    updated = await repository.replace_fields(oid, doc)
    if updated is None:
        raise NotFoundError("Question not found.")
    return to_out(updated)


async def set_status(question_id: str, status: str) -> QuestionOut:
    oid = to_object_id(question_id, "Question")
    updated = await repository.replace_fields(oid, {"status": status})
    if updated is None:
        raise NotFoundError("Question not found.")
    return to_out(updated)


async def get(question_id: str) -> QuestionOut:
    doc = await repository.get(to_object_id(question_id, "Question"))
    if doc is None:
        raise NotFoundError("Question not found.")
    return to_out(doc)


async def listen_script(question_id: str) -> str:
    """The text a listening question reads aloud (for the server's text to speech)."""
    doc = await repository.get(to_object_id(question_id, "Question"))
    script = ((doc or {}).get("resource") or {}).get("audio_script", "")
    if not script:
        raise NotFoundError("This question has nothing to read aloud.")
    return str(script)


async def delete(question_id: str) -> None:
    oid = to_object_id(question_id, "Question")
    doc = await repository.get(oid)
    if doc is None:
        raise NotFoundError("Question not found.")
    if doc.get("in_use"):
        raise ConflictError("This question is used in a test. Archive it instead.")
    await repository.delete(oid)


def build_filter(
    *,
    search: str | None = None,
    qtype: str | None = None,
    component: str | None = None,
    module: str | None = None,
    area: str | None = None,
    topic: str | None = None,
    difficulty: str | None = None,
    status: str | None = None,
    application: str | list[str] | None = None,
) -> dict[str, Any]:
    """Only typed, validated values reach the query (no raw user dicts).

    `application` may be several course pools: a question in any of them matches.
    """
    query: dict[str, Any] = {**search_filter(search, ("question_title", "keywords"))}
    for field, value in (
        ("type", qtype), ("component", component), ("module", module), ("area", area), ("topic", topic),
        ("difficulty_level", difficulty), ("status", status), ("applications", application),
    ):
        if value:
            query[field] = {"$in": value} if isinstance(value, list) else value
    return query


async def list_rows(query: dict[str, Any], page: PageParams) -> Page[QuestionRowOut]:
    docs, total = await repository.rows(query, page)
    return Page[QuestionRowOut].build([to_row(d) for d in docs], total, page)


async def tree() -> list[TreeComponentOut]:
    """Component -> Module -> Area -> Topic, including unpublished modules (questions come first)."""
    snap = await registry.snapshot()
    live = {m.key for m in snap.published}
    return [
        TreeComponentOut(
            key=skill.key,
            title=skill.title,
            modules=[
                TreeModuleOut(
                    key=m.key, title=m.title, published=m.key in live,
                    areas=[
                        TreeAreaOut(key=a.key, title=a.title, topics=[TreeTopicOut(key=t.key, title=t.title) for t in a.topics])
                        for a in m.areas
                    ],
                )
                for m in sorted(snap.modules, key=lambda m: (m.order, m.title))
                if m.skill == skill.key
            ],
        )
        for skill in sorted(snap.skills, key=lambda s: (s.order, s.title))
    ]
