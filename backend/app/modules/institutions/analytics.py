"""Cohort analytics and learner reports for organisation staff.

Heavy lifting is done by MongoDB aggregations (see practice.repository), so the
cost of a request does not grow with the number of progress rows held in Python.
"""

from typing import Any

from bson import ObjectId

from app.core.pagination import Page, PageParams
from app.modules.enrollments import service as enrollments
from app.modules.catalog import registry
from app.modules.institutions import repository
from app.modules.institutions.schemas import CohortAnalyticsOut, LearnerRowOut, ModuleStatOut
from app.modules.practice import repository as practice_repo
from app.modules.rci import repository as rci_repo


async def cohort(org_id: ObjectId, group_id: ObjectId | None) -> CohortAnalyticsOut:
    ids = await repository.learner_ids(org_id, group_id)
    stats = await practice_repo.cohort_progress(ids)
    rci_values = list((await rci_repo.latest_for_users(ids)).values())
    modules = await registry.published_modules()

    def module_stat(key: str, title: str) -> ModuleStatOut:
        row = stats["by_module"].get(key, {})
        return ModuleStatOut(
            module=key,
            title=title,
            average_accuracy=round(row.get("average") or 0.0, 1),
            completed=row.get("completed", 0),
        )

    return CohortAnalyticsOut(
        learners=len(ids),
        active_learners=stats["active"],
        average_accuracy=round(stats["average"], 1),
        modules_completed=stats["completed"],
        certificates_issued=await rci_repo.count_for_users(ids),
        average_rci=round(sum(rci_values) / len(rci_values), 1) if rci_values else None,
        by_module=[module_stat(m.key, m.title) for m in modules],
    )


async def _rows(learners: list[dict[str, Any]]) -> list[LearnerRowOut]:
    ids = [learner["_id"] for learner in learners]
    progress = await practice_repo.progress_by_user(ids)
    rci = await rci_repo.latest_for_users(ids)
    courses = await enrollments.courses_for_users(ids)
    rows = []
    for learner in learners:
        completed, average = progress.get(learner["_id"], (0, 0.0))
        rows.append(
            LearnerRowOut(
                id=str(learner["_id"]),
                full_name=learner["full_name"],
                email=learner["email"],
                group_ids=[str(g) for g in learner.get("group_ids", [])],
                modules_completed=completed,
                average_accuracy=round(average, 1),
                rci_score=rci.get(learner["_id"]),
                courses=courses.get(learner["_id"], []),
                passout_year=learner.get("passout_year"),
                branch=learner.get("branch"),
                level=learner.get("level"),
            )
        )
    return rows


async def learner_page(
    org_id: ObjectId, group_id: ObjectId | None, search: str | None, page: PageParams,
    filters: dict[str, Any] | None = None,
) -> Page[LearnerRowOut]:
    learners, total = await repository.learner_page(org_id, group_id, search, page, filters or {})
    return Page[LearnerRowOut].build(await _rows(learners), total, page)


async def learner_export_rows(org_id: ObjectId, group_id: ObjectId | None) -> list[LearnerRowOut]:
    return await _rows(await repository.learners_for_export(org_id, group_id))
