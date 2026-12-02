"""Idempotent startup seeding: exercise bank and the bootstrap super admin."""

import logging

from app.content import all_exercises
from app.core.config import get_settings
from app.core.security import hash_password, is_strong_password
from app.modules.practice import repository as practice_repo
from app.modules.users import repository as users_repo

logger = logging.getLogger("articula.seed")


async def seed_exercises() -> None:
    exercises = all_exercises()
    await practice_repo.upsert_exercises(exercises)
    logger.info("Exercise bank ready (%d items)", len(exercises))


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


async def run_seeds() -> None:
    await seed_exercises()
    await seed_super_admin()
