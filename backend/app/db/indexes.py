"""Create collection indexes at startup (idempotent)."""

from pymongo import ASCENDING, DESCENDING, IndexModel

from app.db.mongo import get_db


async def ensure_indexes() -> None:
    db = get_db()
    await db.users.create_indexes(
        [
            IndexModel([("email", ASCENDING)], unique=True),
            IndexModel([("institution_id", ASCENDING), ("group_ids", ASCENDING)]),
        ]
    )
    await db.refresh_tokens.create_indexes(
        [
            IndexModel([("token_hash", ASCENDING)], unique=True),
            IndexModel([("family_id", ASCENDING)]),
            IndexModel([("expires_at", ASCENDING)], expireAfterSeconds=0),
        ]
    )
    await db.subscriptions.create_index([("user_id", ASCENDING), ("ends_at", DESCENDING)])
    await db.exercises.create_indexes(
        [
            IndexModel([("key", ASCENDING)], unique=True),
            IndexModel([("module", ASCENDING), ("difficulty", ASCENDING)]),
        ]
    )
    await db.attempts.create_index([("user_id", ASCENDING), ("module", ASCENDING), ("created_at", DESCENDING)])
    await db.module_progress.create_index([("user_id", ASCENDING), ("module", ASCENDING)], unique=True)
    await db.assessment_sessions.create_index([("user_id", ASCENDING), ("kind", ASCENDING), ("status", ASCENDING)])
    await db.certificates.create_indexes(
        [
            IndexModel([("verify_code", ASCENDING)], unique=True),
            IndexModel([("user_id", ASCENDING), ("issued_at", DESCENDING)]),
        ]
    )
    await db.interviews.create_index([("user_id", ASCENDING), ("created_at", DESCENDING)])
    await db.groups.create_index([("institution_id", ASCENDING), ("name", ASCENDING)], unique=True)
    await db.mocks.create_indexes(
        [
            IndexModel([("institution_id", ASCENDING), ("created_at", DESCENDING)]),
            IndexModel([("assigned_group_ids", ASCENDING)]),
            IndexModel([("assigned_emails", ASCENDING)]),
        ]
    )
