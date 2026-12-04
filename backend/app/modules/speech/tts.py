"""Text to speech for listening questions: Piper (offline neural voice) to MP3.

Listening questions keep only text (`resource.audio_script`); there is no audio
storage. When a student plays the clip, the server speaks the text with Piper
and sends MP3 - the text itself never reaches the browser. Nothing is written
to disk or the database; recent clips stay in a small in-memory cache so
replays and other students are instant.

The voice model is downloaded once (see `scripts/get_tts_voice.ps1`); its path
is `TTS_VOICE` (default `models/piper/en_US-lessac-medium.onnx`, under backend/).
"""

import asyncio
import hashlib
import io
import logging
import threading
import wave
from collections import OrderedDict
from functools import lru_cache
from pathlib import Path
from typing import Any

from app.core.config import get_settings
from app.modules.speech.service import SpeechUnavailableError

logger = logging.getLogger("rhetora.speech")

BACKEND_DIR = Path(__file__).resolve().parents[3]
MAX_CHARS = 5000  # the longest script a question can hold
CACHE_SIZE = 64  # clips kept in memory (about 100 KB a minute of speech)
MP3_BITRATE = 48_000

_cache: OrderedDict[str, bytes] = OrderedDict()
_cache_lock = threading.Lock()
_voice_lock = threading.Lock()  # one synthesis at a time on the shared voice


def voice_path() -> Path:
    path = Path(get_settings().tts_voice)
    return path if path.is_absolute() else BACKEND_DIR / path


@lru_cache(maxsize=1)
def _voice() -> Any:
    from piper_tts import PiperVoice  # heavy; loaded on first use

    path = voice_path()
    if not path.is_file():
        raise FileNotFoundError(path)
    logger.info("Loading text-to-speech voice %s", path.name)
    return PiperVoice.load(str(path))


def _pcm(text: str) -> tuple[bytes, int]:
    """Piper -> 16-bit mono PCM and its sample rate."""
    buf = io.BytesIO()
    with _voice_lock, wave.open(buf, "wb") as wav:
        _voice().synthesize_wav(text, wav)
    buf.seek(0)
    with wave.open(buf) as wav:
        return wav.readframes(wav.getnframes()), wav.getframerate()


def _mp3(pcm: bytes, rate: int) -> bytes:
    import av
    import numpy as np

    samples = np.frombuffer(pcm, dtype=np.int16).reshape(1, -1)
    out = io.BytesIO()
    with av.open(out, "w", format="mp3") as container:
        stream = container.add_stream("libmp3lame", rate=rate)
        stream.layout = "mono"
        stream.bit_rate = MP3_BITRATE
        frame = av.AudioFrame.from_ndarray(samples, format="s16", layout="mono")
        frame.sample_rate = rate
        for packet in stream.encode(frame):
            container.mux(packet)
        for packet in stream.encode(None):
            container.mux(packet)
    return out.getvalue()


def _synthesize(text: str) -> bytes:
    pcm, rate = _pcm(text)
    return _mp3(pcm, rate)


def _key(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


async def speak(text: str) -> bytes:
    """MP3 of `text` read aloud. Raises SpeechUnavailableError when the voice is missing or off."""
    text = " ".join(text.split())[:MAX_CHARS]
    if not text:
        raise SpeechUnavailableError("There is nothing to read aloud.")
    if not get_settings().tts_enabled:
        raise SpeechUnavailableError("Listening audio is switched off.")
    key = _key(text)
    with _cache_lock:
        if key in _cache:
            _cache.move_to_end(key)
            return _cache[key]
    try:
        audio = await asyncio.to_thread(_synthesize, text)
    except (ImportError, FileNotFoundError) as exc:
        logger.warning("Text to speech is not set up (%s)", type(exc).__name__)
        raise SpeechUnavailableError("Listening audio is not set up on the server.") from exc
    with _cache_lock:
        _cache[key] = audio
        while len(_cache) > CACHE_SIZE:
            _cache.popitem(last=False)
    return audio
