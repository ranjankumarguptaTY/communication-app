"""Dictionary schemas."""

from pydantic import BaseModel


class SenseOut(BaseModel):
    definition: str
    example: str | None = None


class MeaningOut(BaseModel):
    part_of_speech: str
    senses: list[SenseOut]
    synonyms: list[str] = []
    antonyms: list[str] = []


class DictionaryEntryOut(BaseModel):
    word: str
    phonetic: str | None = None
    audio_url: str | None = None
    meanings: list[MeaningOut]
