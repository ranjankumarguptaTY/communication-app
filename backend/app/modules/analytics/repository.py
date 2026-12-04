"""MongoDB access for analytics.

`item_results` holds one flat row per graded question of a submitted test
(written once, at submission), so every level of the test tree is a single
indexed `$group`. The performance tree reads students, tests and attempts.
"""

from typing import Any

from bson import ObjectId
from pymongo.errors import BulkWriteError

from app.core.pagination import PageParams
from app.db.mongo import get_db

COHORT_CAP = 20_000
STUDENT_FIELDS = {"full_name": 1, "email": 1, "passout_year": 1, "branch": 1, "group_ids": 1, "level": 1}


def _results():  # type: ignore[no-untyped-def]
    return get_db().item_results


async def insert_results(rows: list[dict[str, Any]]) -> None:
    if not rows:
        return
    try:
        await _results().insert_many(rows, ordered=False)
    except BulkWriteError as exc:  # rows already recorded (unique attempt + index) are skipped
        if any(e.get("code") != 11000 for e in exc.details.get("writeErrors", [])):
            raise


async def tag_untagged_as_tests() -> None:
    await _results().update_many({"pillar": {"$exists": False}}, {"$set": {"pillar": "tests"}})


async def levels_of(user_ids: list[ObjectId]) -> dict[ObjectId, str]:
    """Each student's level group, for the group counts in the test tree."""
    if not user_ids:
        return {}
    cursor = get_db().users.find({"_id": {"$in": user_ids}}, {"level": 1})
    return {doc["_id"]: doc.get("level") or "beginner" for doc in await cursor.to_list(length=None)}


async def tests_assign(test_ids: list[ObjectId]) -> dict[ObjectId, dict[str, Any]]:
    """Who each test is assigned to, for completion in the test tree."""
    cursor = get_db().tests.find({"_id": {"$in": test_ids}, "kind": "assigned"}, {"assign": 1})
    return {doc["_id"]: doc for doc in await cursor.to_list(length=None)}


async def pillar_scores(user_ids: list[ObjectId], course: str | None = None) -> dict[ObjectId, dict[str, float]]:
    """Per student, their average percent in practice and interview prep (optionally one course's)."""
    if not user_ids:
        return {}
    match: dict[str, Any] = {"user_id": {"$in": user_ids}, "pillar": {"$in": ["practice", "interview"]}}
    if course:
        match["course"] = course
    pipeline = [
        {"$match": match},
        {"$group": {"_id": {"u": "$user_id", "p": "$pillar"}, "score": {"$sum": "$score"}, "max": {"$sum": "$max_score"}}},
    ]
    cursor = await _results().aggregate(pipeline)
    out: dict[ObjectId, dict[str, float]] = {}
    for row in await cursor.to_list(length=None):
        if row["max"]:
            out.setdefault(row["_id"]["u"], {})[row["_id"]["p"]] = row["score"] / row["max"] * 100
    return out


async def has_results() -> bool:
    return await _results().find_one({}, {"_id": 1}) is not None


def _verdict(name: str) -> dict[str, Any]:
    return {"$sum": {"$cond": [{"$eq": ["$verdict", name]}, 1, 0]}}


async def tree_page(
    match: dict[str, Any], field: str, sort: dict[str, int], page: PageParams
) -> tuple[list[dict[str, Any]], int]:
    """Results under `match`, grouped by `field`, one page of groups."""
    group: dict[str, Any] = {
        "_id": f"${field}",
        "score": {"$sum": "$score"},
        "max_score": {"$sum": "$max_score"},
        "answers": {"$sum": 1},
        "users": {"$addToSet": "$user_id"},
        "correct": _verdict("correct"),
        "partly": _verdict("partly"),
        "wrong": _verdict("wrong"),
        "unanswered": _verdict("unanswered"),
        "submitted_at": {"$max": "$submitted_at"},
        # Latest row first (see the $sort below), so $first is the most recent.
        **{f: {"$first": f"${f}"} for f in ("test_title", "question_title", "type", "verdict", "reason",
                                          "component", "module", "area", "topic")},
    }
    pipeline: list[dict[str, Any]] = [
        {"$match": match},
        {"$sort": {"submitted_at": -1}},
        {"$group": group},
        {"$set": {"students": {"$size": "$users"}}},
        {"$sort": sort},
        {"$facet": {"items": [{"$skip": page.skip}, {"$limit": page.size}], "total": [{"$count": "n"}]}},
    ]
    cursor = await _results().aggregate(pipeline)
    out = (await cursor.to_list(length=1))[0]
    return out["items"], (out["total"][0]["n"] if out["total"] else 0)


# ---------- cohort (performance tree, staff filters) ----------


async def cohort(org_id: ObjectId, filters: dict[str, Any]) -> list[dict[str, Any]]:
    query = {"institution_id": org_id, "role": "learner", **filters}
    cursor = get_db().users.find(query, STUDENT_FIELDS).sort("full_name", 1).limit(COHORT_CAP)
    return await cursor.to_list(length=COHORT_CAP)


async def course_student_ids(org_id: ObjectId, course: str) -> list[ObjectId]:
    """Students of the organisation with an approved enrollment in `course`."""
    ids = await get_db().enrollments.distinct("user_id", {"org_id": org_id, "course": course, "status": "approved"})
    return list(ids)


async def student_courses(user_id: ObjectId) -> list[str]:
    """The courses a student is enrolled in (approved), oldest first."""
    cursor = get_db().enrollments.find({"user_id": user_id, "status": "approved"}, {"course": 1}).sort("requested_at", 1)
    return [doc["course"] for doc in await cursor.to_list(length=50)]


async def cohort_ids(org_id: ObjectId, filters: dict[str, Any]) -> list[ObjectId]:
    query = {"institution_id": org_id, "role": "learner", **filters}
    cursor = get_db().users.find(query, {"_id": 1}).limit(COHORT_CAP)
    return [doc["_id"] for doc in await cursor.to_list(length=COHORT_CAP)]


async def group_names(org_id: ObjectId) -> dict[ObjectId, str]:
    cursor = get_db().groups.find({"institution_id": org_id}, {"name": 1})
    return {doc["_id"]: doc["name"] for doc in await cursor.to_list(length=None)}


async def open_assigned_tests(org_id: ObjectId, now: Any, course: str | None = None) -> list[dict[str, Any]]:
    """Published and closed assigned tests that have opened: students were expected to take them.

    The organisation's own tests and the platform's tests (which reach every organisation).
    """
    query: dict[str, Any] = {
        "kind": "assigned", "status": {"$in": ["published", "closed"]},
        "$and": [
            {"$or": [{"organization_id": org_id}, {"audience": "all"}]},
            {"$or": [{"starts_at": None}, {"starts_at": {"$lte": now}}]},
        ],
    }
    if course:
        query["course"] = course
    cursor = get_db().tests.find(query, {"assign": 1})
    return await cursor.to_list(length=None)


async def assigned_attempts(user_ids: list[ObjectId], course: str | None = None) -> dict[ObjectId, dict[str, Any]]:
    """Per student: the assigned tests they submitted and the sum of their scores (optionally one course's)."""
    if not user_ids:
        return {}
    match: dict[str, Any] = {"user_id": {"$in": user_ids}, "status": "submitted", "kind": "assigned"}
    if course:
        match["course"] = course
    pipeline = [
        {"$match": match},
        {"$group": {"_id": "$user_id", "tests": {"$addToSet": "$test_id"}, "total": {"$sum": "$percent"}, "count": {"$sum": 1}}},
    ]
    cursor = await get_db().test_attempts.aggregate(pipeline)
    return {row["_id"]: row for row in await cursor.to_list(length=None)}


# ---------- backfill ----------


async def submitted_attempts(batch: int = 500):  # type: ignore[no-untyped-def]
    """Every submitted attempt, for the one-off backfill of `item_results`."""
    cursor = get_db().test_attempts.find({"status": "submitted"}).batch_size(batch)
    async for doc in cursor:
        yield doc


async def orgs_of(user_ids: list[ObjectId]) -> dict[ObjectId, ObjectId | None]:
    cursor = get_db().users.find({"_id": {"$in": user_ids}}, {"institution_id": 1})
    return {doc["_id"]: doc.get("institution_id") for doc in await cursor.to_list(length=None)}
