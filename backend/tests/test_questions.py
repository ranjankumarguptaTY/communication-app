"""Question bank: per-type validation, scoring, and that no answer key ever reaches a student."""

import asyncio
import io
import json
from datetime import UTC, datetime
from typing import Any

import pytest
from bson import ObjectId
from openpyxl import Workbook

from app.core.errors import ValidationAppError
from app.domain.catalog import AreaDef, ModuleDef, SkillDef, TopicDef
from app.domain.questions import QuestionType
from app.domain.students import level_for
from app.modules.media.service import sniff
from app.modules.questions import bulk, validation
from app.modules.questions.evaluation import evaluate
from app.modules.questions.schemas import AnswerIn, QuestionIn
from app.modules.questions.view import to_view

T = QuestionType
AUDIO = "a" * 24
IMAGE = "i" * 24


def base(qtype: T, **kw: Any) -> dict[str, Any]:
    return {
        "question_title": f"Sample {qtype.value}", "type": qtype, "applications": ["placement"],
        "difficulty_level": "easy", "component": "grammar", "module": "grammar", "marks": 2, **kw,
    }


# One valid question per type, used by several tests below.
VALID: dict[T, dict[str, Any]] = {
    T.MCQ: base(T.MCQ, solution={"options": {"A": "a", "B": "an"}, "correct_options": ["A"], "answer_explanation": "consonant sound"}),
    T.IDENTIFYING_INFORMATION: base(T.IDENTIFYING_INFORMATION, solution={"correct_options": ["C"]}),
    T.READING_COMPREHENSION: base(T.READING_COMPREHENSION, solution={"options": {"A": "x", "B": "y"}, "correct_options": ["B"], "passage": "A long passage."}),
    T.SELECT_IN_PASSAGE: base(T.SELECT_IN_PASSAGE, solution={"options": {"0": "First.", "1": "Second."}, "correct_options": ["1"]}),
    **{
        t: base(t, question_description="I ${blank} home and ${blank} dinner.", solution={"blanks": [
            {"blank_id": "b1", "blank_answer": "went", "alternate_answers": ["walked"]}, {"blank_id": "b2", "blank_answer": "ate"},
        ]})
        for t in (T.BLANKS, T.NOTE_COMPLETION, T.SENTENCE_COMPLETION, T.SUMMARY_COMPLETION, T.TABLE_COMPLETION, T.SHORT_ANSWERS)
    },
    T.FILL_IN_THE_BLANKS: base(T.FILL_IN_THE_BLANKS, question_description="It was ${blank} honour.", solution={"blanks": [
        {"blank_id": "b1", "options": {"A": "a", "B": "an"}, "correct_options": ["B"]},
    ]}),
    T.SUMMARY_COMPLETION_BLANKS: base(T.SUMMARY_COMPLETION_BLANKS, question_description="They ${blank} and ${blank}.", solution={
        "options": {"A": "met", "B": "left", "C": "won"}, "blanks": [{"blank_id": "b1", "correct_options": ["A"]}, {"blank_id": "b2", "correct_options": ["C"]}],
    }),
    T.MULTIPLE_SENTENCE_ENDINGS: base(T.MULTIPLE_SENTENCE_ENDINGS, question_description="He ${blank}\nShe ${blank}", solution={
        "options": {"A": "ran.", "B": "sang.", "C": "slept."}, "blanks": [{"blank_id": "b1", "correct_options": ["A"]}, {"blank_id": "b2", "correct_options": ["B"]}],
    }),
    T.FLOW_CHART_COMPLETION: base(T.FLOW_CHART_COMPLETION, solution={
        "steps": ["Apply", "Attend the ${blank}"], "options": {"A": "interview", "B": "party"}, "blanks": [{"blank_id": "b1", "correct_options": ["A"]}],
    }),
    T.JUMBLED_SENTENCES: base(T.JUMBLED_SENTENCES, solution={"pieces": ["She", "has been working", "here", "since 2020"]}),
    T.MATCH_THE_FOLLOWING: base(T.MATCH_THE_FOLLOWING, solution={"matching": {"A": "Punctual", "B": "Diligent", "1": "Hard-working", "2": "On time"}, "correct_matching": {"A": "2", "B": "1"}}),
    T.MATCHING_FEATURES: base(T.MATCHING_FEATURES, solution={"matching": {"A": "x", "B": "y", "C": "z", "1": "p", "2": "q"}, "correct_matching": {"A": "1", "B": "1", "C": "2"}}),
    T.PLAN_MAP_DIAGRAM_LABELLING: base(T.PLAN_MAP_DIAGRAM_LABELLING, resource={"image_ids": [IMAGE]}, solution={
        "matching": {"A": "Spot 1", "B": "Spot 2", "1": "Library", "2": "Gym"}, "correct_matching": {"A": "2", "B": "1"},
    }),
    T.ESSAY: base(T.ESSAY, question_description="Write about teamwork.", solution={"answer_explanation": "A model essay."}),
    T.EMAIL: base(T.EMAIL, question_description="Confirm an interview."),
    T.DESCRIPTIVE: base(T.DESCRIPTIVE, question_description="Describe your town."),
    T.PASSAGE_RECALL: base(T.PASSAGE_RECALL, duration=120, passage_view_time=30, solution={"passage": "Read this."}),
    T.READ_ALOUD: base(T.READ_ALOUD, question_description="The quick brown fox jumps over the lazy dog."),
    T.REPEAT_SENTENCE: base(T.REPEAT_SENTENCE, solution={"reference_text": "Please close the door."}),
    T.DESCRIBE_IMAGE: base(T.DESCRIBE_IMAGE, resource={"image_ids": [IMAGE]}),
    **{t: base(t, resource={"audio_script": "Please close the door."}) for t in (T.RETELL_LECTURE, T.LISTEN_AND_ANSWER, T.CONVERSATION_RESPONSE, T.FILL_MISSING_WORD, T.ERROR_CORRECTION)},
    T.CUE_CARD: base(T.CUE_CARD, question_description="Talk about a book you like."),
    T.DISCUSSION: base(T.DISCUSSION, question_description="Discuss remote work."),
}


def doc_for(qtype: T) -> dict[str, Any]:
    q = validation.check(QuestionIn.model_validate(VALID[qtype]))
    return {**q.model_dump(), "_id": ObjectId(), "type": qtype.value}


def test_every_type_has_a_valid_sample() -> None:
    assert set(VALID) == set(QuestionType)
    for qtype in QuestionType:
        validation.check(QuestionIn.model_validate(VALID[qtype]))


@pytest.mark.parametrize("qtype", list(QuestionType))
def test_student_view_never_contains_the_answer_key(qtype: T) -> None:
    view = to_view(doc_for(qtype)).model_dump_json()
    for secret in ("correct_options", "correct_matching", "blank_answer", "alternate_answers", "reference_text",
                   "answer_explanation", "consonant sound", "A model essay", "Please close the door", '"went"', "walked"):
        assert secret not in view, (qtype, secret)


# ---------- validation ----------


@pytest.mark.parametrize(
    ("qtype", "change", "message"),
    [
        (T.MCQ, {"solution": {"options": {"A": "a"}, "correct_options": ["A"]}}, "at least 2"),
        (T.MCQ, {"solution": {"options": {"A": "a", "B": "b"}, "correct_options": ["A", "B"]}}, "exactly one"),
        (T.MCQ, {"solution": {"options": {"A": "a", "B": "A"}, "correct_options": ["A"]}}, "same text"),
        (T.BLANKS, {"question_description": "No blanks here."}, "${blank}"),
        (T.MATCH_THE_FOLLOWING, {"solution": {"matching": {"A": "x", "B": "y", "1": "p", "2": "q"}, "correct_matching": {"A": "1", "B": "1"}}}, "different"),
        (T.MULTIPLE_SENTENCE_ENDINGS, {"solution": {"options": {"A": "x", "B": "y"}, "blanks": [{"blank_id": "b1", "correct_options": ["A"]}, {"blank_id": "b2", "correct_options": ["A"]}]}}, "different correct ending"),
        (T.REPEAT_SENTENCE, {"solution": {}}, "what the student hears"),
        (T.RETELL_LECTURE, {"resource": {}}, "what the student hears"),
        (T.RETELL_LECTURE, {"resource": {"audio_id": AUDIO}}, "what the student hears"),  # a recording no longer counts
        (T.PASSAGE_RECALL, {"passage_view_time": 500}, "reading time"),
        (T.JUMBLED_SENTENCES, {"solution": {"pieces": ["one", "two"]}}, "at least 3"),
        (T.JUMBLED_SENTENCES, {"solution": {"pieces": ["Go", "go", "GO"]}}, "not all be the same"),
    ],
)
def test_invalid_answer_keys_are_rejected(qtype: T, change: dict[str, Any], message: str) -> None:
    with pytest.raises(ValidationAppError, match=message.replace("$", r"\$").replace("{", r"\{").replace("}", r"\}")):
        validation.check(QuestionIn.model_validate({**VALID[qtype], **change}))


def test_identifying_information_options_are_fixed() -> None:
    q = validation.check(QuestionIn.model_validate(VALID[T.IDENTIFYING_INFORMATION]))
    assert q.solution.options == {"A": "TRUE", "B": "FALSE", "C": "NOT GIVEN"}


# ---------- scoring ----------


def score(qtype: T, **answer: Any) -> tuple[float, str]:
    result = asyncio.run(evaluate(doc_for(qtype), AnswerIn(**answer)))
    return result.score, result.verdict


def test_single_answer_mcq_is_right_or_wrong() -> None:
    assert score(T.MCQ, options=["A"]) == (2, "correct")
    assert score(T.MCQ, options=["B"]) == (0, "wrong")
    assert score(T.MCQ) == (0, "unanswered")


def test_multi_answer_mcq_gives_a_share_per_right_pick_less_wrong_picks() -> None:
    q = doc_for(T.MCQ)
    q.update(marks=4, is_multi_answer=True)
    q["solution"] = {**q["solution"], "options": {"A": "a", "B": "b", "C": "c", "D": "d"}, "correct_options": ["A", "B"]}

    def mark(*picked: str) -> tuple[float, str]:
        result = asyncio.run(evaluate(q, AnswerIn(options=list(picked))))
        return result.score, result.verdict

    assert mark("A", "B") == (4, "correct")
    assert mark("A") == (2, "partly")  # one of two right answers
    assert mark("A", "C") == (0, "wrong")  # the wrong pick cancels the right one
    assert mark("A", "B", "C", "D") == (0, "wrong")  # ticking everything earns nothing
    assert mark("A", "B", "C") == (2, "partly")


def test_typed_blanks_ignore_case_and_spacing_and_accept_alternatives() -> None:
    assert score(T.BLANKS, blank_options={"b1": "  WENT ", "b2": "ate"}) == (2, "correct")
    assert score(T.BLANKS, blank_options={"b1": "walked", "b2": "ate"}) == (2, "correct")
    assert score(T.BLANKS, blank_options={"b1": "went", "b2": "eat"}) == (1, "partly")  # 1 of 2 blanks
    assert score(T.BLANKS, blank_options={"b1": "go", "b2": "eat"}) == (0, "wrong")


def test_choice_and_bank_blanks() -> None:
    assert score(T.FILL_IN_THE_BLANKS, blanks_options_set={"b1": ["B"]})[1] == "correct"
    assert score(T.SUMMARY_COMPLETION_BLANKS, blanks_options_set={"b1": ["A"], "b2": ["B"]}) == (1, "partly")
    assert score(T.FLOW_CHART_COMPLETION, blanks_options_set={"b1": ["A"]})[1] == "correct"


def test_matching_gives_a_share_per_pair() -> None:
    assert score(T.MATCH_THE_FOLLOWING, matching={"A": "2", "B": "1"})[1] == "correct"
    assert score(T.MATCH_THE_FOLLOWING, matching={"A": "2", "B": "2"}) == (1, "partly")
    assert score(T.MATCHING_FEATURES, matching={"A": "1", "B": "1", "C": "2"})[1] == "correct"


def test_jumbled_sentences_credit_pieces_in_the_right_order() -> None:
    right = ["She", "has been working", "here", "since 2020"]
    assert score(T.JUMBLED_SENTENCES, order=right) == (2, "correct")
    assert score(T.JUMBLED_SENTENCES, order=["  she", "HAS BEEN WORKING", "here ", "since 2020"])[1] == "correct"
    # one swap: 3 of 4 pieces still in order -> 2 of the 3 steps -> 2/3 of 2 marks
    assert score(T.JUMBLED_SENTENCES, order=["She", "here", "has been working", "since 2020"]) == (1.33, "partly")
    assert score(T.JUMBLED_SENTENCES, order=["here", "She", "since 2020", "has been working"]) == (0.67, "partly")
    assert score(T.JUMBLED_SENTENCES, order=["since 2020", "here", "has been working", "She"]) == (0, "wrong")  # reversed
    assert score(T.JUMBLED_SENTENCES, order=["She", "She", "here", "since 2020"]) == (0, "wrong")  # not the same pieces
    assert score(T.JUMBLED_SENTENCES) == (0, "unanswered")


def test_jumbled_pieces_are_shuffled_and_never_in_the_right_order() -> None:
    doc = doc_for(T.JUMBLED_SENTENCES)
    right = doc["solution"]["pieces"]
    for seed in (f"attempt-{i}" for i in range(40)):
        shown = to_view(doc, seed=seed).pieces
        assert sorted(shown) == sorted(right) and shown != right
    assert to_view(doc, seed="x").pieces == to_view(doc, seed="x").pieces  # stable on reload


def test_bulk_row_reads_jumbled_pieces() -> None:
    row = {"componentName": "Grammar", "moduleName": "articles", "questionTitle": "Order", "questionType": "JUMBLED_SENTENCES",
           "orderedPieces": "She | has been working|here||since 2020"}
    rows = bulk.read_rows(sheet([row]))
    q = bulk.build_question(rows[0], bulk._place(rows[0], SKILLS, MODULES), {}, {})
    assert q.solution.pieces == ["She", "has been working", "here", "since 2020"]


def test_select_in_passage() -> None:
    assert score(T.SELECT_IN_PASSAGE, options=["1"])[1] == "correct"


def test_read_aloud_scores_the_words_said() -> None:
    full, verdict = score(T.READ_ALOUD, transcript="the quick brown fox jumps over the lazy dog")
    assert verdict == "correct" and full == 2
    half, _ = score(T.READ_ALOUD, transcript="the quick brown")
    assert 0 < half < full


def test_read_aloud_lists_substituted_and_extra_words() -> None:
    result = asyncio.run(evaluate(doc_for(T.READ_ALOUD), AnswerIn(transcript="the quick red fox jumps over the very lazy dog")))
    assert result.details["substituted_words"] == ["brown -> red"]
    assert result.details["added_words"] == ["very"]
    dims = result.details["dimensions"]
    assert isinstance(dims, dict) and set(dims) == {"pronunciation", "fluency"}


def test_ai_rubric_falls_back_to_the_type_guide() -> None:
    from app.ai.prompts import TYPE_GUIDES, type_rubric

    assert TYPE_GUIDES["CUE_CARD"] in type_rubric("CUE_CARD", spoken=True)
    assert "written" in type_rubric("ESSAY", spoken=False)
    assert "Assess how well" in type_rubric("UNKNOWN", spoken=False)


def test_written_answers_fall_back_offline_without_ai(monkeypatch: pytest.MonkeyPatch) -> None:
    from app.modules.questions import evaluation

    async def no_ai(*_: Any, **__: Any) -> None:
        return None

    monkeypatch.setattr(evaluation.ai, "structured", no_ai)
    result = asyncio.run(evaluate(doc_for(T.ESSAY), AnswerIn(answer="Teamwork matters because people share ideas. " * 20)))
    assert result.scored_by == "offline" and 0 < result.score <= 2 and result.reason


def test_marks_come_from_the_question_not_the_client() -> None:
    result = asyncio.run(evaluate({**doc_for(T.MCQ), "marks": 5}, AnswerIn(options=["A"])))
    assert result.score == 5 and result.max_score == 5


# ---------- students, media ----------


def test_level_groups() -> None:
    assert level_for(30) == "beginner" and level_for(60) == "intermediate" and level_for(90) == "advanced"


def test_media_type_comes_from_the_bytes() -> None:
    assert sniff(b"\x89PNG\r\n\x1a\n" + b"0" * 8) == ("image/png", "image")
    assert sniff(b"ID3" + b"0" * 13) == ("audio/mpeg", "audio")
    assert sniff(b"<html><script>alert(1)</script>") is None


# ---------- bulk upload ----------


SKILLS = [SkillDef("grammar", "Grammar")]
MODULES = [ModuleDef("articles", "Articles", "", "grammar", "mcq", (), (), areas=(AreaDef("a_an", "Choosing a or an", (TopicDef("vowel", "Vowel sounds"),)),))]


def sheet(rows: list[dict[str, Any]]) -> bytes:
    book = Workbook()
    ws = book.active
    assert ws is not None
    ws.title = "QuestionSheet"
    header = sorted({k for r in rows for k in r})
    ws.append(header)
    for r in rows:
        ws.append([r.get(h) for h in header])
    out = io.BytesIO()
    book.save(out)
    return out.getvalue()


def test_bulk_row_builds_a_question_with_names_resolved() -> None:
    row = {
        "componentName": "Grammar", "moduleName": "articles", "areaName": "Choosing a or an", "topicName": "Vowel sounds",
        "questionTitle": "Article", "questionType": "mcq", "difficultyLevel": "MEDIUM", "applications": "PLACEMENT, IELTS",
        "status": "NEW", "optionA": "a", "optionB": "an", "correctOptions": "B", "marks": 1,
    }
    rows = bulk.read_rows(sheet([row]))
    place = bulk._place(rows[0], SKILLS, MODULES)
    q = bulk.build_question(rows[0], place, {}, {})
    assert (q.component, q.module, q.area, q.topic) == ("grammar", "articles", "a_an", "vowel")
    assert q.applications == ["placement", "ielts"] and q.status == "draft" and q.difficulty_level == "medium"
    assert q.solution.correct_options == ["B"]


def test_bulk_row_errors_name_the_column() -> None:
    row = {"componentName": "Grammar", "moduleName": "articles", "questionTitle": "Blanks", "questionType": "BLANKS",
           "questionDescription": "I ${blank}.", "blanksJson": "[not json"}
    rows = bulk.read_rows(sheet([row]))
    with pytest.raises(bulk.RowFailed) as err:
        bulk.build_question(rows[0], bulk._place(rows[0], SKILLS, MODULES), {}, {})
    assert err.value.column == "blanksJson"
    with pytest.raises(bulk.RowFailed) as err2:
        bulk._place({**rows[0], "moduleName": "Nope"}, SKILLS, MODULES)
    assert err2.value.column == "moduleName"


def test_bulk_accepts_tf_camel_case_blanks() -> None:
    row = {"componentName": "grammar", "moduleName": "Articles", "questionTitle": "Past", "questionType": "BLANKS",
           "questionDescription": "I ${blank}.", "blanksJson": json.dumps([{"blankId": "b1", "blankAnswer": "went"}])}
    rows = bulk.read_rows(sheet([row]))
    q = bulk.build_question(rows[0], bulk._place(rows[0], SKILLS, MODULES), {}, {})
    assert q.solution.blanks[0].blank_answer == "went"


def test_bulk_rejects_an_empty_sheet() -> None:
    with pytest.raises(ValidationAppError):
        bulk.read_rows(sheet([]))


_ = datetime.now(UTC)  # keep tz import used for future time-based tests


def test_learner_profile_with_course_does_not_crash(monkeypatch: pytest.MonkeyPatch) -> None:
    """Regression: a profile carrying `course` used to be passed as a keyword twice."""
    from app.modules.users import repository as users

    saved: dict[str, Any] = {}

    class Col:
        async def insert_one(self, doc: dict[str, Any]) -> Any:
            saved.update(doc)
            return type("R", (), {"inserted_id": ObjectId()})()

    monkeypatch.setattr(users, "_col", lambda: Col())
    doc = asyncio.run(users.create(email="a@example.com", full_name="A B", password_hash="x",
                                   profile={"course": "ielts", "passout_year": 2026, "branch": "CSE", "level": None}))
    assert doc["course"] == "ielts" and doc["passout_year"] == 2026 and doc["level"] == "beginner"


def test_listening_is_text_only_and_the_text_never_reaches_the_student() -> None:
    q = validation.check(QuestionIn.model_validate(base(T.LISTEN_AND_ANSWER, resource={"audio_id": AUDIO, "audio_script": "Gate four."})))
    assert q.resource.audio_id is None and q.resource.audio_script == "Gate four."  # uploads are dropped
    view = to_view({**q.model_dump(), "_id": ObjectId()})
    assert view.audio_script == "" and "Gate four" not in view.model_dump_json()
    assert view.audio_url and "/speech/listen/" in view.audio_url


def test_repeat_sentence_needs_its_sentence_only_once() -> None:
    q = validation.check(QuestionIn.model_validate(base(T.REPEAT_SENTENCE, solution={"reference_text": "Shut the gate."})))
    assert q.resource.audio_script == "Shut the gate."
    q = validation.check(QuestionIn.model_validate(base(T.REPEAT_SENTENCE, resource={"audio_script": "Shut the gate."})))
    assert q.solution.reference_text == "Shut the gate."
