"""MongoDB access for `enrollments`: one document per student and course.

The student's name, email, pass-out year and branch are copied in when the request
is made, so the approval list can search and show them without a join.
"""

from typing import Any

from bson import ObjectId
from pymongo import UpdateOne
from pymongo.errors import BulkWriteError

from app.core.pagination import PageParams
from app.db.mongo import get_db
from app.db.utils import utcnow


def _col():  # type: ignore[no-untyped-def]
    return get_db().enrollments


def _student(user: dict[str, Any]) -> dict[str, Any]:
    return {
        "full_name": user.get("full_name", ""),
        "email": user.get("email", ""),
        "passout_year": user.get("passout_year"),
        "branch": user.get("branch"),
    }


async def request(user: dict[str, Any], org_id: ObjectId, courses: list[str]) -> None:
    """Ask for courses: new ones start pending, rejected ones go back to pending, approved stay."""
    now = utcnow()
    ops = [
        UpdateOne(
            {"user_id": user["_id"], "course": course, "status": {"$ne": "approved"}},
            {
                "$set": {"status": "pending", "org_id": org_id, "requested_at": now, "decided_at": None,
                         "decided_by": None, "note": "", **_student(user)},
                "$setOnInsert": {"user_id": user["_id"], "course": course, "created_at": now},
            },
            upsert=True,
        )
        for course in courses
    ]
    if ops:
        try:
            await _col().bulk_write(ops, ordered=False)
        except BulkWriteError as exc:  # an already-approved course hits the unique index: leave it
            if any(error.get("code") != 11000 for error in exc.details.get("writeErrors", [])):
                raise


async def set_approved(user: dict[str, Any], org_id: ObjectId, courses: list[str], by: ObjectId | None) -> None:
    """Staff enrol a student directly (onboarding, profile edit): approved straight away."""
    now = utcnow()
    ops = [
        UpdateOne(
            {"user_id": user["_id"], "course": course},
            {
                "$set": {"status": "approved", "org_id": org_id, "decided_at": now, "decided_by": by, **_student(user)},
                "$setOnInsert": {"user_id": user["_id"], "course": course, "requested_at": now,
                                 "created_at": now, "note": ""},
            },
            upsert=True,
        )
        for course in courses
    ]
    if ops:
        await _col().bulk_write(ops, ordered=False)


async def remove_other_courses(user_id: ObjectId, keep: list[str]) -> None:
    await _col().delete_many({"user_id": user_id, "course": {"$nin": keep}})


async def for_user(user_id: ObjectId) -> list[dict[str, Any]]:
    return await _col().find({"user_id": user_id}).sort("requested_at", 1).to_list(length=50)


async def courses_for_users(user_ids: list[ObjectId]) -> dict[ObjectId, list[dict[str, Any]]]:
    """user id -> their enrollments (course and status), for one page of students."""
    if not user_ids:
        return {}
    out: dict[ObjectId, list[dict[str, Any]]] = {}
    cursor = _col().find({"user_id": {"$in": user_ids}}, {"user_id": 1, "course": 1, "status": 1})
    async for doc in cursor:
        out.setdefault(doc["user_id"], []).append(doc)
    return out


async def page(query: dict[str, Any], params: PageParams) -> tuple[list[dict[str, Any]], int]:
    cursor = _col().find(query).sort([("status", -1), ("requested_at", -1)]).skip(params.skip).limit(params.size)
    return await cursor.to_list(length=params.size), await _col().count_documents(query)


async def decide(ids: list[ObjectId], scope: dict[str, Any], status: str, by: ObjectId, note: str) -> int:
    result = await _col().update_many(
        {"_id": {"$in": ids}, **scope},
        {"$set": {"status": status, "decided_at": utcnow(), "decided_by": by, "note": note}},
    )
    return result.modified_count


async def sync_student(user: dict[str, Any]) -> None:
    """Keep the copied name / year / branch in step after a profile change."""
    await _col().update_many({"user_id": user["_id"]}, {"$set": _student(user)})


async def has_any(user_id: ObjectId) -> bool:
    return await _col().find_one({"user_id": user_id}, {"_id": 1}) is not None
