"""IELTS test prep: the four sections and estimated band scores (0-9 in half bands).

The sections are the exam's own structure, so they are fixed here. Each draws
approved questions of one catalogue component that are marked for the IELTS
question pool, and opens with its course feature (`ielts_<section>`, `app/domain/courses.py`).

Bands are estimates. Listening and reading turn the answer's percent into a raw
mark out of 40 and use the published raw-score bands. Writing and speaking come
from the examiner-style score (TF's agents give a band directly; Claude and the
offline scorer give a percent), mapped onto 0-9.
"""

import math
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Literal

Section = Literal["listening", "reading", "writing", "speaking"]

# The question pool (a course key in `applications`) IELTS questions are marked with.
IELTS_POOL = "ielts"
BAND_WINDOW = 10  # a section's estimate uses the latest answers
MIN_ANSWERS_FOR_BAND = 3  # fewer than this: too early to estimate


@dataclass(frozen=True, slots=True)
class SectionDef:
    key: Section
    title: str
    component: str  # catalogue component (skill) the questions come from
    feature: str  # course feature that opens it
    description: str


SECTIONS: tuple[SectionDef, ...] = (
    SectionDef("listening", "Listening", "listening", "ielts_listening",
               "Recordings with questions, like the four IELTS listening parts."),
    SectionDef("reading", "Reading", "reading", "ielts_reading",
               "Academic passages with IELTS-style question types."),
    SectionDef("writing", "Writing", "writing", "ielts_writing",
               "Task 1 reports and Task 2 essays, marked on IELTS criteria."),
    SectionDef("speaking", "Speaking", "speaking", "ielts_speaking",
               "Answers out loud, marked on fluency, vocabulary, grammar and pronunciation."),
)
SECTIONS_BY_KEY: dict[str, SectionDef] = {s.key: s for s in SECTIONS}

# (lowest raw mark out of 40, band) - the published listening and academic reading tables.
_LISTENING: tuple[tuple[int, float], ...] = (
    (39, 9.0), (37, 8.5), (35, 8.0), (32, 7.5), (30, 7.0), (26, 6.5), (23, 6.0),
    (18, 5.5), (16, 5.0), (13, 4.5), (10, 4.0), (8, 3.5), (6, 3.0), (4, 2.5), (2, 2.0), (1, 1.0),
)
_READING: tuple[tuple[int, float], ...] = (
    (39, 9.0), (37, 8.5), (35, 8.0), (33, 7.5), (30, 7.0), (27, 6.5), (23, 6.0),
    (19, 5.5), (15, 5.0), (13, 4.5), (10, 4.0), (8, 3.5), (6, 3.0), (4, 2.5), (2, 2.0), (1, 1.0),
)


def round_band(value: float) -> float:
    """IELTS rounding to the nearest half band; .25 and .75 round up."""
    return max(0.0, min(9.0, math.floor(value * 2 + 0.5) / 2))


def band_from_raw(section: Section, raw: int) -> float:
    table = _LISTENING if section == "listening" else _READING
    return next((band for lowest, band in table if raw >= lowest), 0.0)


def band_for_answer(section: Section, percent: float) -> float:
    """One answer's band from its 0-100 score."""
    percent = max(0.0, min(100.0, percent))
    if section in ("listening", "reading"):
        return band_from_raw(section, round(percent / 100 * 40))
    return round_band(percent / 100 * 9)


def section_band(bands: Sequence[float]) -> float | None:
    """A section's estimate: the mean of its latest answers, or None when too early."""
    recent = list(bands)[:BAND_WINDOW]
    if len(recent) < MIN_ANSWERS_FOR_BAND:
        return None
    return round_band(sum(recent) / len(recent))


def overall_band(sections: Sequence[float | None]) -> float | None:
    """The overall band: the mean of the four sections, once every section has one."""
    if len(sections) != len(SECTIONS) or any(b is None for b in sections):
        return None
    return round_band(sum(b for b in sections if b is not None) / len(sections))
