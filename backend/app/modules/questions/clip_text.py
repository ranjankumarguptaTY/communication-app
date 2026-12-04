"""What the student heard: the text of a listening question's clip, for the scorers.

A listening question (AUDIO_PROMPT_TYPES) plays a clip the student answers. The
scorer must know what the clip says, or it cannot tell if the answer is right.
A typed `resource.audio_script` says it; a question with only an uploaded
recording does not. As TF does (ExecutionServiceImpl.evaluateAudio), the
recording is turned into text by speech-to-text - once: the text is kept on
the question as `clip_text` with the clip it came from, so a new clip is
transcribed again. Students never see it (`view.to_view` is an allow-list).
Any failure gives "" and scoring goes on without it.
"""

import logging
from typing import Any

from bson import ObjectId

from app.core.errors import AppError
from app.domain.questions import AUDIO_PROMPT_TYPES
from app.modules.media import service as media_service
from app.modules.questions import repository
from app.modules.speech import service as speech

logger = logging.getLogger("rhetora.questions")


def _cached(doc: dict[str, Any] | None, audio_id: str) -> str | None:
    clip = (doc or {}).get("clip_text") or {}
    return str(clip.get("text", "")) if clip.get("audio_id") == audio_id else None


async def heard(q: dict[str, Any]) -> str:
    """The clip's words: the typed script, else the recording's text (transcribed once)."""
    resource = q.get("resource") or {}
    if resource.get("audio_script"):
        return str(resource["audio_script"])
    audio_id = resource.get("audio_id")
    if not audio_id or q.get("type") not in AUDIO_PROMPT_TYPES:
        return ""
    cached = _cached(q, audio_id)
    question_id = q.get("_id") if isinstance(q.get("_id"), ObjectId) else None
    if cached is None and question_id is not None:
        cached = _cached(await repository.get(question_id), audio_id)  # a test snapshot may predate it
    if cached is not None:
        return cached
    try:
        data, _ = await media_service.download(audio_id)
        text = (await speech.transcribe(data)).text.strip()
    except AppError as exc:
        logger.warning("Could not transcribe the clip of question %s (%s)", question_id, type(exc).__name__)
        return ""
    if question_id is not None:
        await repository.set_clip_text(question_id, {"audio_id": audio_id, "text": text})
    return text
