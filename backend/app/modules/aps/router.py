"""APS eligibility, my certificates and public certificate verification."""

from fastapi import APIRouter, Request

from app.api.deps import CurrentUser
from app.core.rate_limit import limiter
from app.modules.aps import service
from app.modules.aps.schemas import ApsEligibilityOut, CertificateOut, PublicCertificateOut

router = APIRouter(prefix="/aps", tags=["aps"])


@router.get("/eligibility", response_model=ApsEligibilityOut)
async def eligibility(user: CurrentUser) -> ApsEligibilityOut:
    return await service.eligibility(user["_id"])


@router.get("/certificates", response_model=list[CertificateOut])
async def my_certificates(user: CurrentUser) -> list[CertificateOut]:
    return await service.my_certificates(user["_id"])


@router.get("/verify/{code}", response_model=PublicCertificateOut)
@limiter.limit("30/minute")
async def verify(request: Request, code: str) -> PublicCertificateOut:
    """Public: lets employers verify a certificate link."""
    return await service.verify(code[:20])
