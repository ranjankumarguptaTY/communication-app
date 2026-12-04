"""Listening questions: the scorer is told what the clip says, transcribed once, never shown to students."""

import asyncio
from typing import Any

import pytest
from bson import ObjectId

from app.ai import rubric_agent as ra
from app.ai.schemas import AIScore
from app.core.errors import NotFoundError
from app.modules.questions import clip_text, evaluation
from app.modules.questions.schemas import AnswerIn
from app.modules.speech.schemas import TranscriptOut
from app.modules.questions.view import to_view

CLIP = "c" * 24


class Fake:
    def __init__(self) -> None:
        self.stored: dict[str, Any] | None = None
        self.transcribed = 0
        self.saved: list[dict[str, Any]] = []

    async def download(self, token: str) -> tuple[bytes, str]:
        if token != CLIP:
            raise NotFoundError("File not found.")
        return b"audio", "audio/mpeg"

    async def transcribe(self, data: bytes) -> TranscriptOut:
        self.transcribed += 1
        return TranscriptOut(text=" The train leaves at nine. ", engine="whisper")

    async def get(self, question_id: ObjectId) -> dict[str, Any] | None:
        return self.stored

    async def set_clip_text(self, question_id: ObjectId, clip: dict[str, Any]) -> None:
        self.saved.append(clip)
        self.stored = {"clip_text": clip}


@pytest.fixture
def fake(monkeypatch: pytest.MonkeyPatch) -> Fake:
    f = Fake()
    monkeypatch.setattr(clip_text.media_service, "download", f.download)
    monkeypatch.setattr(clip_text.speech, "transcribe", f.transcribe)
    monkeypatch.setattr(clip_text.repository, "get", f.get)
    monkeypatch.setattr(clip_text.repository, "set_clip_text", f.set_clip_text)
    return f


def _question(**resource: Any) -> dict[str, Any]:
    return {"_id": ObjectId(), "type": "LISTEN_AND_ANSWER", "question_title": "When does the train leave?",
            "question_description": "", "marks": 2, "resource": resource, "solution": {}}


def test_recording_is_transcribed_once_and_kept(fake: Fake) -> None:
    q = _question(audio_id=CLIP)
    assert asyncio.run(clip_text.heard(q)) == "The train leaves at nine."
    assert asyncio.run(clip_text.heard(q)) == "The train leaves at nine."  # read back, not transcribed again
    assert fake.transcribed == 1 and fake.saved == [{"audio_id": CLIP, "text": "The train leaves at nine."}]


def test_a_new_clip_is_transcribed_again(fake: Fake) -> None:
    fake.stored = {"clip_text": {"audio_id": "o" * 24, "text": "old clip"}}
    assert asyncio.run(clip_text.heard(_question(audio_id=CLIP))) == "The train leaves at nine."
    assert fake.transcribed == 1


def test_typed_script_wins_and_other_types_need_nothing(fake: Fake) -> None:
    assert asyncio.run(clip_text.heard(_question(audio_id=CLIP, audio_script="Gate four."))) == "Gate four."
    cue = {**_question(audio_id=CLIP), "type": "CUE_CARD"}
    assert asyncio.run(clip_text.heard(cue)) == ""
    assert fake.transcribed == 0


def test_a_missing_clip_scores_on_without_it(fake: Fake) -> None:
    assert asyncio.run(clip_text.heard(_question(audio_id="x" * 24))) == ""
    assert fake.saved == []


def test_the_scorer_gets_what_the_clip_said(fake: Fake, monkeypatch: pytest.MonkeyPatch) -> None:
    seen: dict[str, Any] = {}

    async def tf(**kw: Any) -> AIScore:
        seen.update(kw)
        return AIScore(overall=80, dimensions=[], summary="", strengths=[], improvements=[], corrected_version="")

    monkeypatch.setattr(evaluation.agent_platform, "evaluate_spoken", tf)
    result = asyncio.run(evaluation.evaluate(_question(audio_id=CLIP), AnswerIn(transcript="At nine.")))
    assert result.scored_by == "tf_agent" and seen["passage"] == "The train leaves at nine."


def test_fill_missing_word_tells_the_rubric_agent_what_was_heard(fake: Fake, monkeypatch: pytest.MonkeyPatch) -> None:
    seen: dict[str, Any] = {}

    async def rubric(**kw: Any) -> AIScore:
        seen.update(kw)
        return AIScore(overall=90, dimensions=[], summary="", strengths=[], improvements=[], corrected_version="")

    monkeypatch.setattr(ra, "evaluate", rubric)
    q = {**_question(audio_id=CLIP), "type": "FILL_MISSING_WORD", "solution": {"reference_text": "nine"}}
    asyncio.run(evaluation.evaluate(q, AnswerIn(transcript="nine")))
    assert "What the student heard:\nThe train leaves at nine." in seen["statement"]


def test_students_never_see_the_clip_text() -> None:
    q = {**_question(audio_id=CLIP), "clip_text": {"audio_id": CLIP, "text": "The train leaves at nine."},
         "applications": ["placement"], "difficulty_level": "easy", "component": "listening", "module": "listening"}
    view = to_view(q)
    assert "train leaves" not in view.model_dump_json()
