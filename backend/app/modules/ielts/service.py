"""IELTS test prep: practise each section on IELTS-pool questions and get an estimated band.

Questions are approved bank questions of the section's component marked for the
IELTS pool. Each answer is scored like any practice answer (TF's agents first,
then Claude, then the offline scorer - `questions.evaluation`), turned into a
band, stored, and recorded for analytics.
"""

from typing import Any

from bson import ObjectId

from app.core.errors import NotFoundError
from app.db.utils import to_object_id, utcnow
from app.domain.ielts import (
    IELTS_POOL,
    MIN_ANSWERS_FOR_BAND,
    SECTIONS,
    SECTIONS_BY_KEY,
    SectionDef,
    band_for_answer,
    overall_band,
    section_band,
)
from app.modules.analytics import pillars
from app.modules.enrollments import limits
from app.modules.enrollments.service import CourseContext, require_feature
from app.modules.ielts import repository
from app.modules.ielts.schemas import IeltsAnswerIn, IeltsAnswerOut, IeltsOverviewOut, SectionOut
from app.modules.passages import repository as passages_repo
from app.modules.practice import repository as practice_repo
from app.modules.practice import rounds
from app.modules.questions import repository as questions_repo
from app.modules.questions.evaluation import correct_answer, evaluate
from app.modules.questions.schemas import QuestionView
from app.modules.questions.view import to_view

RECENT = 3  # last answers kept away from the start of a new round


def _query(section: SectionDef) -> dict[str, Any]:
    return {"status": "approved", "applications": IELTS_POOL, "component": section.component}


def _section(key: str, course: CourseContext) -> SectionDef:
    section = SECTIONS_BY_KEY.get(key)
    if section is None:
        raise NotFoundError("Unknown IELTS section.")
    require_feature(course, section.feature)
    return section


async def overview(user: dict[str, Any], course: CourseContext) -> IeltsOverviewOut:
    bands = await repository.recent_bands(user["_id"])
    counts = await repository.answer_counts(user["_id"])
    answered = rounds.count_in_rounds(
        await repository.last_answered(user["_id"]), await practice_repo.round_starts(user["_id"], "ielts")
    )
    question_counts = await questions_repo.counts_by("component", {"status": "approved", "applications": IELTS_POOL})
    sections = [
        SectionOut(
            key=s.key, title=s.title, description=s.description, open=course.has(s.feature),
            question_count=question_counts.get(s.component, 0), answers=counts.get(s.key, 0),
            questions_answered=min(answered.get(s.key, 0), question_counts.get(s.component, 0)),
            band=section_band(bands.get(s.key, [])), answers_for_band=MIN_ANSWERS_FOR_BAND,
        )
        for s in SECTIONS
    ]
    return IeltsOverviewOut(sections=sections, overall_band=overall_band([s.band for s in sections]))


async def next_question(
    user: dict[str, Any], key: str, course: CourseContext, skipped: list[ObjectId]
) -> QuestionView:
    """A question not yet answered in this round of the section (see `practice.rounds`)."""
    section = _section(key, course)
    await limits.check(user, course, section.feature)
    recent = await repository.recent_question_ids(user["_id"], section.key, RECENT)
    q = await rounds.pick(
        user["_id"], "ielts", section.key, [_query(section)], repository.answered_ids_since, recent, skipped
    )
    if q is None:
        raise NotFoundError(f"No IELTS {section.title.lower()} questions are ready yet.")
    passage = await passages_repo.get(q["paragraph_id"]) if q.get("paragraph_id") else None
    return to_view(q, passage, seed=f"{q['_id']}{utcnow():%Y%m%d%H%M}")


async def answer(user: dict[str, Any], key: str, body: IeltsAnswerIn, course: CourseContext) -> IeltsAnswerOut:
    section = _section(key, course)
    await limits.check(user, course, section.feature)
    q = await questions_repo.get(to_object_id(body.question_id, "Question"))
    if q is None or q["status"] != "approved" or IELTS_POOL not in q.get("applications", []) or q["component"] != section.component:
        raise NotFoundError("Question not found.")
    passage = await passages_repo.get(q["paragraph_id"]) if q.get("paragraph_id") else None
    result = await evaluate(q, body.answer, (passage or {}).get("text", ""))
    percent = result.score / result.max_score * 100 if result.max_score else 0.0
    band = band_for_answer(section.key, percent)
    now = utcnow()
    answer_id = await repository.insert(
        {
            "user_id": user["_id"], "section": section.key, "course": course.key, "question_id": q["_id"], "type": q["type"],
            "percent": round(percent, 1), "band": band, "verdict": result.verdict,
            "scored_by": result.scored_by, "created_at": now,
        }
    )
    await pillars.record_rows([pillars.bank_answer_row("ielts", answer_id, user, q, result.model_dump(), now, band, course=course.key)])
    bands = (await repository.recent_bands(user["_id"])).get(section.key, [])
    counts = await repository.answer_counts(user["_id"])
    answered = await rounds.answered_in_round(user["_id"], "ielts", section.key, repository.answered_ids_since)
    total = await questions_repo.count(_query(section))
    return IeltsAnswerOut(
        result=result, correct_answer=correct_answer(q), band=band,
        section_band=section_band(bands), answers=counts.get(section.key, 0),
        questions_answered=min(answered, total) if total else answered,
        round_complete=bool(total) and answered >= total,
    )
