"""Scoring the student in a group discussion: AI assessor, or an offline fallback."""

import re
from typing import Any

from app.ai import client as ai
from app.ai.heuristics import HEURISTIC_NOTE, words
from app.ai.prompts import GD_EVALUATOR_SYSTEM, gd_evaluation_prompt
from app.ai.schemas import GDCriterion, GDEvaluation
from app.modules.discussions.topics import MODERATOR, PARTICIPANTS, STUDENT

CRITERIA = [
    "Content and relevance",
    "Communication and clarity",
    "Initiative and leadership",
    "Listening and building on others",
    "Teamwork and politeness",
    "Conclusion",
]

_CONNECTIVES = ("because", "however", "for example", "for instance", "therefore", "firstly", "secondly", "on the other hand", "also", "so ")
_LISTENING = ("agree", "point", "as you said", "building on", "adding to", "you mentioned", "i understand", "fair point")
_POLITE = ("please", "thank", "i agree", "with respect", "may i", "sorry", "if i may", "good point")
_CONCLUDE = ("conclude", "conclusion", "to sum up", "summing up", "overall", "in short", "finally", "we can agree")


def speaker_name(key: str) -> str:
    if key == STUDENT:
        return "Student (you)"
    if key == MODERATOR:
        return "Moderator"
    return PARTICIPANTS[key][0] if key in PARTICIPANTS else key


def transcript_text(lines: list[dict[str, Any]], last: int | None = None) -> str:
    chosen = lines[-last:] if last else lines
    return "\n".join(f"{speaker_name(l['speaker'])} [{l['speaker']}]: {l['text']}" for l in chosen)


def _hits(text: str, phrases: tuple[str, ...]) -> int:
    return sum(text.count(p) for p in phrases)


def _clamp(value: float) -> int:
    return max(0, min(100, round(value)))


def offline(lines: list[dict[str, Any]]) -> GDEvaluation:
    """A rough, explainable score from what the student said."""
    mine = [l["text"] for l in lines if l["speaker"] == STUDENT]
    text = " ".join(mine).lower()
    count = len(words(text))
    names = sum(text.count(name.lower()) for name, _, _ in PARTICIPANTS.values())
    spoke_first = len(lines) > 1 and lines[1]["speaker"] == STUDENT
    concluded = bool(mine) and _hits(mine[-1].lower(), _CONCLUDE) > 0
    scores = [
        _clamp(min(count, 300) / 3),
        _clamp(40 + _hits(text, _CONNECTIVES) * 10),
        _clamp((45 if spoke_first else 20) + len(mine) * 8),
        _clamp(30 + (_hits(text, _LISTENING) + names) * 12),
        _clamp(40 + _hits(text, _POLITE) * 12),
        80 if concluded else 30,
    ]
    comments = [
        f"You spoke {len(mine)} time(s), about {count} words in all.",
        "Linking words (because, however, for example) make your points easier to follow.",
        "You opened the discussion." if spoke_first else "Try to open the discussion or bring it back on track.",
        "Refer to others by name and build on their points.",
        "Polite phrases help: 'If I may add...', 'That's a fair point, but...'.",
        "You summed up the discussion." if concluded else "Offer a short summary near the end: 'To sum up...'.",
    ]
    criteria = [GDCriterion(name=n, score=s, comment=c) for n, s, c in zip(CRITERIA, scores, comments, strict=True)]
    best = sorted(criteria, key=lambda c: c.score, reverse=True)
    return GDEvaluation(
        overall_score=_clamp(sum(scores) / len(scores)),
        criteria=criteria,
        summary=f"{HEURISTIC_NOTE} Scores come from how much you spoke, linking and polite phrases, and whether you opened and concluded.",
        strengths=[f"{c.name}: {c.comment}" for c in best[:2] if c.score >= 60],
        improvements=[c.comment for c in best[-3:] if c.score < 60],
    )


def _sentences(items: list[str], limit: int) -> list[str]:
    return [re.sub(r"\s+", " ", i).strip()[:200] for i in items if i.strip()][:limit]


async def evaluate(topic: str, lines: list[dict[str, Any]]) -> GDEvaluation:
    result = await ai.structured(
        GD_EVALUATOR_SYSTEM, gd_evaluation_prompt(topic, transcript_text(lines), CRITERIA), GDEvaluation, max_tokens=2500
    )
    if result is None:
        return offline(lines)
    by_name = {c.name.strip().lower(): c for c in result.criteria}
    criteria = [
        GDCriterion(name=n, score=_clamp(c.score), comment=c.comment.strip()[:300])
        for n in CRITERIA
        if (c := by_name.get(n.lower())) is not None
    ]
    if len(criteria) < len(CRITERIA):
        return offline(lines)
    return GDEvaluation(
        overall_score=_clamp(result.overall_score),
        criteria=criteria,
        summary=result.summary.strip()[:800],
        strengths=_sentences(result.strengths, 3),
        improvements=_sentences(result.improvements, 3),
    )
