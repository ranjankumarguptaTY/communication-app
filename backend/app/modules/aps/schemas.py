"""APS and certificate schemas."""

from datetime import datetime

from pydantic import BaseModel


class CertificateOut(BaseModel):
    id: str
    verify_code: str
    full_name: str
    aps_score: int
    max_score: int
    level: str
    cefr: str
    dimensions: dict[str, int]
    issued_at: datetime


class PublicCertificateOut(BaseModel):
    """What anyone with the link may see — no email or internal ids."""

    verify_code: str
    full_name: str
    aps_score: int
    max_score: int
    level: str
    cefr: str
    dimensions: dict[str, int]
    issued_at: datetime
    valid: bool = True


class ApsEligibilityOut(BaseModel):
    eligible: bool
    completed_modules: int
    total_modules: int
    remaining: list[str]
    latest_certificate: CertificateOut | None = None
