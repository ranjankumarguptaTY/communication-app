"""Any agent reply shape gives a score and its feedback; a reply with no score gives none."""

import json

from app.ai import reply
from app.ai.agent_platform import parse_agent
from app.ai.schemas import AIScore


def test_tf_speaking_reply_with_only_the_band_gap() -> None:
    body = {"status": "completed", "output_payload": {"assessment": {"target_band_gap": {
        "gap": 1.0, "target_band": 7.0, "current_band": 6.0, "target_achieved": False}}, "student_text": "hello"}}
    score = reply.read(body)
    assert score is not None and score.overall == 67  # 6 of 9


def test_unknown_nesting_and_json_inside_text() -> None:
    inner = {"evaluation": {"result": {"overall_band": "7.5", "comments": "Clear answer with good examples.",
                                       "positives": ["Good vocabulary"], "next_steps": ["Speak a little slower"]}}}
    body = {"output_payload": {"text": "Here is the result:\n```json\n" + json.dumps(inner) + "\n```"}}
    score = reply.read(body)
    assert score is not None and score.overall == 83
    assert score.summary == "Clear answer with good examples."
    assert score.strengths == ["Good vocabulary"] and score.improvements == ["Speak a little slower"]


def test_score_with_its_maximum_and_a_lone_percent() -> None:
    assert reply.find_percent({"data": {"marks_scored": 6, "max_marks": 8}}) == 75
    assert reply.find_percent({"score": "62%"}) == 62
    assert reply.find_percent({"score": 7}) == 78  # a lone number up to 9 is a band


def test_no_score_means_no_result() -> None:
    assert reply.read({"output_payload": {"summary": "Could not score.", "band": "B"}}) is None
    assert reply.read({"status": "failed"}) is None
    assert reply.read("not json at all") is None


def test_known_shape_keeps_its_score_and_gains_missing_feedback() -> None:
    body = {"output_payload": {"assessment": {"scores": {"overall_band": 6.5}}, "feedback_text": "x",
                               "feedback": "Answer the question directly.", "suggestions": ["Give one example"]}}
    strict = parse_agent(body, ["fluency"])
    filled = reply.fill(strict, body)
    assert strict is not None and filled is not None
    assert filled.overall == strict.overall == round(6.5 / 9 * 100)
    assert filled.summary == "Answer the question directly." and filled.improvements == ["Give one example"]


def test_fill_keeps_a_complete_strict_result() -> None:
    full = AIScore(overall=50, dimensions=[], summary="s", strengths=["a"], improvements=["b"], corrected_version="")
    assert reply.fill(full, {"score": 99}) is full
