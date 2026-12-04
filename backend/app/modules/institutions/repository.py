"""MongoDB access for organisations (the `institutions` collection), and groups.

The application itself is an organisation too (`key: "platform"`, `is_global: true`);
it holds platform staff and is excluded from every listing.
"""

import re
from typing import Any

from bson import ObjectId
from pymongo import ReturnDocument
from pymongo.errors import DuplicateKeyError

from app.core.errors import ConflictError
from app.core.pagination import PageParams, search_filter
from app.db.mongo import get_db
from app.db.utils import utcnow
from app.domain.permissions import GLOBAL_ORG_KEY

NOT_GLOBAL: dict[str, Any] = {"is_global": {"$ne": True}}
LEARNER_PROJECTION = {"password_hash": 0}
EXPORT_CAP = 10_000

# ---------- organisations ----------


async def ensure_global_org() -> ObjectId:
    doc = await get_db().institutions.find_one_and_update(
        {"key": GLOBAL_ORG_KEY},
        {
            "$setOnInsert": {
                "key": GLOBAL_ORG_KEY,
                "name": "Rhetora platform",
                "contact_email": "",
                "seats": 0,
                "is_global": True,
                "created_at": utcnow(),
            }
        },
        upsert=True,
        return_document=ReturnDocument.AFTER,
        projection={"_id": 1},
    )
    return doc["_id"]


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


async def list_institutions(search: str | None, page: PageParams) -> tuple[list[dict[str, Any]], int]:
    query = {**NOT_GLOBAL, **search_filter(search, ("name", "contact_email"))}
    cursor = get_db().institutions.find(query).sort("created_at", -1).skip(page.skip).limit(page.size)
    return await cursor.to_list(length=page.size), await get_db().institutions.count_documents(query)


async def names_for(ids: list[ObjectId]) -> dict[ObjectId, str]:
    if not ids:
        return {}
    cursor = get_db().institutions.find({"_id": {"$in": ids}}, {"name": 1})
    return {doc["_id"]: doc["name"] for doc in await cursor.to_list(length=len(ids))}


async def count_members(institution_id: ObjectId) -> int:
    """Seats are licences for learners; staff do not use one."""
    return await get_db().users.count_documents({"institution_id": institution_id, "role": "learner"})


# ---------- groups ----------


async def create_group(institution_id: ObjectId, name: str, rule: dict[str, Any] | None = None) -> dict[str, Any]:
    doc = {"institution_id": institution_id, "name": name.strip(), "rule": rule, "created_at": utcnow()}
    try:
        result = await get_db().groups.insert_one(doc)
    except DuplicateKeyError as exc:
        raise ConflictError("A group with this name already exists.") from exc
    doc["_id"] = result.inserted_id
    return doc


async def group_names(group_ids: list[ObjectId]) -> list[str]:
    """Names of the given batches, for a student's own profile."""
    if not group_ids:
        return []
    cursor = get_db().groups.find({"_id": {"$in": group_ids}}, {"name": 1}).sort("name", 1)
    return [doc["name"] for doc in await cursor.to_list(length=len(group_ids))]


async def list_groups(
    institution_id: ObjectId, search: str | None, page: PageParams
) -> tuple[list[dict[str, Any]], int]:
    query = {"institution_id": institution_id, **search_filter(search, ("name",))}
    cursor = get_db().groups.find(query).sort("name", 1).skip(page.skip).limit(page.size)
    return await cursor.to_list(length=page.size), await get_db().groups.count_documents(query)


async def groups_for_picker(institution_id: ObjectId | None, limit: int = 100) -> list[dict[str, Any]]:
    """Batches to choose from: one organisation's, or every organisation's (None)."""
    query = {} if institution_id is None else {"institution_id": institution_id}
    cursor = get_db().groups.find(query, {"name": 1, "institution_id": 1}).sort("name", 1).limit(limit)
    return await cursor.to_list(length=limit)


async def get_group(group_id: ObjectId, institution_id: ObjectId | None) -> dict[str, Any] | None:
    """A batch of that organisation; `None` accepts a batch of any organisation (platform tests)."""
    query: dict[str, Any] = {"_id": group_id}
    if institution_id is not None:
        query["institution_id"] = institution_id
    return await get_db().groups.find_one(query)


RULE_GROUPS_CAP = 500
PLACE_CAP = 5_000
_NO_BATCH: dict[str, Any] = {"$or": [{"group_ids": {"$exists": False}}, {"group_ids": {"$size": 0}}]}


async def rule_groups(institution_id: ObjectId) -> list[dict[str, Any]]:
    """An organisation's batches that carry a rule (new students are matched against them)."""
    cursor = get_db().groups.find(
        {"institution_id": institution_id, "rule": {"$ne": None}}, {"name": 1, "rule": 1}
    ).sort("name", 1).limit(RULE_GROUPS_CAP)
    return await cursor.to_list(length=RULE_GROUPS_CAP)


async def set_group_rule(group_id: ObjectId, institution_id: ObjectId, rule: dict[str, Any] | None) -> dict[str, Any] | None:
    return await get_db().groups.find_one_and_update(
        {"_id": group_id, "institution_id": institution_id}, {"$set": {"rule": rule}},
        return_document=ReturnDocument.AFTER,
    )


async def group_names_by_id(group_ids: list[ObjectId]) -> dict[ObjectId, str]:
    if not group_ids:
        return {}
    cursor = get_db().groups.find({"_id": {"$in": group_ids}}, {"name": 1})
    return {doc["_id"]: doc["name"] for doc in await cursor.to_list(length=len(group_ids))}


async def unbatched_matching(institution_id: ObjectId, rule: dict[str, Any]) -> list[ObjectId]:
    """Students of the organisation in no batch whose branch and year fit the rule."""
    query: dict[str, Any] = {"institution_id": institution_id, "role": "learner", **_NO_BATCH}
    if rule.get("branch") is not None:
        query["branch"] = {"$regex": f"^{re.escape(rule['branch'])}$", "$options": "i"}
    if rule.get("passout_year") is not None:
        query["passout_year"] = rule["passout_year"]
    cursor = get_db().users.find(query, {"_id": 1}).limit(PLACE_CAP)
    return [doc["_id"] for doc in await cursor.to_list(length=PLACE_CAP)]


async def set_batch_choices(user_id: ObjectId, choices: list[ObjectId]) -> None:
    await get_db().users.update_one({"_id": user_id}, {"$set": {"batch_choices": choices}})


async def clear_batch_choices(user_ids: list[ObjectId]) -> None:
    await get_db().users.update_many({"_id": {"$in": user_ids}}, {"$unset": {"batch_choices": ""}})


async def waiting_page(institution_id: ObjectId, page: PageParams) -> tuple[list[dict[str, Any]], int]:
    """Students waiting for staff to pick their batch, oldest first."""
    query = {"institution_id": institution_id, "role": "learner", "batch_choices": {"$exists": True}}
    projection = {"full_name": 1, "email": 1, "branch": 1, "passout_year": 1, "batch_choices": 1}
    cursor = get_db().users.find(query, projection).sort("created_at", 1).skip(page.skip).limit(page.size)
    return await cursor.to_list(length=page.size), await get_db().users.count_documents(query)


async def delete_group(group_id: ObjectId, institution_id: ObjectId) -> bool:
    result = await get_db().groups.delete_one({"_id": group_id, "institution_id": institution_id})
    if result.deleted_count == 1:
        await get_db().users.update_many({"group_ids": group_id}, {"$pull": {"group_ids": group_id}})
        await get_db().users.update_many({"batch_choices": group_id}, {"$pull": {"batch_choices": group_id}})
        await get_db().users.update_many(
            {"institution_id": institution_id, "batch_choices": {"$size": 0}}, {"$unset": {"batch_choices": ""}}
        )
    return result.deleted_count == 1


async def group_member_counts(group_ids: list[ObjectId]) -> dict[ObjectId, int]:
    pipeline = [
        {"$match": {"group_ids": {"$in": group_ids}}},
        {"$unwind": "$group_ids"},
        {"$match": {"group_ids": {"$in": group_ids}}},
        {"$group": {"_id": "$group_ids", "count": {"$sum": 1}}},
    ]
    cursor = await get_db().users.aggregate(pipeline)
    rows = await cursor.to_list(length=None)
    return {row["_id"]: row["count"] for row in rows}


def _learner_query(institution_id: ObjectId, group_id: ObjectId | None) -> dict[str, Any]:
    query: dict[str, Any] = {"institution_id": institution_id, "role": "learner"}
    if group_id is not None:
        query["group_ids"] = group_id
    return query


async def learner_page(
    institution_id: ObjectId, group_id: ObjectId | None, search: str | None, page: PageParams,
    filters: dict[str, Any],
) -> tuple[list[dict[str, Any]], int]:
    query = {**_learner_query(institution_id, group_id), **search_filter(search, ("full_name", "email")), **filters}
    cursor = (
        get_db().users.find(query, LEARNER_PROJECTION)
        .sort("full_name", 1).skip(page.skip).limit(page.size)
    )
    return await cursor.to_list(length=page.size), await get_db().users.count_documents(query)


async def learner_facets(institution_id: ObjectId | None) -> tuple[list[int], list[str]]:
    """Pass-out years and branches of an organisation's students (None: every organisation's)."""
    query: dict[str, Any] = {"role": "learner"}
    if institution_id is not None:
        query["institution_id"] = institution_id
    years = await get_db().users.distinct("passout_year", query)
    branches = await get_db().users.distinct("branch", query)
    return sorted(y for y in years if y is not None), sorted(b for b in branches if b)


async def learner_ids(institution_id: ObjectId, group_id: ObjectId | None) -> list[ObjectId]:
    cursor = get_db().users.find(_learner_query(institution_id, group_id), {"_id": 1})
    return [doc["_id"] for doc in await cursor.to_list(length=None)]


async def learners_for_export(institution_id: ObjectId, group_id: ObjectId | None) -> list[dict[str, Any]]:
    cursor = (
        get_db().users.find(_learner_query(institution_id, group_id), LEARNER_PROJECTION)
        .sort("full_name", 1).limit(EXPORT_CAP)
    )
    return await cursor.to_list(length=EXPORT_CAP)
