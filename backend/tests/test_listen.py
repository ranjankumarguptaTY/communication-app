"""Listening questions read aloud by the server: signed links, the endpoint, and the Piper voice."""

import asyncio
from datetime import UTC, datetime, timedelta

import httpx
import jwt
import pytest

from app.core.config import get_settings
from app.core.security import create_access_token, create_listen_token, decode_listen_token
from app.modules.speech import router as speech_router
from app.modules.speech import tts
from app.modules.speech.service import SpeechUnavailableError

QID = "65a1b2c3d4e5f6a7b8c9d0e1"


def test_listen_link_round_trip_and_rejections() -> None:
    assert decode_listen_token(create_listen_token(QID)) == QID
    access, _ = create_access_token(QID, "learner")
    assert decode_listen_token(access) is None  # a sign-in token is not an audio link
    s = get_settings()
    old = jwt.encode({"sub": QID, "type": "listen", "exp": datetime.now(UTC) - timedelta(minutes=1)}, s.jwt_secret, algorithm=s.jwt_algorithm)
    assert decode_listen_token(old) is None
    assert decode_listen_token("not-a-token") is None
    assert "Please" not in create_listen_token(QID)  # the link never carries the text


def _get(path: str) -> httpx.Response:
    from app.main import app

    async def call() -> httpx.Response:
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
            return await client.get(path)

    return asyncio.run(call())


def test_endpoint_reads_the_question_aloud(monkeypatch: pytest.MonkeyPatch) -> None:
    spoken: list[str] = []

    async def script(question_id: str) -> str:
        assert question_id == QID
        return "The train leaves at nine."

    async def speak(text: str) -> bytes:
        spoken.append(text)
        return b"ID3-mp3"

    monkeypatch.setattr(speech_router.questions_service, "listen_script", script)
    monkeypatch.setattr(speech_router.tts, "speak", speak)
    prefix = get_settings().api_prefix
    response = _get(f"{prefix}/speech/listen/{create_listen_token(QID)}")
    assert response.status_code == 200 and response.headers["content-type"] == "audio/mpeg"
    assert response.content == b"ID3-mp3" and spoken == ["The train leaves at nine."]
    assert _get(f"{prefix}/speech/listen/expired-or-forged").status_code == 404


def test_nothing_to_say_is_refused() -> None:
    with pytest.raises(SpeechUnavailableError):
        asyncio.run(tts.speak("   "))


@pytest.mark.skipif(not tts.voice_path().is_file(), reason="Piper voice not downloaded (scripts/get_tts_voice.ps1)")
def test_piper_speaks_mp3_and_caches_it() -> None:
    audio = asyncio.run(tts.speak("Please close the door."))
    assert len(audio) > 2000 and (audio[:3] == b"ID3" or audio[0] == 0xFF)  # an MP3 stream
    assert asyncio.run(tts.speak("Please  close the door.")) is audio  # same words: from the cache
