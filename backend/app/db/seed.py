"""Idempotent startup seeding: permissions, the catalogue and the bootstrap super admin.

The question bank starts empty; admins fill it by hand or by bulk upload.
"""

import logging

from app.content.catalog_defaults import DEFAULT_MODULES, DEFAULT_SKILLS
from app.core.config import get_settings
from app.core.security import hash_password, is_strong_password
from app.db.course_backfill import backfill_courses
from app.db.ielts_seed import seed_ielts_content
from app.modules.access import service as access_service
from app.modules.analytics import service as analytics_service
from app.modules.branches import service as branches_service
from app.modules.catalog import service as catalog_service
from app.modules.courses import service as courses_service
from app.modules.enrollments import repository as enrollments_repo
from app.modules.users import repository as users_repo

logger = logging.getLogger("rhetora.seed")


async def seed_catalog() -> None:
    if await catalog_service.seed_defaults(DEFAULT_SKILLS, DEFAULT_MODULES):
        logger.info(
            "Catalogue seeded (%d skills, %d modules)", len(DEFAULT_SKILLS), len(DEFAULT_MODULES)
        )


async def seed_super_admin() -> None:
    settings = get_settings()
    email, password = settings.bootstrap_admin_email, settings.bootstrap_admin_password
    if not email or not password:
        return
    if await users_repo.exists_with_role("super_admin"):
        return
    if not is_strong_password(password):
        logger.warning("BOOTSTRAP_ADMIN_PASSWORD does not meet the password policy; skipping.")
        return
    if await users_repo.find_by_email(email) is not None:
        logger.warning("Bootstrap admin email already in use; skipping.")
        return
    await users_repo.create(
        email=email,
        full_name="Platform Administrator",
        password_hash=hash_password(password),
        role="super_admin",
        must_change_password=True,
    )
    logger.info("Bootstrap super admin created: %s", email)


async def seed_access() -> None:
    """The application organisation, default permissions, and the old role name."""
    await access_service.seed_defaults()
    migrated = await users_repo.migrate_role("institution_admin", "admin")
    if migrated:
        logger.info("Renamed %d institution_admin account(s) to admin", migrated)


async def seed_courses() -> None:
    if added := await courses_service.seed_defaults():
        logger.info("Courses seeded (%d)", added)


async def seed_branches() -> None:
    if added := await branches_service.seed_defaults():
        logger.info("Branches seeded (%d)", added)


async def migrate_student_courses() -> None:
    """Students from before enrollments: each one's old `course` becomes an approved enrollment."""
    global_org = await access_service.global_org_id()
    if adopted := await users_repo.adopt_orphan_learners(global_org):
        logger.info("Moved %d student(s) without an organisation into the application organisation", adopted)
    migrated = 0
    while batch := await users_repo.learners_with_legacy_course():
        for learner in batch:
            courses = [learner["course"]] if learner.get("course") else []
            if courses:
                await enrollments_repo.set_approved(learner, learner.get("institution_id") or global_org, courses, None)
        await users_repo.unset_legacy_course([learner["_id"] for learner in batch])
        migrated += len(batch)
    if migrated:
        logger.info("Turned %d student course(s) into approved enrollments", migrated)


async def run_seeds() -> None:
    await seed_access()
    await seed_catalog()
    await seed_courses()
    await seed_branches()
    await migrate_student_courses()
    if added := await seed_ielts_content():
        logger.info("IELTS starter content added (%d questions)", added)
    await seed_super_admin()
    await analytics_service.backfill()
    await backfill_courses()  # after the analytics rows exist
