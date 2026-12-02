"""Cohort analytics and learner reports for institution admins."""

from typing import Any

from bson import ObjectId

from app.db.mongo import get_db
from app.domain.catalog import MODULES
from app.modules.assessments import repository as assess_repo
from app.modules.institutions import repository
from app.modules.institutions.schemas import (
    CohortAnalyticsOut,
    LearnerReportOut,
    LearnerRowOut,
    ModuleStatOut,
)
from app.modules.practice import repository as practice_repo


def _accuracy(progress: dict[str, Any]) -> float:
    window = progress.get("window", [])
    return sum(window) / len(window) if window else 0.0


async def _gather(institution_id: ObjectId, group_id: ObjectId | None) -> tuple[
    list[dict[str, Any]], dict[ObjectId, list[dict[str, Any]]], dict[ObjectId, int]
]:
    learners = await repository.members_of(institution_id, group_id)
    ids = [learner["_id"] for learner in learners]
    by_user: dict[ObjectId, list[dict[str, Any]]] = {uid: [] for uid in ids}
    if ids:
        for progress in await practice_repo.list_progress_for_users(ids):
            by_user.setdefault(progress["user_id"], []).append(progress)
    aps = {row["_id"]: row["aps_score"] for row in await assess_repo.latest_aps_for_users(ids)} if ids else {}
    return learners, by_user, aps


async def cohort(institution_id: ObjectId, group_id: ObjectId | None) -> CohortAnalyticsOut:
    learners, by_user, aps = await _gather(institution_id, group_id)
    accuracies: list[float] = []
    completed_total = 0
    module_rows: dict[str, list[float]] = {m.key: [] for m in MODULES}
    module_done: dict[str, int] = {m.key: 0 for m in MODULES}
    active = 0

    for learner in learners:
        progresses = by_user.get(learner["_id"], [])
        if progresses:
            active += 1
        for progress in progresses:
            key = progress["module"]
            if key not in module_rows:
                continue
            value = _accuracy(progress)
            module_rows[key].append(value)
            accuracies.append(value)
            if progress.get("status") == "completed":
                module_done[key] += 1
                completed_total += 1

    certificates = 0
    if learners:
        certificates = await get_db().certificates.count_documents(
            {"user_id": {"$in": [learner["_id"] for learner in learners]}}
        )
    aps_values = [score for score in aps.values() if score is not None]

    return CohortAnalyticsOut(
        learners=len(learners),
        active_learners=active,
        average_accuracy=round(sum(accuracies) / len(accuracies), 1) if accuracies else 0.0,
        modules_completed=completed_total,
        certificates_issued=certificates,
        average_aps=round(sum(aps_values) / len(aps_values), 1) if aps_values else None,
        by_module=[
            ModuleStatOut(
                module=m.key,
                title=m.title,
                average_accuracy=round(sum(module_rows[m.key]) / len(module_rows[m.key]), 1)
                if module_rows[m.key] else 0.0,
                completed=module_done[m.key],
            )
            for m in MODULES
        ],
    )


async def learner_report(institution_id: ObjectId, group_id: ObjectId | None) -> LearnerReportOut:
    learners, by_user, aps = await _gather(institution_id, group_id)
    rows = []
    for learner in learners:
        progresses = by_user.get(learner["_id"], [])
        values = [_accuracy(p) for p in progresses]
        rows.append(
            LearnerRowOut(
                id=str(learner["_id"]),
                full_name=learner["full_name"],
                email=learner["email"],
                group_ids=[str(g) for g in learner.get("group_ids", [])],
                modules_completed=sum(1 for p in progresses if p.get("status") == "completed"),
                average_accuracy=round(sum(values) / len(values), 1) if values else 0.0,
                aps_score=aps.get(learner["_id"]),
            )
        )
    rows.sort(key=lambda r: (-r.modules_completed, -r.average_accuracy))
    return LearnerReportOut(items=rows, total=len(rows))
