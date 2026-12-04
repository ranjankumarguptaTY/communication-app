"""RCI: the live score, eligibility, issuing certificates and public verification."""

import asyncio
import re
from datetime import datetime, timedelta
from typing import Any

from bson import ObjectId

from app.core.errors import ConflictError, NotFoundError
from app.db.utils import serialize, utcnow
from app.domain.catalog import (
    ACCURACY_WINDOW,
    CERTIFICATE_COOLDOWN_DAYS,
    COMMUNICATION_MAX,
    MIN_PLACEMENT_ACTIVITIES,
    PLACEMENT_MAX,
    PLACEMENT_WINDOW,
    RCI_MAX,
)
from app.modules.catalog import registry
from app.modules.discussions import repository as discussions_repo
from app.modules.interview import repository as interview_repo
from app.modules.practice import repository as practice_repo
from app.modules.rci import repository
from app.modules.rci.calculator import ModuleEvidence, PlacementEvidence, RciResult, compute_rci
from app.modules.rci.schemas import CertificateOut, PublicCertificateOut, RciEligibilityOut, RciPreviewOut
from app.modules.tests import repository as tests_repo

CODE_RE = re.compile(r"^RCI-[A-Z2-9]{4}-[A-Z2-9]{4}$")


def to_certificate_out(doc: dict[str, Any]) -> CertificateOut:
    return CertificateOut.model_validate({**(serialize(doc) or {}), "max_score": RCI_MAX})


def module_evidence(
    recent: dict[str, list[dict[str, Any]]], progress: dict[str, dict[str, Any]]
) -> dict[str, ModuleEvidence]:
    keys = set(recent) | set(progress)
    return {
        key: ModuleEvidence(
            answers=[(a.get("percent") or 0, a.get("dims") or {}) for a in recent.get(key, [])],
            best_test=progress.get(key, {}).get("best_assessment_score"),
        )
        for key in keys
    }


def latest_scores(*lists: list[tuple[Any, float]], limit: int) -> list[float]:
    """The newest `limit` scores across several (created_at, score) lists."""
    merged = sorted((row for rows in lists for row in rows), key=lambda row: row[0], reverse=True)
    return [score for _, score in merged[:limit]]


async def _gather(user_id: ObjectId) -> tuple[RciResult, list[str], int, int]:
    """(live RCI, modules still to complete, modules published, interview prep finished)."""
    modules = await registry.published_modules()
    progress_docs, recent, interviews, discussions, tests = await asyncio.gather(
        practice_repo.list_progress(user_id),
        practice_repo.recent_by_module(user_id, ACCURACY_WINDOW),
        interview_repo.recent_scores(user_id, PLACEMENT_WINDOW),
        discussions_repo.recent_scores(user_id, PLACEMENT_WINDOW),
        tests_repo.recent_percents_of_kind(user_id, "assigned", PLACEMENT_WINDOW),
    )
    progress = {p["module"]: p for p in progress_docs}
    placement = PlacementEvidence(
        interview_scores=latest_scores(interviews, discussions, limit=PLACEMENT_WINDOW), test_percents=tests
    )
    result = compute_rci(module_evidence(recent, progress), modules, placement)
    remaining = [m.key for m in modules if progress.get(m.key, {}).get("status") != "completed"]
    return result, remaining, len(modules), len(interviews) + len(discussions)


def _next_allowed(latest: dict[str, Any] | None) -> datetime | None:
    if latest is None:
        return None
    allowed: datetime = latest["issued_at"] + timedelta(days=CERTIFICATE_COOLDOWN_DAYS)
    return allowed if allowed > utcnow() else None


def _preview(result: RciResult) -> RciPreviewOut:
    return RciPreviewOut(
        rci_score=result.total, max_score=RCI_MAX,
        communication_score=result.communication, communication_max=COMMUNICATION_MAX,
        placement_score=result.placement, placement_max=PLACEMENT_MAX,
        level=result.level, cefr=result.cefr, dimensions=result.dimensions,
        interviews_percent=result.parts.get("interviews"), tests_percent=result.parts.get("tests"),
    )


async def eligibility(user_id: ObjectId) -> RciEligibilityOut:
    (result, remaining, total, placed), certificates = await asyncio.gather(
        _gather(user_id), repository.for_user(user_id)
    )
    latest = certificates[0] if certificates else None
    next_at = _next_allowed(latest)
    ready = total > 0 and not remaining and placed >= MIN_PLACEMENT_ACTIVITIES
    return RciEligibilityOut(
        eligible=ready and next_at is None,
        completed_modules=total - len(remaining),
        total_modules=total,
        remaining=remaining,
        placement_done=min(placed, MIN_PLACEMENT_ACTIVITIES),
        placement_needed=MIN_PLACEMENT_ACTIVITIES,
        next_certificate_at=next_at,
        preview=_preview(result),
        latest_certificate=to_certificate_out(latest) if latest else None,
    )


async def issue(user: dict[str, Any]) -> CertificateOut:
    """Snapshot the learner's live RCI into a verifiable certificate (once a week at most)."""
    status = await eligibility(user["_id"])
    if status.remaining:
        raise ConflictError("Complete every module (pass its module test) before getting your certificate.")
    if status.placement_done < status.placement_needed:
        raise ConflictError(
            f"Finish at least {status.placement_needed} interviews or group discussions before getting your certificate."
        )
    if status.next_certificate_at is not None:
        raise ConflictError(f"You can get a new certificate once a week. Next one from {status.next_certificate_at:%d %b %Y}.")
    p = status.preview
    doc = await repository.create_certificate(
        {
            "user_id": user["_id"],
            "full_name": user["full_name"],
            "rci_score": p.rci_score,
            "communication_score": p.communication_score,
            "placement_score": p.placement_score,
            "placement_parts": {"interviews": p.interviews_percent, "tests": p.tests_percent},
            "level": p.level,
            "cefr": p.cefr,
            "dimensions": p.dimensions,
        }
    )
    return to_certificate_out(doc)


async def my_certificates(user_id: ObjectId) -> list[CertificateOut]:
    return [to_certificate_out(doc) for doc in await repository.for_user(user_id)]


async def verify(code: str) -> PublicCertificateOut:
    normalized = code.strip().upper()
    if not CODE_RE.match(normalized):
        raise NotFoundError("Certificate not found.")
    doc = await repository.by_code(normalized)
    if doc is None:
        raise NotFoundError("Certificate not found.")
    return PublicCertificateOut(
        verify_code=doc["verify_code"],
        full_name=doc["full_name"],
        rci_score=doc["rci_score"],
        max_score=RCI_MAX,
        level=doc["level"],
        cefr=doc["cefr"],
        dimensions=doc["dimensions"],
        communication_score=doc.get("communication_score"),
        placement_score=doc.get("placement_score"),
        issued_at=doc["issued_at"],
    )
