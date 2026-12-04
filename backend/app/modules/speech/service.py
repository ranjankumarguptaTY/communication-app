"""Server-side speech to text with Whisper (faster-whisper), English only.

Rhetora is English-only, so it uses an English model (".en", e.g. base.en) with the
language pinned to "en": no language detection, fewer odd words, faster than the
multilingual models TF's service runs. The audio is read in memory, transcribed
and dropped - it is never stored. The model loads once, on first use.
"""

import asyncio
import io
import logging
import threading
from typing import Any

from app.core.config import get_settings
from app.core.errors import AppError, ValidationAppError
from app.modules.media.service import sniff
from app.modules.speech.schemas import TranscriptOut

logger = logging.getLogger("rhetora.speech")

MAX_AUDIO_BYTES = 10 * 1024 * 1024  # about 10 minutes of browser (Opus) audio
MIN_AUDIO_BYTES = 1024


class SpeechUnavailableError(AppError):
    status_code = 503
    code = "speech_unavailable"


_model: Any = None
_lock = threading.Lock()


def _load() -> Any:
    global _model
    with _lock:
        if _model is None:
            from faster_whisper import WhisperModel  # heavy import, only when used

            s = get_settings()
            _model = WhisperModel(s.whisper_model, device=s.whisper_device, compute_type=s.whisper_compute_type)
            logger.info("Whisper model %s loaded", s.whisper_model)
        return _model


def _transcribe(data: bytes) -> str:
    segments, _ = _load().transcribe(
        io.BytesIO(data),
        language="en",
        task="transcribe",
        beam_size=1,
        vad_filter=True,  # skip silence so pauses do not turn into made-up words
        condition_on_previous_text=False,
    )
    return " ".join(segment.text.strip() for segment in segments).strip()


def is_audio(data: bytes) -> bool:
    """Judged by the bytes, never by the declared content type."""
    sniffed = sniff(data)
    return sniffed is not None and sniffed[1] == "audio"


async def transcribe(data: bytes) -> TranscriptOut:
    if not get_settings().whisper_enabled:
        raise SpeechUnavailableError("Speech to text is switched off.")
    if len(data) > MAX_AUDIO_BYTES:
        raise ValidationAppError("The recording is too long.")
    if len(data) < MIN_AUDIO_BYTES:
        raise ValidationAppError("The recording is empty.")
    if not is_audio(data):
        raise ValidationAppError("Upload a WebM, Ogg, MP4, MP3 or WAV recording.")
    try:
        text = await asyncio.to_thread(_transcribe, data)
    except ImportError as exc:
        raise SpeechUnavailableError("Speech to text is not installed on the server.") from exc
    except Exception as exc:  # noqa: BLE001 - a bad recording must not crash the request
        logger.warning("Whisper could not transcribe a recording (%s)", type(exc).__name__)
        raise ValidationAppError("We could not read that recording. Please record again.") from exc
    return TranscriptOut(text=text[:20000], engine="whisper")
