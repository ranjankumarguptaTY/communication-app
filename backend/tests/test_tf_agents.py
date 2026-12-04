"""TF's AI service: parsing its replies, the fallback order, and speech upload checks."""

import asyncio
import json
from typing import Any

import pytest

from app.ai import agent_platform as ap
from app.ai.schemas import AIScore
from app.core.errors import ValidationAppError
from app.modules.questions import evaluation
from app.modules.questions.schemas import AnswerIn
from app.modules.speech import service as speech

SPOKEN = ["fluency", "pronunciation", "grammar", "vocabulary", "thoroughness"]
WRITTEN = ["writing", "grammar", "vocabulary", "thoroughness"]


def test_every_tf_spoken_agent_is_mapped() -> None:
    assert ap.SPOKEN_AGENTS["READ_ALOUD"] == "ielts-passage-reading-scorer"
    assert ap.SPOKEN_AGENTS["CUE_CARD"] == "ielts-describe-scorer"
    assert "REPEAT_SENTENCE" not in ap.SPOKEN_AGENTS  # stays rule-scored here


def test_parse_agent_band_becomes_percent() -> None:
    body = {
        "status": "completed",
        "output_payload": {
            "assessment": {
                "scores": {"reading_accuracy": 9, "grammar_preservation": 4.5, "vocabulary_preservation": 9,
                           "content_fidelity": 9, "overall_band": 7.5},
                "examiner_feedback": "Clear reading.",
                "strengths": ["Steady pace"],
                "areas_for_improvement": ["Watch word endings"],
                "target_band_gap": {"current_band": 6.0},
            }
        },
    }
    score = ap.parse_agent(body, SPOKEN)
    assert score is not None
    assert score.overall == round(7.5 / 9 * 100)
    dims = {d.name: d.score for d in score.dimensions}
    assert dims == {"pronunciation": 100, "grammar": 50, "vocabulary": 100, "thoroughness": 100}
    assert score.summary == "Clear reading." and score.improvements == ["Watch word endings"]


def test_parse_agent_reads_json_text_and_band_gap() -> None:
    inner = {"assessment": {"target_band_gap": {"current_band": "4.5"}, "feedback": "ok"}}
    body = {"output_payload": {"text": "```json\n" + json.dumps(inner) + "\n```"}}
    score = ap.parse_agent(body, SPOKEN)
    assert score is not None and score.overall == 50


def test_parse_agent_without_a_band_is_none() -> None:
    assert ap.parse_agent({"output_payload": {"assessment": {"scores": {}}}}, SPOKEN) is None
    assert ap.parse_agent({"output_payload": None}, SPOKEN) is None


def test_parse_exam_scales_by_max_score() -> None:
    data = {"score": 7, "max_score": 10, "feedback": "Good", "dimensions": {"grammar": 8, "organization": 6},
            "strengths": ["a"], "improvements": ["b"], "model_answer": "Better."}
    score = ap.parse_exam(data, WRITTEN)
    assert score is not None and score.overall == 70
    assert {d.name: d.score for d in score.dimensions} == {"grammar": 80, "writing": 60}
    assert score.corrected_version == "Better."
    assert ap.parse_exam({"score": 1, "max_score": 0}, WRITTEN) is None


def test_parse_exam_dimensions_on_answer_scale() -> None:
    score = ap.parse_exam({"score": 60, "max_score": 100, "dimensions": {"vocabulary": {"score": 40}}}, WRITTEN)
    assert score is not None and score.dimensions[0].score == 40


ESSAY: dict[str, Any] = {
    "_id": "q1", "type": "ESSAY", "question_title": "Cities", "question_description": "Discuss.",
    "marks": 10, "component": "writing", "module": "essay_writing", "difficulty_level": "medium",
    "applications": ["placement"], "solution": {},
}


def test_tf_agent_is_tried_first(monkeypatch: pytest.MonkeyPatch) -> None:
    async def tf(**_: Any) -> AIScore:
        return AIScore(overall=80, dimensions=[], summary="From TF.", strengths=[], improvements=[], corrected_version="")

    async def claude(*_: Any, **__: Any) -> None:
        raise AssertionError("Claude must not be called when TF answered")

    monkeypatch.setattr(ap, "evaluate_written", tf)
    monkeypatch.setattr(evaluation.ai, "structured", claude)
    result = asyncio.run(evaluation.evaluate(ESSAY, AnswerIn(answer="Cities grow because of jobs.")))
    assert result.scored_by == "tf_agent" and result.score == 8


def test_falls_back_when_tf_is_down(monkeypatch: pytest.MonkeyPatch) -> None:
    async def down(**_: Any) -> None:
        return None

    async def no_claude(*_: Any, **__: Any) -> None:
        return None

    monkeypatch.setattr(ap, "evaluate_written", down)
    monkeypatch.setattr(evaluation.ai, "structured", no_claude)
    result = asyncio.run(evaluation.evaluate(ESSAY, AnswerIn(answer="Cities grow because of jobs.")))
    assert result.scored_by == "offline"


def test_read_aloud_keeps_word_lists_with_tf_mark(monkeypatch: pytest.MonkeyPatch) -> None:
    async def tf(**_: Any) -> AIScore:
        return AIScore(overall=90, dimensions=[], summary="Fine.", strengths=[], improvements=[], corrected_version="")

    monkeypatch.setattr(ap, "evaluate_spoken", tf)
    q = {"_id": "q2", "type": "READ_ALOUD", "question_title": "Read", "question_description": "the quick brown fox",
         "marks": 2, "solution": {}}
    result = asyncio.run(evaluation.evaluate(q, AnswerIn(transcript="the quick red fox")))
    assert result.scored_by == "tf_agent" and result.score == 1.8
    assert result.details["substituted_words"] == ["brown -> red"]


def test_tf_calls_are_skipped_when_not_configured() -> None:
    assert asyncio.run(ap.evaluate_spoken(qtype="CUE_CARD", passage="", question="", transcript="hi",
                                          student_id="", image=None, wanted=SPOKEN)) is None


def test_speech_rejects_non_audio_and_empty() -> None:
    with pytest.raises(ValidationAppError):
        asyncio.run(speech.transcribe(b"%PDF-1.7" + b"0" * 4096))
    with pytest.raises(ValidationAppError):
        asyncio.run(speech.transcribe(b"OggS"))
    with pytest.raises(ValidationAppError):
        asyncio.run(speech.transcribe(b"OggS" + b"0" * (speech.MAX_AUDIO_BYTES + 1)))
    assert speech.is_audio(b"\x1a\x45\xdf\xa3" + b"0" * 20)
