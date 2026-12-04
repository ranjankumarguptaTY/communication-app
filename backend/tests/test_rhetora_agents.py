"""The HR interview and group discussion agents (Rhetora-HR-and-GD-API), with a fake agent."""

import copy
import datetime
from typing import Any

import pytest
from bson import ObjectId

from app.ai import rhetora_agents
from app.modules.discussions import agent as gd_agent
from app.modules.discussions import service as discussions
from app.modules.interview import service as interviews
from app.modules.interview.schemas import AnswerIn, StartInterviewIn

USER = {"_id": ObjectId(), "institution_id": ObjectId()}


def test_the_result_is_read_from_output_payload_text() -> None:
    envelope = {"status": "completed", "output_payload": {"text": '```json\n{"task": "turn", "question": "Hi"}\n```'}}
    assert rhetora_agents.result_of(envelope) == {"task": "turn", "question": "Hi"}
    assert rhetora_agents.result_of({"status": "failed", "output_payload": {"text": "{}"}}) is None
    assert rhetora_agents.result_of({"status": "completed", "output_payload": {"text": "not json"}}) is None


# ---------- HR interview ----------


class FakeHR:
    """Answers like the agent: an opening, then a score and the next question."""

    def __init__(self) -> None:
        self.calls: list[dict[str, Any]] = []
        self.next_action = "main"

    async def run(self, agent_id: str, fields: dict[str, Any]) -> dict[str, Any] | None:
        self.calls.append(copy.deepcopy(fields))
        if fields["task"] == "turn" and not fields["transcript"]:
            return {"task": "turn", "answer_score": None, "next_action": "main",
                    "question": "Tell me about yourself.", "question_kind": "introduction"}
        if fields["task"] == "turn":
            n = fields["main_asked"] + fields["cross_asked"]
            return {"task": "turn", "next_action": self.next_action, "question": f"Question {n + 1}?",
                    "question_kind": "cross" if self.next_action == "cross" else "job",
                    "answer_score": {"overall": 48, "relevance": 12, "structure": 8, "examples": 4,
                                     "communication": 14, "manner": 10, "feedback": "Too general.",
                                     "strength": "Calm", "improvement": "Add an example"}}
        if fields["task"] == "final":
            return {"task": "final", "overall": 78, "readiness": "Ready", "summary": "Good round.",
                    "criteria": {"relevance": 20, "structure": 15, "examples": 15, "communication": 16, "manner": 12},
                    "strengths": ["Specific examples"], "focus_areas": [{"area": "Structure", "next_step": "Use STAR"}]}
        return None


@pytest.fixture
def hr(monkeypatch: pytest.MonkeyPatch) -> tuple[FakeHR, dict[str, Any]]:
    fake, db = FakeHR(), {}
    monkeypatch.setattr(rhetora_agents, "configured", lambda: True)
    monkeypatch.setattr(rhetora_agents, "run", fake.run)

    async def for_interview(_: ObjectId) -> None:
        return None

    async def insert(doc: dict[str, Any]) -> dict[str, Any]:
        db.update(doc, _id=ObjectId(), created_at=datetime.datetime.now())
        return db

    async def get_for_user(_: ObjectId, __: ObjectId) -> dict[str, Any]:
        return copy.deepcopy(db)

    async def record_answer(_: ObjectId, index: int, answer: dict[str, Any], following: dict[str, Any] | None) -> dict[str, Any]:
        db["questions"][index].update(answer)
        if following:
            db["questions"].append(following)
            db["cross_asked" if following["kind"] == "cross" else "main_asked"] += 1
        return copy.deepcopy(db)

    async def finish(_: ObjectId, fields: dict[str, Any]) -> dict[str, Any]:
        db.update(fields, status="completed")
        return copy.deepcopy(db)

    async def record_rows(_: list[dict[str, Any]]) -> None:
        return None

    monkeypatch.setattr(interviews.resumes, "for_interview", for_interview)
    for name, fn in (("insert", insert), ("get_for_user", get_for_user), ("record_answer", record_answer), ("finish", finish)):
        monkeypatch.setattr(interviews.repository, name, fn)
    monkeypatch.setattr(interviews.pillars, "record_rows", record_rows)
    return fake, db


def _answer(interview_id: str, index: int, text: str = "I did testing in my internship.") -> Any:
    import asyncio

    return asyncio.run(interviews.answer(USER, interview_id, index, AnswerIn(transcript=text)))


def test_agent_interview_asks_one_question_at_a_time_and_hides_scores(hr: tuple[FakeHR, dict[str, Any]]) -> None:
    import asyncio

    fake, db = hr
    out = asyncio.run(interviews.start(USER, StartInterviewIn(role="QA Engineer")))
    assert db["engine"] == "agent" and [q.text for q in out.questions] == ["Tell me about yourself."]
    assert fake.calls[0]["plan"] == {"main_questions": 7, "max_cross_questions": 3} and fake.calls[0]["timed"] is False

    out = _answer(out.id, 0)
    assert len(out.questions) == 2 and out.questions[0].score is None  # stored, not shown
    assert db["questions"][0]["score"] == 48 and db["questions"][0]["criteria"]["relevance"] == 12
    sent = fake.calls[-1]["transcript"]
    assert sent[-1] == {"speaker": "student", "kind": "answer", "text": "I did testing in my internship."}


def test_no_cross_question_after_the_introduction_and_at_most_one_per_main(hr: tuple[FakeHR, dict[str, Any]]) -> None:
    import asyncio

    fake, db = hr
    out = asyncio.run(interviews.start(USER, StartInterviewIn(role="QA Engineer")))
    fake.next_action = "cross"
    out = _answer(out.id, 0)  # after the introduction: a main question instead
    assert out.questions[1].kind == "main" and db["main_asked"] == 2
    out = _answer(out.id, 1)  # a vague answer to a main question: one cross-question
    assert out.questions[2].kind == "cross" and db["cross_asked"] == 1
    out = _answer(out.id, 2)  # never a cross-question on a cross-question
    assert out.questions[3].kind == "main"


def test_the_round_ends_after_the_planned_main_questions(hr: tuple[FakeHR, dict[str, Any]]) -> None:
    import asyncio

    fake, db = hr
    out = asyncio.run(interviews.start(USER, StartInterviewIn(role="QA Engineer")))
    for index in range(7):
        out = _answer(out.id, index)
    assert out.status == "completed" and len(out.questions) == 7
    assert out.overall_score == 78 and out.readiness == "Ready" and out.criteria["manner"] == 12
    assert out.focus_areas == ["Structure: Use STAR"] and out.questions[0].score == 48  # shown now
    final = fake.calls[-1]
    assert final["task"] == "final" and final["ending"] == "completed" and final["main_answered"] == 7
    assert final["answer_scores"][0] == {"kind": "main", "question_kind": "introduction", "overall": 48,
                                         "relevance": 12, "structure": 8, "examples": 4, "communication": 14,
                                         "manner": 10, "feedback": "Too general."}


def test_submitting_early_says_so(hr: tuple[FakeHR, dict[str, Any]]) -> None:
    import asyncio

    fake, _ = hr
    out = asyncio.run(interviews.start(USER, StartInterviewIn(role="QA Engineer")))
    out = _answer(out.id, 0)
    asyncio.run(interviews.finish(USER, out.id))
    assert fake.calls[-1]["ending"] == "submitted" and fake.calls[-1]["main_answered"] == 1


# ---------- group discussion ----------


LINES = [{"speaker": "moderator", "text": "Today's topic is AI. Who would like to begin?"},
         {"speaker": "you", "text": "AI helps students learn faster."}]


async def test_gd_lines_only_for_the_requested_speakers(monkeypatch: pytest.MonkeyPatch) -> None:
    async def run(agent_id: str, fields: dict[str, Any]) -> dict[str, Any]:
        assert fields["speak_as"] == [{"role": "against", "name": "Meera"}, {"role": "neutral", "name": "Kabir"}]
        assert fields["transcript"][1] == {"speaker": "Student", "role": "student", "text": "AI helps students learn faster."}
        return {"task": "speak", "lines": [
            {"role": "student", "name": "Student", "text": "I agree with myself."},  # never the student
            {"role": "for", "name": "Meera", "text": "Wrong side."},  # not her role
            {"role": "against", "name": "Meera", "text": "Student, a rewrite can hide a copied idea."},
            {"role": "for", "name": "Aarav", "text": "Not asked to speak."},
        ]}

    monkeypatch.setattr(rhetora_agents, "run", run)
    lines = await gd_agent.speak("AI in college", LINES, ["meera", "kabir"])
    assert lines == [{"speaker": "meera", "text": "Student, a rewrite can hide a copied idea."}]


async def test_gd_missing_lines_are_filled_by_other_participants(monkeypatch: pytest.MonkeyPatch) -> None:
    async def run(agent_id: str, fields: dict[str, Any]) -> dict[str, Any]:
        first = fields["speak_as"][0]
        return {"task": "speak", "lines": [{**first, "text": "A real reply to Student."}]}

    monkeypatch.setattr(rhetora_agents, "run", run)
    replies = await discussions._replies("AI in college", LINES, 2)
    assert len(replies) == 2 and replies[0]["text"] == "A real reply to Student."
    assert replies[0]["speaker"] != replies[1]["speaker"]


CRITERIA = ["content_and_relevance", "communication_and_clarity", "initiative_and_leadership",
            "listening_and_building", "teamwork_and_politeness", "conclusion"]


async def test_gd_final_maps_the_six_criteria_or_falls_back(monkeypatch: pytest.MonkeyPatch) -> None:
    sent: list[dict[str, Any]] = []
    names = list(CRITERIA)

    async def run(agent_id: str, fields: dict[str, Any]) -> dict[str, Any]:
        sent.append(fields)
        return {"task": "final", "overall": 78, "summary": "Clear.", "strengths": ["Opened"], "improvements": ["Sum up"],
                "criteria": [{"name": n, "score": 80, "reason": "Good."} for n in names]}

    monkeypatch.setattr(rhetora_agents, "run", run)
    result = await discussions._score("AI in college", LINES, "submitted")
    assert result.overall_score == 78 and result.criteria[3].name == "Listening and building on others"
    assert sent[0]["student_turns"] == 1 and sent[0]["turn_limit"] == 6 and sent[0]["ending"] == "submitted"

    names.pop()  # one criterion missing: the offline score instead
    fallback = await discussions._score("AI in college", LINES, "submitted")
    assert len(fallback.criteria) == 6 and fallback.summary != "Clear."


def test_an_opening_on_another_topic_is_replaced() -> None:
    topic = "Work from home is here to stay"
    assert not discussions.on_topic("Today's topic is whether social media does more harm than good.", topic)
    assert discussions.on_topic("Today's topic is whether work from home is here to stay. Who begins?", topic)


def test_the_stand_in_question_keeps_motivation_for_last() -> None:
    from app.modules.interview import fallback

    doc: dict[str, Any] = {"role": "QA Engineer", "plan": {"main_questions": 7}, "main_asked": 1,
                           "questions": [{"text": "Tell me about yourself."}]}
    assert not fallback.next_main(doc).startswith("Why do you want")
    doc["main_asked"] = 6
    assert fallback.next_main(doc).startswith("Why do you want to work as a QA Engineer")
