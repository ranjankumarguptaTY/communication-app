"""APS eligibility, certificate issuing and public verification."""

import re
from typing import Any

from bson import ObjectId

from app.core.errors import NotFoundError
from app.db.utils import serialize
from app.domain.catalog import APS_MAX, MODULES
from app.modules.aps import repository
from app.modules.aps.calculator import ApsResult
from app.modules.aps.schemas import ApsEligibilityOut, CertificateOut, PublicCertificateOut
from app.modules.practice import repository as practice_repo

CODE_RE = re.compile(r"^ART-[A-Z2-9]{4}-[A-Z2-9]{4}$")


def to_certificate_out(doc: dict[str, Any]) -> CertificateOut:
    return CertificateOut.model_validate({**(serialize(doc) or {}), "max_score": APS_MAX})


async def remaining_modules(user_id: ObjectId) -> list[str]:
    progress = {p["module"]: p for p in await practice_repo.list_progress(user_id)}
    return [m.key for m in MODULES if progress.get(m.key, {}).get("status") != "completed"]


async def eligibility(user_id: ObjectId) -> ApsEligibilityOut:
    remaining = await remaining_modules(user_id)
    certificates = await repository.for_user(user_id)
    return ApsEligibilityOut(
        eligible=not remaining,
        completed_modules=len(MODULES) - len(remaining),
        total_modules=len(MODULES),
        remaining=remaining,
        latest_certificate=to_certificate_out(certificates[0]) if certificates else None,
    )


async def issue_certificate(user: dict[str, Any], result: ApsResult, session_id: ObjectId) -> dict[str, Any]:
    return await repository.create_certificate(
        {
            "user_id": user["_id"],
            "session_id": session_id,
            "full_name": user["full_name"],
            "aps_score": result.total,
            "level": result.level,
            "cefr": result.cefr,
            "dimensions": result.dimensions,
        }
    )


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
        aps_score=doc["aps_score"],
        max_score=APS_MAX,
        level=doc["level"],
        cefr=doc["cefr"],
        dimensions=doc["dimensions"],
        issued_at=doc["issued_at"],
    )
