"""Deterministic scoring used when the AI provider is unavailable.

These are deliberately simple, explainable signals — enough to keep practice usable
offline. Production scoring should run with the AI provider configured.
"""

import re

from app.ai.schemas import AIScore, DimensionScore, InterviewAnswerScore

WORD_RE = re.compile(r"[A-Za-z']+")
SENTENCE_RE = re.compile(r"[.!?]+")

CONNECTIVES = {
    "however", "therefore", "moreover", "furthermore", "because", "although", "firstly",
    "secondly", "finally", "consequently", "additionally", "meanwhile", "overall", "instead",
    "for example", "in conclusion", "on the other hand",
}
FILLERS = {"um", "uh", "er", "erm", "like", "basically", "actually", "literally"}
EMAIL_GREETINGS = ("dear", "hello", "hi", "good morning", "good afternoon")
EMAIL_SIGNOFFS = ("regards", "sincerely", "thank you", "thanks", "best", "cheers")

HEURISTIC_NOTE = "Scored by the offline scorer (AI scoring is not configured)."


def words(text: str) -> list[str]:
    return [w.lower() for w in WORD_RE.findall(text)]


def _clamp(value: float) -> int:
    return max(0, min(100, round(value)))


def _length_score(count: int, target: int) -> float:
    return min(1.0, count / target) * 100 if target else 100.0


def _lexical_score(tokens: list[str]) -> float:
    if not tokens:
        return 0.0
    unique_ratio = len(set(tokens)) / len(tokens)
    long_words = sum(1 for t in tokens if len(t) >= 7) / len(tokens)
    return min(100.0, unique_ratio * 110 + long_words * 120)


def _grammar_signals(text: str) -> float:
    sentences = [s.strip() for s in SENTENCE_RE.split(text) if s.strip()]
    if not sentences:
        return 40.0
    capitalised = sum(1 for s in sentences if s[0].isupper()) / len(sentences)
    lengths = [len(words(s)) for s in sentences]
    avg_len = sum(lengths) / len(lengths)
    length_ok = 1.0 if 8 <= avg_len <= 25 else 0.7
    return 55 + 25 * capitalised + 20 * length_ok - 20 * (1 - length_ok)


def _connective_score(text: str) -> float:
    lowered = text.lower()
    hits = sum(1 for c in CONNECTIVES if c in lowered)
    return min(100.0, 45 + hits * 12)


def score_open_response(module: str, response: str, dims: list[str], reference: str = "") -> AIScore:
    tokens = words(response)
    count = len(tokens)
    target = {"just_a_minute": 110, "story_retelling": 90, "essay_writing": 250, "email_writing": 120}
    length = _length_score(count, target.get(module, 100))
    lexical = _lexical_score(tokens)
    filler_ratio = sum(1 for t in tokens if t in FILLERS) / count if count else 1
    fluency = length * 0.7 + (100 - min(100, filler_ratio * 400)) * 0.3

    coverage = 0.0
    if reference:
        ref_keywords = {w for w in words(reference) if len(w) >= 5}
        coverage = len(ref_keywords & set(tokens)) / len(ref_keywords) * 100 if ref_keywords else 0

    writing = (_connective_score(response) + _grammar_signals(response)) / 2
    if module == "email_writing":
        lowered = response.lower()
        has_greeting = lowered.strip().startswith(EMAIL_GREETINGS)
        has_signoff = any(s in lowered[-120:] for s in EMAIL_SIGNOFFS)
        writing = writing * 0.6 + (40 if has_greeting else 0) + (40 if has_signoff else 0) * 0.5

    raw = {
        "fluency": fluency,
        "vocabulary": lexical,
        "grammar": _grammar_signals(response) if module.endswith("writing") else 60 + lexical * 0.3,
        "thoroughness": length * 0.6 + (coverage if reference else _connective_score(response)) * 0.4,
        "comprehension": coverage * 1.4 if reference else length,
        "writing": writing,
    }
    if count < 8:
        raw = {key: value * 0.25 for key, value in raw.items()}

    dimension_scores = [
        DimensionScore(name=d, score=_clamp(raw.get(d, 50)), reason=HEURISTIC_NOTE)  # type: ignore[arg-type]
        for d in dims
    ]
    overall = _clamp(sum(d.score for d in dimension_scores) / max(1, len(dimension_scores)))
    improvements = []
    if count < target.get(module, 100):
        improvements.append(f"Develop your answer further — aim for about {target.get(module, 100)} words.")
    if filler_ratio > 0.05:
        improvements.append("Reduce filler words such as 'um', 'like' and 'basically'.")
    if _connective_score(response) < 60:
        improvements.append("Link ideas with connectives such as 'however', 'therefore', 'for example'.")
    return AIScore(
        overall=overall,
        dimensions=dimension_scores,
        summary=f"{HEURISTIC_NOTE} {count} words analysed.",
        strengths=["You completed the task."] if count >= 8 else [],
        improvements=improvements[:3],
        corrected_version="",
    )


def score_interview_answer(answer: str) -> InterviewAnswerScore:
    tokens = words(answer)
    length = _length_score(len(tokens), 120)
    structure = _connective_score(answer)
    has_example = any(k in answer.lower() for k in ("for example", "for instance", "when i", "i led", "i built"))
    score = _clamp(length * 0.5 + structure * 0.3 + (20 if has_example else 0))
    return InterviewAnswerScore(
        score=score,
        feedback=f"{HEURISTIC_NOTE} Answer length {len(tokens)} words.",
        strengths=["Gave a concrete example."] if has_example else [],
        improvements=[] if has_example else ["Use a specific example (Situation, Task, Action, Result)."],
    )
