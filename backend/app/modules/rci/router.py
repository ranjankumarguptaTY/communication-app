"""RCI eligibility and live score, issuing and listing certificates, public verification."""

from typing import Annotated

from fastapi import APIRouter, Depends, Request, status

from app.api.deps import ActiveSubscriber, CurrentUser, in_course
from app.core.rate_limit import limiter
from app.modules.enrollments.service import CourseContext
from app.modules.rci import service
from app.modules.rci.schemas import RciEligibilityOut, CertificateOut, PublicCertificateOut

router = APIRouter(prefix="/rci", tags=["rci"])


@router.get("/eligibility", response_model=RciEligibilityOut)
async def eligibility(user: CurrentUser) -> RciEligibilityOut:
    return await service.eligibility(user["_id"])


@router.get("/certificates", response_model=list[CertificateOut])
async def my_certificates(user: CurrentUser) -> list[CertificateOut]:
    return await service.my_certificates(user["_id"])


@router.post("/certificates", response_model=CertificateOut, status_code=status.HTTP_201_CREATED)
@limiter.limit("5/minute")
async def issue_certificate(
    request: Request, user: ActiveSubscriber, _course: Annotated[CourseContext, Depends(in_course("certificate"))]
) -> CertificateOut:
    """Snapshot the learner's current RCI into a certificate (once a week at most)."""
    return await service.issue(user)


@router.get("/verify/{code}", response_model=PublicCertificateOut)
@limiter.limit("30/minute")
async def verify(request: Request, code: str) -> PublicCertificateOut:
    """Public: lets employers verify a certificate link."""
    return await service.verify(code[:20])
