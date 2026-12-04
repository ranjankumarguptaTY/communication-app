"""RCI and certificate schemas."""

from datetime import datetime

from pydantic import BaseModel


class CertificateOut(BaseModel):
    id: str
    verify_code: str
    full_name: str
    rci_score: int
    max_score: int
    level: str
    cefr: str
    dimensions: dict[str, int]
    # Certificates issued before the 50/50 split have no halves.
    communication_score: int | None = None
    placement_score: int | None = None
    issued_at: datetime


class PublicCertificateOut(BaseModel):
    """What anyone with the link may see - no email or internal ids."""

    verify_code: str
    full_name: str
    rci_score: int
    max_score: int
    level: str
    cefr: str
    dimensions: dict[str, int]
    communication_score: int | None = None
    placement_score: int | None = None
    issued_at: datetime
    valid: bool = True


class RciPreviewOut(BaseModel):
    """The learner's RCI as it stands now (what a certificate issued today would say)."""

    rci_score: int
    max_score: int
    communication_score: int
    communication_max: int
    placement_score: int
    placement_max: int
    level: str
    cefr: str
    dimensions: dict[str, int]
    interviews_percent: int | None  # interview prep average, 0-100
    tests_percent: int | None  # assigned tests average, 0-100


class RciEligibilityOut(BaseModel):
    eligible: bool
    completed_modules: int
    total_modules: int
    remaining: list[str]
    placement_done: int  # finished interviews and group discussions (capped at the window)
    placement_needed: int
    next_certificate_at: datetime | None  # set while the weekly limit applies
    preview: RciPreviewOut
    latest_certificate: CertificateOut | None = None
