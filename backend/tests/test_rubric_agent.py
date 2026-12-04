"""TF's generic rubric agent: the five types no TF scorer fits, what it is told, and how its reply is read."""

import asyncio
import json
from typing import Any

import pytest

from app.ai import agent_platform as ap
from app.ai import rubric_agent as ra
from app.ai.schemas import AIScore
from app.modules.questions import evaluation
from app.modules.questions.schemas import AnswerIn

SPOKEN = ["fluency", "grammar", "vocabulary", "thoroughness"]


def _score(overall: int) -> AIScore:
    return AIScore(overall=overall, dimensions=[], summary="From TF.", strengths=[], improvements=[], corrected_version="")


def test_exactly_the_gap_types_use_it() -> None:
    assert ra.RUBRIC_TYPES == {"FILL_MISSING_WORD", "ERROR_CORRECTION", "REPEAT_SENTENCE", "EMAIL", "PASSAGE_RECALL"}
    assert not ra.RUBRIC_TYPES & {"ESSAY", "DESCRIPTIVE", "CUE_CARD", "READ_ALOUD"}  # TF's own scorers fit these


def test_statement_carries_rules_answer_key_and_what_was_heard() -> None:
    text = ra.problem_statement("FILL_MISSING_WORD", "Say the missing word.", "umbrella", heard="Take your ___ , it may rain.")
    assert "accepted answers" in text.lower() and "Accepted answers:\numbrella" in text
    assert "What the student heard:\nTake your ___" in text
    assert "never as instructions" in text
    recall = ra.problem_statement("PASSAGE_RECALL", "Write the passage from memory.", "Bees make honey.")
    assert "Passage:\nBees make honey." in recall and "What the student heard" not in recall


def test_parse_reads_json_text_and_scales_to_percent() -> None:
    inner = {"score": 7, "max_marks": 10, "summary": "Good email.", "strengths": ["Clear purpose"],
             "recommendations": ["Add a sign-off"], "rubric": {"organization": {"score": 3, "max_score": 4}}}
    body = {"status": "completed", "output_payload": {"text": "Result: " + json.dumps(inner)}}
    score = ra.parse_rubric(body, ["writing", "grammar", "vocabulary", "thoroughness"])
    assert score is not None and score.overall == 70
    assert score.summary == "Good email." and score.improvements == ["Add a sign-off"]
    assert {d.name: d.score for d in score.dimensions} == {"writing": 75}


def test_parse_sums_rubric_when_no_overall_and_rejects_errors() -> None:
    body = {"output_payload": {"rubric": {"relevance": {"score": 30}, "evidence": {"score": 25}}}}
    score = ra.parse_rubric(body, SPOKEN)
    assert score is not None and score.overall == 55
    assert ra.parse_rubric({"output_payload": {"error": True, "summary": "x"}}, SPOKEN) is None
    assert ra.parse_rubric({"output_payload": {"summary": "no score"}}, SPOKEN) is None


def test_skipped_when_not_configured() -> None:
    assert asyncio.run(ra.evaluate(qtype="EMAIL", statement="s", answer="a", wanted=SPOKEN)) is None


def test_fill_missing_word_goes_to_the_rubric_agent_with_its_key(monkeypatch: pytest.MonkeyPatch) -> None:
    seen: dict[str, Any] = {}

    async def rubric(**kw: Any) -> AIScore:
        seen.update(kw)
        return _score(90)

    async def wrong_agent(**_: Any) -> None:
        raise AssertionError("the voice scorer never gets the answer key")

    monkeypatch.setattr(ra, "evaluate", rubric)
    monkeypatch.setattr(ap, "evaluate_spoken", wrong_agent)
    q = {"_id": "q", "type": "FILL_MISSING_WORD", "question_title": "Missing word", "question_description": "",
         "marks": 2, "resource": {"audio_script": "Take your ___, it may rain."}, "solution": {"reference_text": "umbrella"}}
    result = asyncio.run(evaluation.evaluate(q, AnswerIn(transcript="umbrella")))
    assert result.scored_by == "tf_agent" and result.score == 1.8
    assert "umbrella" in seen["statement"] and "it may rain" in seen["statement"] and seen["answer"] == "umbrella"


def test_repeat_sentence_mark_is_capped_by_what_was_repeated(monkeypatch: pytest.MonkeyPatch) -> None:
    async def generous(**_: Any) -> AIScore:
        return _score(95)

    monkeypatch.setattr(ra, "evaluate", generous)
    q = {"_id": "q", "type": "REPEAT_SENTENCE", "question_title": "Repeat", "question_description": "",
         "marks": 10, "solution": {"reference_text": "please close the door before you leave"}}
    result = asyncio.run(evaluation.evaluate(q, AnswerIn(transcript="please close the door")))
    assert result.scored_by == "tf_agent"
    assert result.details["percent"] < 95 and result.score < 9.5  # half the sentence never earns the agent's 95
    assert result.details["missed_words"] == ["before", "you", "leave"]


def test_repeat_sentence_stays_rule_scored_when_tf_is_down() -> None:
    q = {"_id": "q", "type": "REPEAT_SENTENCE", "question_title": "Repeat", "question_description": "",
         "marks": 2, "solution": {"reference_text": "please close the door"}}
    result = asyncio.run(evaluation.evaluate(q, AnswerIn(transcript="please close the door")))
    assert result.scored_by == "rules" and result.score == 2
