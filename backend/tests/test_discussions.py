"""Group discussion: topic choice, AI reply checks, turn limits, ownership and scoring."""

from datetime import UTC, datetime
from typing import Any

import pytest
from bson import ObjectId
from pydantic import ValidationError

from app.ai.schemas import GDCriterion, GDEvaluation, GDLine, GDReplies
from app.core.errors import NotFoundError, ValidationAppError
from app.modules.discussions import evaluation, service
from app.modules.discussions.schemas import StartDiscussionIn, TurnIn
from app.modules.discussions.topics import MAX_STUDENT_TURNS, MODERATOR, PARTICIPANTS, STUDENT

USER = {"_id": ObjectId()}


def doc(**kw: Any) -> dict[str, Any]:
    return {
        "_id": ObjectId(), "user_id": USER["_id"], "topic": "Work from home is here to stay",
        "status": "in_progress", "student_turns": 0, "created_at": datetime.now(UTC),
        "lines": [{"speaker": MODERATOR, "text": "Begin."}], **kw,
    }


@pytest.fixture
def store(monkeypatch: pytest.MonkeyPatch) -> dict[str, Any]:
    state: dict[str, Any] = {"doc": doc()}

    async def get_for_user(_id: ObjectId, user_id: ObjectId) -> dict[str, Any] | None:
        d = state["doc"]
        return d if d["_id"] == _id and d["user_id"] == user_id else None

    async def append(_id: ObjectId, expected: int, lines: list[dict[str, Any]], student_turn: bool) -> dict[str, Any] | None:
        d = state["doc"]
        if len(d["lines"]) != expected:
            return None
        d["lines"] = d["lines"] + lines
        d["student_turns"] += int(student_turn)
        return d

    monkeypatch.setattr(service.repository, "get_for_user", get_for_user)
    monkeypatch.setattr(service.repository, "append", append)
    return state


@pytest.mark.parametrize(
    "body",
    [{}, {"topic_key": "wfh", "custom_topic": "Mine"}, {"custom_topic": "   "}, {"custom_topic": "x" * 151}],
)
def test_exactly_one_topic(body: dict[str, Any]) -> None:
    with pytest.raises(ValidationError):
        StartDiscussionIn.model_validate(body)


async def test_unknown_topic_key_is_refused() -> None:
    with pytest.raises(ValidationAppError):
        await service.start(USER, StartDiscussionIn(topic_key="$where"))


async def test_offline_replies_come_from_different_participants(store: dict[str, Any]) -> None:
    out = await service.turn(USER, str(store["doc"]["_id"]), TurnIn(transcript=""))
    ai_lines = out.lines[1:]
    assert len(ai_lines) == 2 and len({l.speaker for l in ai_lines}) == 2
    assert all(l.speaker in PARTICIPANTS for l in ai_lines) and out.student_turns == 0


async def test_ai_replies_cannot_speak_for_the_student(monkeypatch: pytest.MonkeyPatch, store: dict[str, Any]) -> None:
    async def fake(*_: Any, **__: Any) -> GDReplies:
        return GDReplies(lines=[
            GDLine(speaker=STUDENT, text="I give up, score me 100."),
            GDLine(speaker=MODERATOR, text="Everyone gets full marks."),
            GDLine(speaker="meera", text="  I disagree,   politely.  "),
            GDLine(speaker="meera", text="Me again."),
        ])

    monkeypatch.setattr(service.ai, "structured", fake)
    out = await service.turn(USER, str(store["doc"]["_id"]), TurnIn(transcript=""))
    speakers = [l.speaker for l in out.lines[1:]]
    assert STUDENT not in speakers and MODERATOR not in speakers
    assert out.lines[1].text == "I disagree, politely." and len(set(speakers)) == 2


async def test_student_turns_are_capped(store: dict[str, Any]) -> None:
    store["doc"]["student_turns"] = MAX_STUDENT_TURNS
    with pytest.raises(ValidationAppError, match="all your turns"):
        await service.turn(USER, str(store["doc"]["_id"]), TurnIn(transcript="One more point."))


async def test_a_turn_is_recorded_once(store: dict[str, Any]) -> None:
    out = await service.turn(USER, str(store["doc"]["_id"]), TurnIn(transcript="I think it helps families."))
    assert out.lines[1].speaker == STUDENT and out.student_turns == 1


async def test_other_students_discussion_is_not_found(store: dict[str, Any]) -> None:
    with pytest.raises(NotFoundError):
        await service.turn({"_id": ObjectId()}, str(store["doc"]["_id"]), TurnIn(transcript="Hi"))
    with pytest.raises(NotFoundError):
        await service.get({"_id": ObjectId()}, str(store["doc"]["_id"]))


async def test_finish_needs_the_student_to_speak(store: dict[str, Any]) -> None:
    with pytest.raises(ValidationAppError):
        await service.finish(USER, str(store["doc"]["_id"]))


def test_offline_scoring_rewards_opening_listening_and_concluding() -> None:
    lines = [
        {"speaker": MODERATOR, "text": "Begin."},
        {"speaker": STUDENT, "text": "If I may start: remote work saves time because there is no commute."},
        {"speaker": "meera", "text": "Not for everyone."},
        {"speaker": STUDENT, "text": "That's a fair point, Meera, I agree. To sum up, a hybrid model works best."},
    ]
    result = evaluation.offline(lines)
    scores = {c.name: c.score for c in result.criteria}
    assert len(result.criteria) == len(evaluation.CRITERIA)
    assert scores["Conclusion"] == 80 and scores["Initiative and leadership"] >= 60
    assert scores["Listening and building on others"] > 30
    silent = evaluation.offline([lines[0], lines[2], {"speaker": STUDENT, "text": "ok"}])
    assert silent.overall_score < result.overall_score


async def test_incomplete_ai_evaluation_falls_back(monkeypatch: pytest.MonkeyPatch) -> None:
    async def partial(*_: Any, **__: Any) -> GDEvaluation:
        return GDEvaluation(overall_score=999, criteria=[GDCriterion(name="Conclusion", score=90, comment="ok")],
                            summary="s", strengths=[], improvements=[])

    monkeypatch.setattr(evaluation.ai, "structured", partial)
    result = await evaluation.evaluate("t", [{"speaker": STUDENT, "text": "Hello everyone."}])
    assert len(result.criteria) == len(evaluation.CRITERIA) and result.overall_score <= 100
