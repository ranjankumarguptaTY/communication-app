"""IELTS band estimates."""

from app.domain.ielts import (
    MIN_ANSWERS_FOR_BAND,
    band_for_answer,
    band_from_raw,
    overall_band,
    round_band,
    section_band,
)


def test_ielts_rounding_goes_up_at_quarters() -> None:
    assert round_band(6.25) == 6.5
    assert round_band(6.75) == 7.0
    assert round_band(6.1) == 6.0
    assert round_band(12) == 9.0 and round_band(-1) == 0.0


def test_listening_and_reading_use_raw_score_tables() -> None:
    assert band_from_raw("listening", 30) == 7.0
    assert band_from_raw("reading", 30) == 7.0
    assert band_from_raw("listening", 23) == 6.0
    assert band_from_raw("reading", 33) == 7.5 and band_from_raw("listening", 33) == 7.5
    assert band_from_raw("reading", 0) == 0.0
    assert band_for_answer("listening", 100) == 9.0
    assert band_for_answer("reading", 75) == 7.0  # 30 of 40


def test_writing_and_speaking_map_percent_to_bands() -> None:
    assert band_for_answer("writing", 100) == 9.0
    assert band_for_answer("speaking", 6.5 / 9 * 100) == 6.5  # a TF band of 6.5 comes back as 6.5
    assert band_for_answer("writing", 150) == 9.0


def test_section_band_needs_enough_answers() -> None:
    assert section_band([7.0] * (MIN_ANSWERS_FOR_BAND - 1)) is None
    assert section_band([6.0, 7.0, 6.5]) == 6.5
    assert section_band([9.0] * 10 + [1.0] * 20) == 9.0  # only the latest window counts


def test_overall_band_needs_all_four_sections() -> None:
    assert overall_band([6.5, 7.0, None, 6.0]) is None
    assert overall_band([6.5, 6.5, 5.0, 7.0]) == 6.5  # 6.25 rounds up


def test_starter_content_is_valid_and_never_shows_its_answers() -> None:
    from datetime import UTC, datetime

    from bson import ObjectId

    from app.content.ielts_samples import AREAS, QUESTIONS
    from app.domain.ielts import SECTIONS
    from app.modules.questions import validation
    from app.modules.questions.schemas import QuestionIn
    from app.modules.questions.view import to_view

    components = {s.component for s in SECTIONS}
    for raw in QUESTIONS:
        data = {**raw, "paragraph_id": "a" * 24 if raw["component"] == "reading" else None}
        q = validation.check(QuestionIn.model_validate(data))
        assert q.applications == ["ielts"] and q.component in components
        assert raw["area"] in {a["key"] for a in AREAS.values()}
        doc = {**q.model_dump(), "_id": ObjectId(), "type": q.type.value, "created_at": datetime.now(UTC)}
        view = to_view(doc).model_dump_json()
        for blank in q.solution.blanks:
            assert f'"{blank.blank_answer}"' not in view  # typed answers never reach the student
