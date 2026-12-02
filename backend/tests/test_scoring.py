"""Scoring engine tests (pure functions, no I/O)."""

import pytest

from app.domain.catalog import MODULES_BY_KEY
from app.modules.practice.scoring import score_mcq, score_ordering, score_speech

SPEECH = MODULES_BY_KEY["sentence_repeating"]
MCQ = MODULES_BY_KEY["grammar"]
ORDER = MODULES_BY_KEY["jumbled_sentences"]

QUESTIONS = [
    {"id": "q1", "prompt": "a", "options": ["x", "y"], "answer_index": 0, "explanation": "e1"},
    {"id": "q2", "prompt": "b", "options": ["x", "y"], "answer_index": 1, "explanation": "e2"},
]


def test_perfect_repetition_scores_high() -> None:
    target = "The meeting has been moved to Thursday afternoon."
    result = score_speech(SPEECH, target, target, duration=3.0)
    assert result.score >= 95
    assert result.feedback["missed_words"] == []


def test_missed_words_are_reported() -> None:
    result = score_speech(SPEECH, "The meeting has been moved to Thursday", "The meeting moved", 2.0)
    assert "thursday" in result.feedback["missed_words"]
    assert result.score < 80


def test_empty_speech_scores_zero() -> None:
    assert score_speech(SPEECH, "Hello there friend", "", None).score == 0


def test_speech_only_scores_its_module_dimensions() -> None:
    result = score_speech(SPEECH, "Hello there", "Hello there", 1.0)
    assert set(result.dimensions) == {d.value for d in SPEECH.dimensions}


def test_mcq_all_correct() -> None:
    result = score_mcq(MCQ, QUESTIONS, {"q1": 0, "q2": 1})
    assert result.score == 100
    assert result.feedback["correct"] == 2


def test_mcq_partial_and_unanswered() -> None:
    assert score_mcq(MCQ, QUESTIONS, {"q1": 0}).score == 50
    assert score_mcq(MCQ, QUESTIONS, {}).score == 0


def test_mcq_feedback_includes_explanations() -> None:
    result = score_mcq(MCQ, QUESTIONS, {"q1": 1, "q2": 1})
    assert result.feedback["results"][0]["correct"] is False
    assert result.feedback["results"][0]["explanation"] == "e1"


def test_ordering_exact_match() -> None:
    sentence = "The project was completed before the deadline."
    result = score_ordering(ORDER, sentence, sentence.rstrip(".").split())
    assert result.score == 100
    assert result.feedback["exact"] is True


def test_ordering_wrong_order_is_partial() -> None:
    sentence = "The project was completed before the deadline."
    result = score_ordering(ORDER, sentence, ["deadline", "the", "before", "completed", "was", "project", "The"])
    assert result.score < 80
    assert result.feedback["exact"] is False


@pytest.mark.parametrize("wpm_duration,expected_min", [(4.0, 60), (60.0, 0)])
def test_pace_affects_fluency(wpm_duration: float, expected_min: int) -> None:
    target = "Technology has changed the way people communicate with each other today"
    result = score_speech(SPEECH, target, target, duration=wpm_duration)
    assert result.dimensions["fluency"] >= expected_min
