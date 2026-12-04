"""Read any agent reply: find a score and whatever feedback it carries, whatever the shape.

TF's agents are built elsewhere and their reply shapes differ (and are not all
documented). The strict parsers in `agent_platform` and `rubric_agent` read the
shapes we know; this reads the rest. It walks the whole reply - nested objects,
JSON inside text fields, code fences - and takes:
- the score: a band (0-9) under a name with "band", else a score with its
  maximum, else a lone score read as a band (<= 9) or a percent (<= 100);
- feedback, strengths and improvements from fields named like them.
Nothing is invented: no score found means None, so scoring falls back.
"""

import json
import re
from collections.abc import Iterator
from typing import Any

from app.ai.schemas import AIScore

BAND_MAX = 9.0
MAX_DEPTH = 8

_BAND_KEYS = ("overall_band", "current_band", "band_score", "overall", "band")
_SCORE_KEYS = ("overall_score", "total_score", "final_score", "score", "marks_scored", "marks")
_MAX_KEYS = ("max_score", "max_marks", "maxscore", "maxmarks", "total_marks", "out_of", "max")
_FEEDBACK_KEYS = ("examiner_feedback", "feedback", "summary", "overall_feedback", "comment", "comments", "remarks")
_STRENGTH_KEYS = ("strengths", "strength", "positives", "what_went_well")
_IMPROVE_KEYS = ("areas_for_improvement", "improvements", "recommendations", "suggestions", "weaknesses", "next_steps")


def _json_in(text: str) -> Any:
    match = re.search(r"[\{\[].*[\}\]]", text, re.S)
    if not match:
        return None
    try:
        return json.loads(match.group(0))
    except ValueError:
        return None


def _nodes(value: Any, depth: int = 0) -> Iterator[dict[str, Any]]:
    """Every object in the reply, outermost first, including JSON written inside strings."""
    if depth > MAX_DEPTH:
        return
    if isinstance(value, str) and ("{" in value or "[" in value):
        value = _json_in(value)
    if isinstance(value, dict):
        yield value
        for child in value.values():
            yield from _nodes(child, depth + 1)
    elif isinstance(value, list):
        for child in value:
            yield from _nodes(child, depth + 1)


def _num(value: Any) -> float | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, int | float):
        return float(value)
    if isinstance(value, str):
        match = re.fullmatch(r"\s*(-?\d+(?:\.\d+)?)\s*(?:/\s*\d+(?:\.\d+)?)?\s*%?\s*", value)
        return float(match.group(1)) if match else None
    return None


def _first(nodes: list[dict[str, Any]], keys: tuple[str, ...]) -> tuple[float, dict[str, Any]] | None:
    for key in keys:
        for node in nodes:
            for name, value in node.items():
                if str(name).lower() == key:
                    number = _num(value)
                    if number is not None:
                        return number, node
    return None


def find_percent(reply: Any) -> int | None:
    """The reply's score as a percent (0-100), or None when it has none."""
    nodes = list(_nodes(reply))
    band = _first(nodes, _BAND_KEYS)
    if band is not None and 0 <= band[0] <= BAND_MAX:
        return round(band[0] / BAND_MAX * 100)
    score = _first(nodes, _SCORE_KEYS)
    if score is None:
        return None
    value, node = score
    top = _first([node], _MAX_KEYS) or _first(nodes, _MAX_KEYS)
    if top is not None and top[0] > 0:
        return round(max(0.0, min(1.0, value / top[0])) * 100)
    if 0 <= value <= BAND_MAX:
        return round(value / BAND_MAX * 100)
    if 0 <= value <= 100:
        return round(value)
    return None


def _texts(nodes: list[dict[str, Any]], keys: tuple[str, ...], limit: int = 3) -> list[str]:
    for key in keys:
        for node in nodes:
            for name, value in node.items():
                if str(name).lower() != key:
                    continue
                items = value if isinstance(value, list) else [value] if isinstance(value, str) else []
                out = [str(v).strip()[:300] for v in items if isinstance(v, str | int | float) and str(v).strip()]
                if out:
                    return out[:limit]
    return []


def read(reply: Any) -> AIScore | None:
    """Score and feedback from any reply shape; None when no score is in it."""
    percent = find_percent(reply)
    if percent is None:
        return None
    nodes = list(_nodes(reply))
    summary = " ".join(_texts(nodes, _FEEDBACK_KEYS, limit=1))
    return AIScore(
        overall=max(0, min(100, percent)),
        dimensions=[],
        summary=summary[:2000],
        strengths=_texts(nodes, _STRENGTH_KEYS),
        improvements=_texts(nodes, _IMPROVE_KEYS),
        corrected_version="",
    )


def fill(strict: AIScore | None, reply: Any) -> AIScore | None:
    """The strict parser's result, with any feedback it missed taken from the reply; or `read` when it found nothing."""
    if strict is None:
        return read(reply)
    if strict.summary and strict.strengths and strict.improvements:
        return strict
    loose = read(reply)
    if loose is None:
        return strict
    return strict.model_copy(update={
        "summary": strict.summary or loose.summary,
        "strengths": strict.strengths or loose.strengths,
        "improvements": strict.improvements or loose.improvements,
    })
