"""Upload and serve question media.

The file type is decided from the bytes (magic numbers), never from the name
or the client's content type, and only audio and images are accepted - so an
uploaded file can never be served back as HTML or script.
"""

import secrets
from typing import Any

from app.core.errors import NotFoundError, ValidationAppError
from app.modules.media import repository

MAX_AUDIO_BYTES = 10 * 1024 * 1024
MAX_IMAGE_BYTES = 5 * 1024 * 1024


def sniff(data: bytes) -> tuple[str, str] | None:
    """(content type, kind) for the formats we accept, else None."""
    head = data[:16]
    if head.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png", "image"
    if head.startswith(b"\xff\xd8\xff"):
        return "image/jpeg", "image"
    if head[:4] == b"RIFF" and head[8:12] == b"WEBP":
        return "image/webp", "image"
    if head[:4] == b"RIFF" and head[8:12] == b"WAVE":
        return "audio/wav", "audio"
    if head.startswith(b"ID3") or (len(head) > 1 and head[0] == 0xFF and head[1] & 0xE0 == 0xE0):
        return "audio/mpeg", "audio"
    if head.startswith(b"OggS"):
        return "audio/ogg", "audio"
    if head.startswith(b"\x1a\x45\xdf\xa3"):
        return "audio/webm", "audio"
    if head[4:8] == b"ftyp":
        return "audio/mp4", "audio"
    return None


async def upload(data: bytes, filename: str, owner: Any) -> tuple[str, str]:
    """Store a file; returns (token, kind)."""
    if not data:
        raise ValidationAppError("The file is empty.")
    detected = sniff(data)
    if detected is None:
        raise ValidationAppError("Only MP3, WAV, OGG, WebM or M4A audio and PNG, JPEG or WebP images are accepted.")
    content_type, kind = detected
    if kind == "audio":  # listening is text, read aloud by the server; no audio is kept
        raise ValidationAppError("Audio files are not kept. Type what the student hears; the app reads it aloud.")
    limit = MAX_AUDIO_BYTES if kind == "audio" else MAX_IMAGE_BYTES
    if len(data) > limit:
        raise ValidationAppError(f"{kind.title()} files can be at most {limit // (1024 * 1024)} MB.")
    token = secrets.token_urlsafe(18)
    safe_name = "".join(ch for ch in filename if ch.isalnum() or ch in "._- ")[:120] or kind
    await repository.store(data, token=token, filename=safe_name, content_type=content_type, kind=kind, owner=owner)
    return token, kind


async def download(token: str) -> tuple[bytes, str]:
    meta = await repository.find(token)
    if meta is None:
        raise NotFoundError("File not found.")
    data = await repository.read(meta["_id"])
    if data is None:
        raise NotFoundError("File not found.")
    return data, meta["metadata"]["content_type"]


async def kinds_of(tokens: list[str]) -> dict[str, str]:
    """token -> kind for tokens that exist."""
    out: dict[str, str] = {}
    for token in tokens:
        meta = await repository.find(token)
        if meta is not None:
            out[token] = meta["metadata"]["kind"]
    return out
