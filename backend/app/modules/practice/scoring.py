"""Pure scoring functions for every exercise kind (no I/O except the AI call)."""

from dataclasses import dataclass, field
from difflib import SequenceMatcher
from typing import Any

from app.ai import client as ai
from app.ai.heuristics import score_open_response, words
from app.ai.prompts import SCORER_SYSTEM, scoring_prompt
from app.ai.schemas import AIScore
from app.core.errors import ValidationAppError
from app.domain.catalog import ModuleDef

IDEAL_WPM = (100, 170)


@dataclass(slots=True)
class ScoreResult:
    score: int
    dimensions: dict[str, int]
    feedback: dict[str, Any] = field(default_factory=dict)


def clamp(value: float) -> int:
    return max(0, min(100, round(value)))


def _pace_score(wpm: float) -> float:
    low, high = IDEAL_WPM
    if low <= wpm <= high:
        return 100.0
    gap = low - wpm if wpm < low else wpm - high
    return max(0.0, 100.0 - gap * 1.5)


def score_speech(module: ModuleDef, target: str, transcript: str, duration: float | None) -> ScoreResult:
    expected, spoken = words(target), words(transcript)
    if not expected:
        raise ValidationAppError("Exercise has no target text.")
    matcher = SequenceMatcher(a=expected, b=spoken, autojunk=False)
    matched_idx: set[int] = set()
    for block in matcher.get_matching_blocks():
        matched_idx.update(range(block.a, block.a + block.size))
    spoken_matched = sum(block.size for block in matcher.get_matching_blocks())

    completeness = len(matched_idx) / len(expected)
    pronunciation = matcher.ratio() * 100
    wpm = round(len(spoken) / (duration / 60), 1) if duration and duration > 0.5 else None
    pace = _pace_score(wpm) if wpm is not None else completeness * 100
    fluency = completeness * 50 + pace * 0.5

    dims = {"pronunciation": clamp(pronunciation), "fluency": clamp(fluency), "attention": clamp(completeness * 100)}
    score = clamp(pronunciation * 0.6 + fluency * 0.4)
    return ScoreResult(
        score=score,
        dimensions={d: dims[d] for d in module.dimensions},
        feedback={
            "word_results": [
                {"word": word, "status": "matched" if i in matched_idx else "missed"}
                for i, word in enumerate(expected)
            ],
            "missed_words": [w for i, w in enumerate(expected) if i not in matched_idx],
            "extra_word_count": max(0, len(spoken) - spoken_matched),
            "words_per_minute": wpm,
            "transcript": transcript,
        },
    )


def score_mcq(module: ModuleDef, questions: list[dict[str, Any]], answers: dict[str, int]) -> ScoreResult:
    results = []
    correct = 0
    for question in questions:
        selected = answers.get(question["id"])
        is_correct = selected == question["answer_index"]
        correct += int(is_correct)
        results.append(
            {
                "id": question["id"],
                "selected": selected,
                "answer_index": question["answer_index"],
                "correct": is_correct,
                "explanation": question["explanation"],
            }
        )
    score = clamp(correct / len(questions) * 100) if questions else 0
    return ScoreResult(
        score=score,
        dimensions={d.value: score for d in module.dimensions},
        feedback={"results": results, "correct": correct, "total": len(questions)},
    )


def score_ordering(module: ModuleDef, answer: str, arrangement: list[str]) -> ScoreResult:
    expected = words(answer)
    given = words(" ".join(arrangement))
    exact = expected == given
    ratio = SequenceMatcher(a=expected, b=given, autojunk=False).ratio()
    score = 100 if exact else clamp(ratio * 80)
    return ScoreResult(
        score=score,
        dimensions={d.value: score for d in module.dimensions},
        feedback={"exact": exact, "correct_sentence": answer, "your_sentence": " ".join(arrangement)},
    )


def _from_ai(module: ModuleDef, result: AIScore, scored_by: str) -> ScoreResult:
    wanted = {d.value for d in module.dimensions}
    dims = {d.name: clamp(d.score) for d in result.dimensions if d.name in wanted}
    for missing in wanted - dims.keys():
        dims[missing] = clamp(result.overall)
    return ScoreResult(
        score=clamp(result.overall),
        dimensions=dims,
        feedback={
            "summary": result.summary,
            "strengths": result.strengths[:3],
            "improvements": result.improvements[:3],
            "corrected_version": result.corrected_version,
            "dimension_reasons": {d.name: d.reason for d in result.dimensions if d.name in wanted},
            "scored_by": scored_by,
        },
    )


async def score_open(module: ModuleDef, data: dict[str, Any], response: str) -> ScoreResult:
    dims = [d.value for d in module.dimensions]
    task = data.get("prompt") or f"Retell the story '{data.get('title', '')}'."
    if module.key == "email_writing":
        task = f"Scenario: {data['scenario']}\n{data['prompt']}"
    reference = data.get("story", "")
    result = await ai.structured(
        SCORER_SYSTEM, scoring_prompt(module.key, task, reference, response, dims), AIScore
    )
    if result is not None:
        return _from_ai(module, result, "ai")
    return _from_ai(module, score_open_response(module.key, response, dims, reference), "offline")
