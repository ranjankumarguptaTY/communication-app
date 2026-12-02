"""Dictionary lookup proxied from the free dictionaryapi.dev service.

Only the word the learner typed is sent upstream — never user identity or any header
that could identify them.
"""

import re
from typing import Any

import httpx

from app.core.errors import NotFoundError
from app.modules.dictionary.schemas import DictionaryEntryOut, MeaningOut, SenseOut

WORD_RE = re.compile(r"^[A-Za-z][A-Za-z'\- ]{0,40}$")
UPSTREAM = "https://api.dictionaryapi.dev/api/v2/entries/en/{word}"
_cache: dict[str, DictionaryEntryOut] = {}
CACHE_LIMIT = 500


def _parse(payload: list[dict[str, Any]], word: str) -> DictionaryEntryOut:
    first = payload[0]
    phonetics = [p for p in first.get("phonetics", []) if p.get("audio")]
    meanings = [
        MeaningOut(
            part_of_speech=meaning.get("partOfSpeech", ""),
            senses=[
                SenseOut(
                    definition=sense.get("definition", ""),
                    example=sense.get("example"),
                )
                for sense in meaning.get("definitions", [])[:4]
            ],
            synonyms=meaning.get("synonyms", [])[:8],
            antonyms=meaning.get("antonyms", [])[:8],
        )
        for meaning in first.get("meanings", [])[:5]
    ]
    return DictionaryEntryOut(
        word=first.get("word", word),
        phonetic=first.get("phonetic") or next((p.get("text", "") for p in phonetics), None),
        audio_url=next((p["audio"] for p in phonetics), None),
        meanings=meanings,
    )


async def lookup(word: str) -> DictionaryEntryOut:
    normalized = word.strip().lower()
    if not WORD_RE.match(normalized):
        raise NotFoundError("Enter a valid English word.")
    if normalized in _cache:
        return _cache[normalized]

    try:
        async with httpx.AsyncClient(timeout=8.0) as client:
            response = await client.get(UPSTREAM.format(word=normalized))
    except httpx.HTTPError as exc:
        raise NotFoundError("The dictionary is unavailable right now.") from exc

    if response.status_code != 200:
        raise NotFoundError(f"No dictionary entry found for '{normalized}'.")
    payload = response.json()
    if not isinstance(payload, list) or not payload:
        raise NotFoundError(f"No dictionary entry found for '{normalized}'.")

    entry = _parse(payload, normalized)
    if len(_cache) >= CACHE_LIMIT:
        _cache.clear()
    _cache[normalized] = entry
    return entry
