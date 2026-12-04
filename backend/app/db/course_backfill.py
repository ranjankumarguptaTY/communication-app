"""One-off: give results from before courses existed the course they belong to.

Analytics group every score by course, so tests, attempts, interviews, group
discussions and `item_results` rows all carry `course`. Rows already tagged
(even with None, e.g. staff) are left alone, so this runs once and is cheap
after that.

- Tests: their old `application` (the pool they drew from).
- Attempts: their test's course.
- Everything else: the student's first approved course, or their first course
  if none is approved yet.
"""

import logging
from typing import Any

from bson import ObjectId

from app.db.mongo import get_db

logger = logging.getLogger("rhetora.seed")

UNTAGGED: dict[str, Any] = {"course": {"$exists": False}}


async def _first_courses(user_ids: list[ObjectId]) -> dict[ObjectId, str]:
    """Each student's first approved course, else their first course of any status."""
    cursor = get_db().enrollments.find({"user_id": {"$in": user_ids}}, {"user_id": 1, "course": 1, "status": 1, "requested_at": 1})
    rows = await cursor.to_list(length=None)
    rows.sort(key=lambda e: (e.get("status") != "approved", str(e.get("requested_at") or "")))
    first: dict[ObjectId, str] = {}
    for e in rows:
        first.setdefault(e["user_id"], e["course"])
    return first


async def _by_student(collection: str, query: dict[str, Any]) -> int:
    """Tag `collection` rows matching `query` with each student's first course."""
    col = get_db()[collection]
    user_ids = list(await col.distinct("user_id", {**query, **UNTAGGED}))
    if not user_ids:
        return 0
    first = await _first_courses(user_ids)
    changed = 0
    for uid in user_ids:
        result = await col.update_many({**query, **UNTAGGED, "user_id": uid}, {"$set": {"course": first.get(uid)}})
        changed += result.modified_count
    return changed


async def backfill_courses() -> None:
    db = get_db()
    changed = 0
    # Tests and their attempts: the test's pool was its course.
    async for test in db.tests.find(UNTAGGED, {"application": 1}):
        await db.tests.update_one({"_id": test["_id"]}, {"$set": {"course": test.get("application")}})
        changed += 1
    test_ids = await db.test_attempts.distinct("test_id", UNTAGGED)
    if test_ids:
        courses = {t["_id"]: t.get("course") async for t in db.tests.find({"_id": {"$in": test_ids}}, {"course": 1})}
        for test_id in test_ids:
            result = await db.test_attempts.update_many({**UNTAGGED, "test_id": test_id}, {"$set": {"course": courses.get(test_id)}})
            changed += result.modified_count
    # Result rows of tests: the attempt's course.
    attempt_ids = await db.item_results.distinct("attempt_id", {**UNTAGGED, "pillar": "tests"})
    if attempt_ids:
        cursor = db.test_attempts.find({"_id": {"$in": attempt_ids}}, {"course": 1})
        by_course: dict[str | None, list[ObjectId]] = {}
        async for a in cursor:
            by_course.setdefault(a.get("course"), []).append(a["_id"])
        for course, ids in by_course.items():
            result = await db.item_results.update_many({**UNTAGGED, "attempt_id": {"$in": ids}}, {"$set": {"course": course}})
            changed += result.modified_count
    # The rest: the student's first course.
    changed += await _by_student("interviews", {})
    changed += await _by_student("group_discussions", {})
    changed += await _by_student("item_results", {})
    changed += await _by_student("ielts_answers", {})
    if changed:
        logger.info("Tagged %d older records with their course", changed)
