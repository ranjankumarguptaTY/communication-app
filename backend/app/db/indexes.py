"""Create collection indexes at startup (idempotent)."""

from pymongo import ASCENDING, DESCENDING, IndexModel

from app.db.mongo import get_db


async def ensure_indexes() -> None:
    db = get_db()
    await db.users.create_indexes(
        [
            IndexModel([("email", ASCENDING)], unique=True),
            IndexModel([("institution_id", ASCENDING), ("group_ids", ASCENDING)]),
            # learner and staff lists: filter by org + role, sorted by name
            IndexModel([("institution_id", ASCENDING), ("role", ASCENDING), ("full_name", ASCENDING)]),
            # account list: filter by role, newest first
            IndexModel([("role", ASCENDING), ("created_at", DESCENDING)]),
            IndexModel([("created_at", DESCENDING)]),
        ]
    )
    await db.institutions.create_indexes(
        [
            IndexModel([("key", ASCENDING)], unique=True, partialFilterExpression={"key": {"$exists": True}}),
            IndexModel([("is_global", ASCENDING), ("created_at", DESCENDING)]),
        ]
    )
    await db.role_permissions.create_index([("role", ASCENDING)], unique=True)
    await db.refresh_tokens.create_indexes(
        [
            IndexModel([("token_hash", ASCENDING)], unique=True),
            IndexModel([("family_id", ASCENDING)]),
            IndexModel([("expires_at", ASCENDING)], expireAfterSeconds=0),
        ]
    )
    await db.subscriptions.create_index([("user_id", ASCENDING), ("ends_at", DESCENDING)])
    await db.skills.create_index([("key", ASCENDING)], unique=True)
    await db.modules.create_indexes(
        [
            IndexModel([("key", ASCENDING)], unique=True),
            IndexModel([("skill", ASCENDING), ("order", ASCENDING)]),
        ]
    )
    await db.module_progress.create_index([("user_id", ASCENDING), ("module", ASCENDING)], unique=True)
    await db.certificates.create_indexes(
        [
            IndexModel([("verify_code", ASCENDING)], unique=True),
            IndexModel([("user_id", ASCENDING), ("issued_at", DESCENDING)]),
        ]
    )
    await db.interviews.create_index([("user_id", ASCENDING), ("created_at", DESCENDING)])
    await db.resumes.create_index([("user_id", ASCENDING)], unique=True)
    await db.group_discussions.create_index([("user_id", ASCENDING), ("created_at", DESCENDING)])
    await db.groups.create_index([("institution_id", ASCENDING), ("name", ASCENDING)], unique=True)
    await db.groups.create_index([("institution_id", ASCENDING), ("rule", ASCENDING)])  # batch rules
    # students waiting for staff to pick between matching batches
    await db.users.create_index(
        [("institution_id", ASCENDING), ("created_at", ASCENDING)],
        partialFilterExpression={"batch_choices": {"$exists": True}}, name="waiting_for_batch",
    )
    await db.questions.create_indexes(
        [
            IndexModel([("module", ASCENDING), ("title_key", ASCENDING)], unique=True),
            # practice and test building: approved questions of a module / application by difficulty
            IndexModel([("status", ASCENDING), ("applications", ASCENDING), ("module", ASCENDING), ("difficulty_level", ASCENDING)]),
            IndexModel([("component", ASCENDING), ("updated_at", DESCENDING)]),
            IndexModel([("updated_at", DESCENDING)]),
            IndexModel([("paragraph_id", ASCENDING)], sparse=True),
        ]
    )
    await db.passages.create_indexes(
        [IndexModel([("title_key", ASCENDING)], unique=True), IndexModel([("updated_at", DESCENDING)])]
    )
    await db["media.files"].create_index([("metadata.token", ASCENDING)], unique=True)
    await db.tests.create_indexes(
        [
            # staff list: an organisation's assigned tests, newest first
            IndexModel([("organization_id", ASCENDING), ("kind", ASCENDING), ("created_at", DESCENDING)]),
            # a student's own practice / module tests
            IndexModel([("owner_id", ASCENDING), ("kind", ASCENDING), ("created_at", DESCENDING)]),
            IndexModel([("organization_id", ASCENDING), ("status", ASCENDING), ("assign.group_ids", ASCENDING)]),
        ]
    )
    await db.test_attempts.create_indexes(
        [
            IndexModel([("test_id", ASCENDING), ("user_id", ASCENDING)], unique=True),
            IndexModel([("user_id", ASCENDING), ("status", ASCENDING), ("submitted_at", DESCENDING)]),
            IndexModel([("test_id", ASCENDING), ("started_at", DESCENDING)]),
        ]
    )
    await db.item_results.create_indexes(
        [
            IndexModel([("attempt_id", ASCENDING), ("index", ASCENDING)], unique=True),
            # staff test tree: an organisation's assigned tests, narrowed by test and catalogue path
            IndexModel([("org_id", ASCENDING), ("kind", ASCENDING), ("test_id", ASCENDING), ("component", ASCENDING), ("module", ASCENDING)]),
            # a student's own test tree
            IndexModel([("user_id", ASCENDING), ("test_id", ASCENDING), ("submitted_at", DESCENDING)]),
        ]
    )
    # performance tree: students of an organisation by pass-out year and branch
    await db.users.create_index([("institution_id", ASCENDING), ("role", ASCENDING), ("passout_year", ASCENDING), ("branch", ASCENDING)])
    await db.test_attempts.create_index([("user_id", ASCENDING), ("kind", ASCENDING), ("status", ASCENDING)])
    await db.practice_answers.create_indexes(
        [
            IndexModel([("user_id", ASCENDING), ("module", ASCENDING), ("created_at", DESCENDING)]),
            IndexModel([("question_id", ASCENDING)]),
        ]
    )
    await db.courses.create_indexes(
        [IndexModel([("key", ASCENDING)], unique=True), IndexModel([("order", ASCENDING)])]
    )
    # branch list: one entry per name whatever its case, listed alphabetically
    await db.branches.create_indexes(
        [IndexModel([("key", ASCENDING)], unique=True), IndexModel([("active", ASCENDING), ("key", ASCENDING)])]
    )
    await db.enrollments.create_indexes(
        [
            IndexModel([("user_id", ASCENDING), ("course", ASCENDING)], unique=True),
            # approval screen: an organisation's requests by status, newest first
            IndexModel([("org_id", ASCENDING), ("status", ASCENDING), ("requested_at", DESCENDING)]),
            IndexModel([("org_id", ASCENDING), ("course", ASCENDING), ("status", ASCENDING)]),
            IndexModel([("status", ASCENDING), ("requested_at", DESCENDING)]),
        ]
    )
    # practice rounds: no repeated question until the student has answered them all
    await db.question_rounds.create_index([("user_id", ASCENDING), ("scope", ASCENDING), ("key", ASCENDING)], unique=True)
    await db.ielts_answers.create_indexes(
        [
            IndexModel([("user_id", ASCENDING), ("section", ASCENDING), ("created_at", DESCENDING)]),
            IndexModel([("user_id", ASCENDING), ("created_at", DESCENDING)]),
        ]
    )
    # analytics by pillar: a student's own tree, and an organisation's
    await db.item_results.create_indexes(
        [
            IndexModel([("user_id", ASCENDING), ("pillar", ASCENDING), ("submitted_at", DESCENDING)]),
            IndexModel([("org_id", ASCENDING), ("pillar", ASCENDING), ("component", ASCENDING), ("module", ASCENDING)]),
            # admin analytics by course
            IndexModel([("user_id", ASCENDING), ("course", ASCENDING), ("pillar", ASCENDING)]),
        ]
    )
    await db.test_attempts.create_index([("user_id", ASCENDING), ("course", ASCENDING), ("kind", ASCENDING)])
    await db.tests.create_index([("organization_id", ASCENDING), ("kind", ASCENDING), ("course", ASCENDING)])
    await db.tests.create_index([("audience", ASCENDING), ("kind", ASCENDING), ("status", ASCENDING)])  # platform tests
