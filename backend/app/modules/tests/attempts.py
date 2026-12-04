"""Taking a test: list, start or resume, save answers, submit, see the result.

Answers are saved as the student moves through the test (palette states
come from the saved items) and scored together on submit. The deadline is
enforced on the server: once it passes, the attempt is submitted as it stands.
"""

import math
import random
from datetime import timedelta
from typing import Any

from bson import ObjectId

from app.core.errors import ConflictError, NotFoundError, ValidationAppError
from app.core.pagination import Page, PageParams
from app.db.utils import to_object_id, utcnow
from app.modules.analytics import service as analytics
from app.modules.catalog import registry
from app.modules.passages import repository as passages_repo
from app.modules.practice import repository as practice_repo
from app.modules.questions import repository as questions_repo
from app.modules.questions.evaluation import correct_answer
from app.modules.questions.schemas import AnswerIn, EvaluationOut
from app.modules.questions.view import to_view
from app.modules.tests import audience, builder, grading, repository
from app.modules.tests.schemas import (
    AttemptItemOut,
    AttemptOut,
    ItemResultOut,
    MyTestOut,
    ResultOut,
    SaveItemIn,
    SelfTestIn,
)

GRACE = timedelta(seconds=30)  # network slack after the clock runs out
MODULE_TEST_SIZE = 10


# ---------- which tests a student can see ----------


def _visible_query(user: dict[str, Any], course: str | None = None) -> dict[str, Any] | None:
    """Published assigned tests for this student - their organisation's and the platform's -
    with `course`, only that course's tests."""
    if user.get("institution_id") is None:
        return None
    ors: list[dict[str, Any]] = [{"assign.all_students": True}]
    if user.get("group_ids"):
        ors.append({"assign.group_ids": {"$in": user["group_ids"]}})
    if user.get("passout_year"):
        ors.append({"assign.passout_years": user["passout_year"]})
    if user.get("branch"):
        ors.append({"assign.branches": user["branch"]})
    rules: list[dict[str, Any]] = [audience.visible_in(user["institution_id"]), {"$or": ors}]
    if course:
        # Tests from before courses keep their pool in `application`.
        rules.append({"$or": [{"course": course}, {"course": {"$exists": False}, "application": course}]})
    return {"kind": "assigned", "status": "published", "$and": rules}


def _state(test: dict[str, Any], attempt: dict[str, Any] | None) -> str:
    now = utcnow()
    if attempt is not None:
        if attempt["status"] == "submitted":
            return "submitted"
        return "in_progress" if attempt["expires_at"] + GRACE > now else "submitted"
    if test.get("starts_at") and test["starts_at"] > now:
        return "upcoming"
    if test.get("ends_at") and test["ends_at"] < now:
        return "closed"
    return "open"


def _my_test(test: dict[str, Any], attempt: dict[str, Any] | None) -> MyTestOut:
    return MyTestOut(
        id=str(test["_id"]), title=test["title"], description=test.get("description", ""), kind=test["kind"],
        duration_minutes=test["duration_minutes"], question_count=test["question_count"], total_marks=test["total_marks"],
        starts_at=test.get("starts_at"), ends_at=test.get("ends_at"), state=_state(test, attempt),  # type: ignore[arg-type]
        attempt_id=str(attempt["_id"]) if attempt else None,
        percent=attempt.get("percent") if attempt and test.get("show_result", True) else None,
    )


async def my_tests(user: dict[str, Any], tab: str, page: PageParams, course: str | None = None) -> Page[MyTestOut]:
    if tab == "assigned":
        query = _visible_query(user, course)
        if query is None:
            return Page[MyTestOut].build([], 0, page)
    else:
        query = {"owner_id": user["_id"], "kind": {"$in": ["self", "module", "rci"]}}
    tests, total = await repository.test_page(query, page)
    attempts = await repository.attempts_for(user["_id"], [t["_id"] for t in tests])
    return Page[MyTestOut].build([_my_test(t, attempts.get(t["_id"])) for t in tests], total, page)


# ---------- starting ----------


async def _snapshot_items(test: dict[str, Any], seed: str) -> list[dict[str, Any]]:
    ids = [(s["name"], qid) for s in test["sections"] for qid in s["question_ids"]]
    questions = await questions_repo.get_many([qid for _, qid in ids])
    passages = await passages_repo.get_many(list({q["paragraph_id"] for q in questions.values() if q.get("paragraph_id")}))
    if test.get("shuffle_questions"):
        rng = random.Random(seed)
        by_section: dict[str, list[ObjectId]] = {}
        for name, qid in ids:
            by_section.setdefault(name, []).append(qid)
        ids = []
        for name, qids in by_section.items():
            rng.shuffle(qids)
            ids.extend((name, q) for q in qids)
    items = []
    for name, qid in ids:
        q = questions.get(qid)
        if q is None:
            continue  # deleted from the bank after the test was saved
        passage = passages.get(q.get("paragraph_id")) if q.get("paragraph_id") else None
        items.append(
            {
                "question_id": qid, "section": name, "snapshot": q,
                "passage": {"title": passage["title"], "text": passage["text"], "image_ids": passage.get("image_ids", [])} if passage else None,
                "answer": None, "visited": False, "marked": False,
            }
        )
    return items


async def _begin(user: dict[str, Any], test: dict[str, Any]) -> dict[str, Any]:
    existing = await repository.find_attempt(test["_id"], user["_id"])
    if existing is not None:
        if existing["status"] == "in_progress" and existing["expires_at"] + GRACE > utcnow():
            return existing
        if existing["status"] == "in_progress":
            await submit(user, str(existing["_id"]))
        raise ConflictError("You have already taken this test.")
    now = utcnow()
    expires = now + timedelta(minutes=test["duration_minutes"])
    if test.get("ends_at"):
        expires = min(expires, test["ends_at"])
    items = await _snapshot_items(test, f"{test['_id']}{user['_id']}")
    if not items:
        raise ValidationAppError("This test has no questions left. Ask your trainer to update it.")
    doc = await repository.insert_attempt(
        {
            "test_id": test["_id"], "user_id": user["_id"], "organization_id": user.get("institution_id"),  # the student's, also for platform tests
            "kind": test["kind"], "title": test["title"], "module": test.get("module"),
            "course": test.get("course") or test.get("application"),  # analytics group results by course
            "show_result": test.get("show_result", True),
            "show_answers": test.get("show_answers", False) or test["kind"] != "assigned",
            "status": "in_progress", "started_at": now, "expires_at": expires, "items": items,
            "score": None, "max_score": test["total_marks"], "percent": None,
        }
    )
    return doc or await repository.find_attempt(test["_id"], user["_id"])  # type: ignore[return-value]


async def start(user: dict[str, Any], test_id: str, course: str | None = None) -> AttemptOut:
    """`course`: the student's active course; an assigned test must belong to it."""
    oid = to_object_id(test_id, "Test")
    test = await repository.get_test(oid)
    if test is None:
        raise NotFoundError("Test not found.")
    if test["kind"] == "assigned":
        query = _visible_query(user, course)
        if query is None or not await repository.count_tests({**query, "_id": oid}):
            raise NotFoundError("Test not found.")
        now = utcnow()
        if test.get("starts_at") and test["starts_at"] > now:
            raise ConflictError("This test has not opened yet.")
        if test.get("ends_at") and test["ends_at"] < now and await repository.find_attempt(oid, user["_id"]) is None:
            raise ConflictError("This test has closed.")
    elif test.get("owner_id") != user["_id"]:
        raise NotFoundError("Test not found.")
    return _attempt_out(await _begin(user, test))


async def _own_test(
    user: dict[str, Any], kind: str, title: str, ids: list[ObjectId], minutes: int, course: str | None, **extra: Any
) -> dict[str, Any]:
    found = await questions_repo.get_many(ids)
    now = utcnow()
    return await repository.insert_test(
        {
            "kind": kind, "title": title, "description": "", "status": "published", "course": course,
            "owner_id": user["_id"], "organization_id": user.get("institution_id"),
            "sections": [{"name": "Questions", "question_ids": ids}], "question_count": len(ids),
            "total_marks": round(sum(found[i].get("marks", 1) for i in ids if i in found), 2),
            "duration_minutes": minutes, "show_result": True, "show_answers": True, "shuffle_questions": False,
            "assign": {}, "created_by": user["_id"], "created_by_name": user.get("full_name", ""),
            "created_at": now, "updated_at": now, **extra,
        }
    )


async def start_self_test(user: dict[str, Any], body: SelfTestIn, pools: tuple[str, ...], course: str | None) -> AttemptOut:
    ids, difficulty = await builder.self_test_questions(user, body, pools)
    # Named by what it covers; the list shows the date in the student's own time zone.
    snap = await registry.snapshot()
    names = {s.key: s.title for s in snap.skills} | {m.key: m.title for m in snap.modules}
    picked = [names.get(k, k) for k in [*body.components, *body.modules]]
    if body.area and body.modules:  # a weak spot from analytics: name the narrowest part
        module = snap.by_key.get(body.modules[0])
        area = next((a for a in module.areas if a.key == body.area), None) if module else None
        topic = next((t for t in area.topics if t.key == body.topic), None) if area and body.topic else None
        picked = [topic.title if topic else area.title if area else picked[0]]
    title = f"Practice test | {', '.join(picked[:3]) + ('...' if len(picked) > 3 else '') if picked else 'All skills'}"
    test = await _own_test(user, "self", title, ids, body.duration_minutes, course, difficulty=difficulty)
    return _attempt_out(await _begin(user, test))


async def start_module_test(user: dict[str, Any], module_key: str, pools: tuple[str, ...], course: str | None) -> AttemptOut:
    module = await registry.require_published(module_key)
    progress = await practice_repo.get_progress(user["_id"], module.key) or {}
    if progress.get("status") != "assessment_unlocked":
        raise ConflictError("Reach 80% accuracy in practice to unlock this module's test.")
    picks = await questions_repo.sample({**builder.approved(list(pools)), "module": module.key}, MODULE_TEST_SIZE)
    if len(picks) < 3:
        raise ValidationAppError("This module does not have enough approved questions for a test yet.")
    minutes = max(10, math.ceil(sum(p.get("duration", 60) for p in picks) / 60))
    ids = [p["_id"] for p in picks]
    test = await _own_test(user, "module", f"{module.title} - module test", ids, minutes, course, module=module.key)
    return _attempt_out(await _begin(user, test))


# ---------- during the test ----------


def _attempt_out(doc: dict[str, Any]) -> AttemptOut:
    seed = str(doc["_id"])
    sections = list(dict.fromkeys(item["section"] for item in doc["items"]))
    return AttemptOut(
        id=str(doc["_id"]), test_id=str(doc["test_id"]), title=doc["title"], kind=doc["kind"], status=doc["status"],
        started_at=doc["started_at"], expires_at=doc["expires_at"], server_now=utcnow(), sections=sections,
        items=[
            AttemptItemOut(
                index=i, section=item["section"],
                question=to_view(item["snapshot"], item.get("passage"), seed),
                answer=AnswerIn.model_validate(item["answer"]) if item.get("answer") else None,
                visited=item.get("visited", False), marked=item.get("marked", False),
            )
            for i, item in enumerate(doc["items"])
        ],
    )


async def _load(user: dict[str, Any], attempt_id: str) -> dict[str, Any]:
    doc = await repository.get_attempt(to_object_id(attempt_id, "Attempt"), user["_id"])
    if doc is None:
        raise NotFoundError("Attempt not found.")
    return doc


async def get_attempt(user: dict[str, Any], attempt_id: str) -> AttemptOut:
    doc = await _load(user, attempt_id)
    if doc["status"] == "in_progress" and doc["expires_at"] + GRACE <= utcnow():
        await submit(user, attempt_id)
        doc = await _load(user, attempt_id)
    return _attempt_out(doc)


async def save_item(user: dict[str, Any], attempt_id: str, index: int, body: SaveItemIn) -> None:
    doc = await _load(user, attempt_id)
    if doc["status"] != "in_progress":
        raise ConflictError("This test has already been submitted.")
    if doc["expires_at"] + GRACE <= utcnow():
        await submit(user, attempt_id)
        raise ConflictError("Time is up. Your test was submitted.")
    if not 0 <= index < len(doc["items"]):
        raise NotFoundError("Question not found.")
    fields: dict[str, Any] = {}
    if body.answer is not None:
        fields["answer"] = body.answer.model_dump(exclude_none=True)
        fields["visited"] = True
    if body.marked is not None:
        fields["marked"] = body.marked
    if body.visited is not None:
        fields["visited"] = body.visited or doc["items"][index].get("visited", False)
    if fields and not await repository.save_item(doc["_id"], index, fields):
        raise ConflictError("This test has already been submitted.")


async def submit(user: dict[str, Any], attempt_id: str) -> ResultOut:
    doc = await _load(user, attempt_id)
    if doc["status"] == "in_progress":
        results = await grading.grade_items(doc["items"])
        summary = grading.summarise(results)
        items = [{**item, "result": r.model_dump()} for item, r in zip(doc["items"], results, strict=True)]
        finished = await repository.finish(doc["_id"], {"items": items, **summary})
        if finished is not None:  # this request did the submission
            doc = finished
            if doc["kind"] == "module" and doc.get("module"):
                doc["module_passed"] = await grading.apply_module_result(user["_id"], doc["module"], summary["percent"])
                await repository.set_attempt_fields(doc["_id"], {"module_passed": doc["module_passed"]})
            await grading.refresh_level(user)
            await analytics.record(doc, user)
        else:
            doc = await _load(user, attempt_id)
    return _result_out(doc)


async def result(user: dict[str, Any], attempt_id: str) -> ResultOut:
    doc = await _load(user, attempt_id)
    if doc["status"] == "in_progress":
        if doc["expires_at"] + GRACE > utcnow():
            raise ConflictError("Submit the test to see your result.")
        return await submit(user, attempt_id)
    return _result_out(doc)


def _result_out(doc: dict[str, Any]) -> ResultOut:
    base = ResultOut(
        attempt_id=str(doc["_id"]), test_id=str(doc["test_id"]), title=doc["title"], kind=doc["kind"],
        submitted_at=doc.get("submitted_at") or utcnow(), show_result=doc.get("show_result", True),
        module_passed=doc.get("module_passed"),
        rci_score=doc.get("rci_score"),
        certificate_code=doc.get("certificate_code"),
    )
    if not base.show_result:
        return base
    seed = str(doc["_id"])
    base.score, base.max_score, base.percent = doc.get("score"), doc.get("max_score"), doc.get("percent")
    base.counts = doc.get("counts", {})
    show_answers = doc.get("show_answers", False)
    base.items = [
        ItemResultOut(
            index=i, section=item["section"],
            question=to_view(item["snapshot"], item.get("passage"), seed),
            answer=AnswerIn.model_validate(item["answer"]) if item.get("answer") else None,
            result=EvaluationOut.model_validate(item["result"]),
            correct_answer=correct_answer(item["snapshot"]) if show_answers else None,
            component=item["snapshot"]["component"], module=item["snapshot"]["module"],
            area=item["snapshot"].get("area"), topic=item["snapshot"].get("topic"),
        )
        for i, item in enumerate(doc["items"])
        if item.get("result")
    ]
    return base


async def history(user: dict[str, Any], page: PageParams) -> Page[MyTestOut]:
    rows, total = await repository.attempt_page({"user_id": user["_id"], "status": "submitted"}, page)
    tests = await repository.get_tests(list({r["test_id"] for r in rows}))
    items = [_my_test(tests[r["test_id"]], r) for r in rows if r["test_id"] in tests]
    return Page[MyTestOut].build(items, total, page)
