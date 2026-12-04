"""Tests that organisation staff create and assign. Scoped to the staff member's organisation."""

from typing import Any

from bson import ObjectId

from app.core.errors import ConflictError, NotFoundError, ValidationAppError
from app.core.pagination import Page, PageParams, search_filter
from app.db.utils import to_object_id, utcnow
from app.modules.courses import registry as courses_registry
from app.modules.institutions.service import org_of
from app.modules.questions import repository as questions_repo
from app.modules.tests import audience, builder, repository
from app.modules.tests.schemas import (
    AssignOptionsOut,
    Assignment,
    AttemptRowOut,
    AvailableOut,
    SectionOut,
    SectionRules,
    TestIn,
    TestOut,
    TestSettingsIn,
)
from app.modules.users import repository as users_repo



async def _course_pools(course_key: str) -> list[str]:
    """A test's questions come from its course's question pools."""
    course = await courses_registry.get(course_key)
    if course is None:
        raise ValidationAppError("Choose a course for the test.")
    return list(course.question_pools)


def test_course(doc: dict[str, Any]) -> str | None:
    """Tests from before courses carry their pool in `application` instead."""
    return doc.get("course") or doc.get("application")


def to_out(doc: dict[str, Any], attempts: int = 0) -> TestOut:
    return TestOut(
        id=str(doc["_id"]),
        title=doc["title"],
        description=doc.get("description", ""),
        kind=doc["kind"],
        status=doc["status"],
        course=test_course(doc),
        audience=doc.get("audience", audience.ORGANIZATION),
        duration_minutes=doc["duration_minutes"],
        question_count=doc["question_count"],
        total_marks=doc["total_marks"],
        sections=[SectionOut(name=s["name"], question_ids=[str(i) for i in s["question_ids"]]) for s in doc["sections"]],
        assign=Assignment(**{**doc.get("assign", {}), "group_ids": [str(g) for g in doc.get("assign", {}).get("group_ids", [])]}),
        show_result=doc.get("show_result", True),
        show_answers=doc.get("show_answers", False),
        shuffle_questions=doc.get("shuffle_questions", False),
        starts_at=doc.get("starts_at"),
        ends_at=doc.get("ends_at"),
        created_by_name=doc.get("created_by_name", ""),
        created_at=doc["created_at"],
        attempt_count=attempts,
    )


async def _totals(sections: list[dict[str, Any]]) -> tuple[int, float]:
    ids = [i for s in sections for i in s["question_ids"]]
    found = await questions_repo.get_many(ids)
    return len(ids), round(sum(found[i].get("marks", 1) for i in ids if i in found), 2)


async def _owned(actor: dict[str, Any], test_id: str) -> tuple[ObjectId, dict[str, Any]]:
    org_id = await org_of(actor)
    doc = await repository.get_test(to_object_id(test_id, "Test"))
    if doc is None or doc.get("organization_id") != org_id or doc["kind"] != "assigned":
        raise NotFoundError("Test not found.")
    return org_id, doc


async def create(actor: dict[str, Any], body: TestIn) -> TestOut:
    org_id = await org_of(actor)
    if body.status == "published" and body.assign.is_empty:
        raise ValidationAppError("Choose who takes the test before publishing it.")
    sections = await builder.resolve_sections(body.sections, await _course_pools(body.course))
    count, marks = await _totals(sections)
    if count > 200:
        raise ValidationAppError("A test can have at most 200 questions.")
    now = utcnow()
    reach = await audience.audience_for(org_id)
    doc = await repository.insert_test(
        {
            **body.model_dump(exclude={"sections", "assign"}),
            "kind": "assigned", "organization_id": org_id, "audience": reach,
            "sections": sections, "question_count": count, "total_marks": marks,
            "assign": await audience.assignment(org_id, reach, body.assign),
            "created_by": actor["_id"], "created_by_name": actor.get("full_name", ""),
            "created_at": now, "updated_at": now,
        }
    )
    await questions_repo.set_in_use([i for s in sections for i in s["question_ids"]])
    return to_out(doc)


async def update(actor: dict[str, Any], test_id: str, body: TestIn) -> TestOut:
    org_id, doc = await _owned(actor, test_id)
    if await repository.count_attempts(doc["_id"]):
        raise ConflictError("Students have started this test, so its questions are fixed. You can still change its dates and settings.")
    if body.status == "published" and body.assign.is_empty:
        raise ValidationAppError("Choose who takes the test before publishing it.")
    sections = await builder.resolve_sections(body.sections, await _course_pools(body.course))
    count, marks = await _totals(sections)
    updated = await repository.update_test(
        doc["_id"],
        {
            **body.model_dump(exclude={"sections", "assign"}),
            "sections": sections, "question_count": count, "total_marks": marks,
            "assign": await audience.assignment(org_id, doc.get("audience"), body.assign),
        },
    )
    assert updated is not None
    await questions_repo.set_in_use([i for s in sections for i in s["question_ids"]])
    return to_out(updated)


async def update_settings(actor: dict[str, Any], test_id: str, body: TestSettingsIn) -> TestOut:
    org_id, doc = await _owned(actor, test_id)
    fields = body.model_dump(exclude={"assign"}, exclude_unset=True)
    if body.assign is not None:
        fields["assign"] = await audience.assignment(org_id, doc.get("audience"), body.assign)
    assign = fields.get("assign") or doc.get("assign", {})
    if fields.get("status") == "published" and not any(
        assign.get(k) for k in ("all_students", "group_ids", "passout_years", "branches")
    ):
        raise ValidationAppError("Choose who takes the test before publishing it.")
    starts, ends = fields.get("starts_at", doc.get("starts_at")), fields.get("ends_at", doc.get("ends_at"))
    if starts and ends and ends <= starts:
        raise ValidationAppError("The test must close after it opens.")
    updated = await repository.update_test(doc["_id"], fields)
    assert updated is not None
    return to_out(updated, await repository.count_attempts(doc["_id"]))


async def get(actor: dict[str, Any], test_id: str) -> TestOut:
    _, doc = await _owned(actor, test_id)
    return to_out(doc, await repository.count_attempts(doc["_id"]))


async def delete(actor: dict[str, Any], test_id: str) -> None:
    _, doc = await _owned(actor, test_id)
    if await repository.count_attempts(doc["_id"]):
        raise ConflictError("Students have taken this test. Close it instead of deleting it.")
    await repository.delete_test(doc["_id"])


async def list_tests(actor: dict[str, Any], search: str | None, page: PageParams) -> Page[TestOut]:
    org_id = await org_of(actor)
    query = {"organization_id": org_id, "kind": "assigned", **search_filter(search, ("title",))}
    docs, total = await repository.test_page(query, page)
    counts = await repository.attempt_counts([d["_id"] for d in docs])
    return Page[TestOut].build([to_out(d, counts.get(d["_id"], 0)) for d in docs], total, page)


async def attempts(actor: dict[str, Any], test_id: str, page: PageParams) -> Page[AttemptRowOut]:
    _, doc = await _owned(actor, test_id)
    rows, total = await repository.attempt_page({"test_id": doc["_id"]}, page)
    users = {u["_id"]: u for u in await users_repo.find_many_by_ids([r["user_id"] for r in rows])}
    items = [
        AttemptRowOut(
            id=str(r["_id"]), user_id=str(r["user_id"]),
            full_name=users.get(r["user_id"], {}).get("full_name", "Removed account"),
            email=users.get(r["user_id"], {}).get("email", ""),
            status=r["status"], score=r.get("score"), max_score=r.get("max_score", doc["total_marks"]),
            percent=r.get("percent"), started_at=r["started_at"], submitted_at=r.get("submitted_at"),
        )
        for r in rows
    ]
    return Page[AttemptRowOut].build(items, total, page)


async def available(actor: dict[str, Any], rules: SectionRules, course: str) -> AvailableOut:
    await org_of(actor)
    return AvailableOut(**await builder.available(rules, await _course_pools(course)))


async def course_pools(course: str) -> list[str]:
    return await _course_pools(course)


async def assign_options(actor: dict[str, Any]) -> AssignOptionsOut:
    """Batches, branches and years a new test can go to (the platform team: every organisation's)."""
    return await audience.options(await org_of(actor))
