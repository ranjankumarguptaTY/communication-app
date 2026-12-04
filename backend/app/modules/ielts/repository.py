"""MongoDB access for `ielts_answers`: one document per graded IELTS answer, with its band."""

from datetime import datetime
from typing import Any

from bson import ObjectId

from app.db.mongo import get_db
from app.domain.ielts import BAND_WINDOW


def _col():  # type: ignore[no-untyped-def]
    return get_db().ielts_answers


async def insert(doc: dict[str, Any]) -> ObjectId:
    return (await _col().insert_one(doc)).inserted_id


async def recent_bands(user_id: ObjectId) -> dict[str, list[float]]:
    """Per section, the latest bands (newest first), at most BAND_WINDOW each."""
    pipeline = [
        {"$match": {"user_id": user_id}},
        {"$sort": {"created_at": -1}},
        {"$group": {"_id": "$section", "bands": {"$push": "$band"}, "answers": {"$sum": 1}}},
        {"$project": {"bands": {"$slice": ["$bands", BAND_WINDOW]}, "answers": 1}},
    ]
    cursor = await _col().aggregate(pipeline)
    return {row["_id"]: row["bands"] for row in await cursor.to_list(length=None)}


async def answer_counts(user_id: ObjectId) -> dict[str, int]:
    pipeline = [{"$match": {"user_id": user_id}}, {"$group": {"_id": "$section", "n": {"$sum": 1}}}]
    cursor = await _col().aggregate(pipeline)
    return {row["_id"]: row["n"] for row in await cursor.to_list(length=None)}


async def answered_ids_since(user_id: ObjectId, section: str, since: datetime | None) -> list[ObjectId]:
    """Different questions of a section the student answered since `since` (all time when None)."""
    match: dict[str, Any] = {"user_id": user_id, "section": section, **({"created_at": {"$gte": since}} if since else {})}
    return list(await _col().distinct("question_id", match))


async def last_answered(user_id: ObjectId) -> list[tuple[str, datetime]]:
    """(section, when it was last answered) for every different question the student answered."""
    pipeline = [
        {"$match": {"user_id": user_id}},
        {"$group": {"_id": {"s": "$section", "q": "$question_id"}, "last": {"$max": "$created_at"}}},
        {"$project": {"_id": 0, "s": "$_id.s", "last": 1}},
    ]
    cursor = await _col().aggregate(pipeline)
    return [(row["s"], row["last"]) for row in await cursor.to_list(length=None)]


async def recent_question_ids(user_id: ObjectId, section: str, limit: int) -> list[ObjectId]:
    cursor = _col().find({"user_id": user_id, "section": section}, {"question_id": 1}).sort("created_at", -1).limit(limit)
    return [doc["question_id"] async for doc in cursor]


async def bands_for_users(
    user_ids: list[ObjectId], course: str | None = None
) -> dict[ObjectId, dict[str, list[float]]]:
    """Per student and section, their latest bands - for staff analytics (optionally one course's)."""
    if not user_ids:
        return {}
    pipeline = [
        {"$match": {"user_id": {"$in": user_ids}, **({"course": course} if course else {})}},
        {"$sort": {"created_at": -1}},
        {"$group": {"_id": {"u": "$user_id", "s": "$section"}, "bands": {"$push": "$band"}}},
        {"$project": {"bands": {"$slice": ["$bands", BAND_WINDOW]}}},
    ]
    cursor = await _col().aggregate(pipeline)
    out: dict[ObjectId, dict[str, list[float]]] = {}
    for row in await cursor.to_list(length=None):
        out.setdefault(row["_id"]["u"], {})[row["_id"]["s"]] = row["bands"]
    return out


async def count_since(user_id: ObjectId, section: str, since: datetime | None) -> int:
    return await _col().count_documents({**{"user_id": user_id, **({"created_at": {"$gte": since}} if since else {})}, "section": section})
