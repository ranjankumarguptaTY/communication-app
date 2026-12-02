"""MongoDB access for institutions, groups and mocks."""

from typing import Any

from bson import ObjectId
from pymongo.errors import DuplicateKeyError

from app.core.errors import ConflictError
from app.db.mongo import get_db
from app.db.utils import utcnow

# ---------- institutions ----------


async def create_institution(name: str, contact_email: str, seats: int) -> dict[str, Any]:
    doc = {
        "name": name.strip(),
        "contact_email": contact_email.lower(),
        "seats": seats,
        "created_at": utcnow(),
    }
    result = await get_db().institutions.insert_one(doc)
    doc["_id"] = result.inserted_id
    return doc


async def get_institution(institution_id: ObjectId) -> dict[str, Any] | None:
    return await get_db().institutions.find_one({"_id": institution_id})


async def list_institutions() -> list[dict[str, Any]]:
    return await get_db().institutions.find().sort("created_at", -1).to_list(length=200)


async def count_members(institution_id: ObjectId) -> int:
    return await get_db().users.count_documents({"institution_id": institution_id})


# ---------- groups ----------


async def create_group(institution_id: ObjectId, name: str) -> dict[str, Any]:
    doc = {"institution_id": institution_id, "name": name.strip(), "created_at": utcnow()}
    try:
        result = await get_db().groups.insert_one(doc)
    except DuplicateKeyError as exc:
        raise ConflictError("A group with this name already exists.") from exc
    doc["_id"] = result.inserted_id
    return doc


async def list_groups(institution_id: ObjectId) -> list[dict[str, Any]]:
    return await get_db().groups.find({"institution_id": institution_id}).sort("name", 1).to_list(length=500)


async def get_group(group_id: ObjectId, institution_id: ObjectId) -> dict[str, Any] | None:
    return await get_db().groups.find_one({"_id": group_id, "institution_id": institution_id})


async def delete_group(group_id: ObjectId, institution_id: ObjectId) -> bool:
    result = await get_db().groups.delete_one({"_id": group_id, "institution_id": institution_id})
    return result.deleted_count == 1


async def group_member_counts(group_ids: list[ObjectId]) -> dict[ObjectId, int]:
    pipeline = [
        {"$match": {"group_ids": {"$in": group_ids}}},
        {"$unwind": "$group_ids"},
        {"$match": {"group_ids": {"$in": group_ids}}},
        {"$group": {"_id": "$group_ids", "count": {"$sum": 1}}},
    ]
    rows = await get_db().users.aggregate(pipeline).to_list(length=None)
    return {row["_id"]: row["count"] for row in rows}


async def members_of(institution_id: ObjectId, group_id: ObjectId | None) -> list[dict[str, Any]]:
    query: dict[str, Any] = {"institution_id": institution_id, "role": "learner"}
    if group_id is not None:
        query["group_ids"] = group_id
    cursor = get_db().users.find(query, {"password_hash": 0}).sort("full_name", 1)
    return await cursor.to_list(length=5000)


# ---------- mocks ----------


async def create_mock(doc: dict[str, Any]) -> dict[str, Any]:
    doc = {**doc, "created_at": utcnow()}
    result = await get_db().mocks.insert_one(doc)
    doc["_id"] = result.inserted_id
    return doc


async def list_mocks(institution_id: ObjectId) -> list[dict[str, Any]]:
    return await get_db().mocks.find({"institution_id": institution_id}).sort("created_at", -1).to_list(length=200)


async def get_mock(mock_id: ObjectId) -> dict[str, Any] | None:
    return await get_db().mocks.find_one({"_id": mock_id})


async def mocks_for_learner(group_ids: list[ObjectId], email: str) -> list[dict[str, Any]]:
    query = {"$or": [{"assigned_group_ids": {"$in": group_ids}}, {"assigned_emails": email.lower()}]}
    return await get_db().mocks.find(query).sort("created_at", -1).to_list(length=100)
