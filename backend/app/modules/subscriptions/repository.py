"""MongoDB access for the `subscriptions` collection."""

from datetime import datetime
from typing import Any

from bson import ObjectId

from app.db.mongo import get_db
from app.db.utils import utcnow


async def latest_active(user_id: ObjectId) -> dict[str, Any] | None:
    now = utcnow()
    return await get_db().subscriptions.find_one(
        {"user_id": user_id, "starts_at": {"$lte": now}, "ends_at": {"$gt": now}},
        sort=[("ends_at", -1)],
    )


async def latest(user_id: ObjectId) -> dict[str, Any] | None:
    return await get_db().subscriptions.find_one({"user_id": user_id}, sort=[("ends_at", -1)])


async def create(
    *, user_id: ObjectId, plan_id: str, source: str, starts_at: datetime, ends_at: datetime
) -> dict[str, Any]:
    doc = {
        "user_id": user_id,
        "plan_id": plan_id,
        "source": source,
        "starts_at": starts_at,
        "ends_at": ends_at,
        "created_at": utcnow(),
    }
    result = await get_db().subscriptions.insert_one(doc)
    doc["_id"] = result.inserted_id
    return doc


async def create_many(docs: list[dict[str, Any]]) -> None:
    if docs:
        now = utcnow()
        await get_db().subscriptions.insert_many([{**doc, "created_at": now} for doc in docs])
