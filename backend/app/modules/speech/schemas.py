"""Speech-to-text schemas."""

from pydantic import BaseModel


class TranscriptOut(BaseModel):
    text: str
    engine: str  # "whisper"
