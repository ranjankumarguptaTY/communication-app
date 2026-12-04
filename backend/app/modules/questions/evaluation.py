"""Score one answer against one stored question.

Rule-scored types give partial marks for multi-part questions: blanks and
pairs earn their share of the marks, multi-answer choices earn a share per
right pick less one per wrong pick, and jumbled sentences earn credit for the
pieces already in the right order. Single-answer choices are right or wrong.
Typed blanks compare trimmed and case-insensitive. The per-part results are
kept in `details` so the student sees which parts were right.
Written and spoken types go to TF's AI service first (the same agents TF uses),
then to Claude directly, then to the offline scorer. The five types no TF scorer
fits (email, passage recall, repeat sentence, fill missing word, error
correction) go to TF's generic rubric agent instead, told the type's marking
rules and its reference (app/ai/rubric_agent.py). Read-aloud and
repeat-sentence compare the transcript word by word; read-aloud takes TF's
passage-reading agent's mark when the service is reachable, and repeat-sentence
the rubric agent's, capped by the share of the sentence repeated.
Marks always come from the stored question.
"""

import re
from difflib import SequenceMatcher
from typing import Any

from app.ai import agent_platform, rubric_agent
from app.ai import client as ai
from app.ai.heuristics import score_open_response, words
from app.ai.prompts import SCORER_SYSTEM, scoring_prompt, type_rubric
from app.ai.schemas import AIScore
from app.core.errors import AppError
from app.domain.questions import (
    BANK_BLANK_TYPES,
    MATCH_TYPES,
    ORDER_TYPES,
    OPTION_TYPES,
    SPEECH_MATCH_TYPES,
    SPOKEN_TYPES,
    TEXT_BLANK_TYPES,
    WRITTEN_TYPES,
    QuestionType,
)
from app.modules.media import service as media_service
from app.modules.questions import clip_text
from app.modules.questions.schemas import AnswerIn, EvaluationOut

T = QuestionType
# As TF: an answer passes at 50% (ExecutionServiceImpl: PASS / ACCEPTED), a test at 40%.
CORRECT_AT = 50  # percentage counted as right (TF's pass)
PARTLY_AT = 40  # ... and as partly right

WRITTEN_DIMS = ["writing", "grammar", "vocabulary", "thoroughness"]
SPOKEN_DIMS = ["fluency", "grammar", "vocabulary", "thoroughness"]


def _norm(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "").strip()).casefold()


def _result(q: dict[str, Any], fraction: float, verdict: str, reason: str, by: str, **details: object) -> EvaluationOut:
    marks = float(q.get("marks", 1))
    return EvaluationOut(
        score=round(marks * max(0.0, min(1.0, fraction)), 2), max_score=marks,
        verdict=verdict, reason=reason, scored_by=by, details=dict(details),
    )


def is_blank(q: dict[str, Any], a: AnswerIn) -> bool:
    qtype = QuestionType(q["type"])
    if qtype in OPTION_TYPES or qtype == T.SELECT_IN_PASSAGE:
        return not a.options
    if qtype in TEXT_BLANK_TYPES:
        return not any((v or "").strip() for v in (a.blank_options or {}).values())
    if qtype == T.FILL_IN_THE_BLANKS or qtype in BANK_BLANK_TYPES:
        return not any(a.blanks_options_set or {})
    if qtype in MATCH_TYPES:
        return not a.matching
    if qtype in ORDER_TYPES:
        return not a.order
    if qtype in WRITTEN_TYPES:
        return len((a.answer or "").strip()) < 2
    return len((a.transcript or "").strip()) < 2


# ---------- rule-scored ----------


def _verdict(fraction: float) -> str:
    return "correct" if fraction >= 1 else "partly" if fraction > 0 else "wrong"


def _options(q: dict[str, Any], a: AnswerIn) -> EvaluationOut:
    correct = set(q["solution"].get("correct_options", []))
    chosen = set(a.options or [])
    if chosen == correct:
        return _result(q, 1, "correct", "Correct.", "rules", correct=True)
    if len(correct) <= 1:
        return _result(q, 0, "wrong", "That is not the right answer.", "rules", correct=False)
    # Several right answers: a share per right pick, less one per wrong pick, so
    # ticking every box earns nothing.
    hits, misses = len(chosen & correct), len(chosen - correct)
    fraction = max(0, hits - misses) / len(correct)
    reason = f"You found {hits} of {len(correct)} correct options"
    reason += f" and picked {misses} wrong one{'' if misses == 1 else 's'}." if misses else "."
    return _result(q, fraction, _verdict(fraction), reason, "rules", correct=False, found=hits, wrong_picks=misses)


def _text_blanks(q: dict[str, Any], a: AnswerIn) -> EvaluationOut:
    given = a.blank_options or {}
    parts: dict[str, bool] = {}
    for blank in q["solution"].get("blanks", []):
        accepted = {_norm(blank.get("blank_answer", ""))} | {_norm(x) for x in blank.get("alternate_answers", [])}
        parts[blank["blank_id"]] = _norm(given.get(blank["blank_id"], "")) in accepted
    return _parts(q, parts, "blank")


def _choice_blanks(q: dict[str, Any], a: AnswerIn) -> EvaluationOut:
    given = a.blanks_options_set or {}
    parts = {
        b["blank_id"]: set(given.get(b["blank_id"], [])) == set(b.get("correct_options", []))
        for b in q["solution"].get("blanks", [])
    }
    return _parts(q, parts, "blank")


def _matching(q: dict[str, Any], a: AnswerIn) -> EvaluationOut:
    given = a.matching or {}
    parts = {left: given.get(left) == right for left, right in q["solution"].get("correct_matching", {}).items()}
    return _parts(q, parts, "match")


def _parts(q: dict[str, Any], parts: dict[str, bool], noun: str) -> EvaluationOut:
    """Each blank or pair earns its share of the marks."""
    right = sum(parts.values())
    total = len(parts)
    if total and right == total:
        return _result(q, 1, "correct", "Correct.", "rules", parts=parts)
    fraction = right / total if total else 0
    wrong = [key[1:] if key.startswith("b") else key for key, ok in parts.items() if not ok]
    reason = f"{right} of {total} {noun + ('es' if noun == 'match' else 's')} right. Check {noun} {', '.join(wrong)}."
    return _result(q, fraction, _verdict(fraction), reason, "rules", parts=parts)


def _in_order(given: list[str], expected: list[str]) -> int:
    """How many pieces are already in the right order relative to each other
    (the longest common subsequence)."""
    row = [0] * (len(expected) + 1)
    for g in given:
        prev = 0
        for j, e in enumerate(expected, 1):
            prev, row[j] = row[j], prev + 1 if g == e else max(row[j], row[j - 1])
    return row[-1]


def _ordering(q: dict[str, Any], a: AnswerIn) -> EvaluationOut:
    expected = [_norm(p) for p in q["solution"].get("pieces", [])]
    given = [_norm(p) for p in a.order or []]
    if sorted(given) != sorted(expected):
        return _result(q, 0, "wrong", "Use every piece exactly once.", "rules", in_place=0)
    in_place = sum(g == e for g, e in zip(given, expected, strict=True))
    if in_place == len(expected):
        return _result(q, 1, "correct", "Correct.", "rules", in_place=in_place, in_order=in_place)
    # One piece alone is always "in order", so credit starts from the second:
    # a single swap keeps most of the marks, a full reversal earns none.
    in_order = _in_order(given, expected)
    fraction = max(0, in_order - 1) / (len(expected) - 1)
    return _result(
        q, fraction, _verdict(fraction),
        f"{in_order} of {len(expected)} pieces are in the right order.",
        "rules", in_place=in_place, in_order=in_order,
    )


# ---------- speech match ----------


def _speech_match(q: dict[str, Any], a: AnswerIn) -> EvaluationOut:
    target = q["solution"].get("reference_text") or q.get("question_description", "")
    expected, spoken = words(target), words(a.transcript or "")
    if not expected:
        return _result(q, 0, "wrong", "This question has no reference text to compare against.", "rules")
    matcher = SequenceMatcher(a=expected, b=spoken, autojunk=False)
    matched: set[int] = set()
    for block in matcher.get_matching_blocks():
        matched.update(range(block.a, block.a + block.size))
    # Word-level reading check, as TF's passage-reading scorer reports it.
    substituted: list[str] = []
    added: list[str] = []
    for op, i1, i2, j1, j2 in matcher.get_opcodes():
        paired = min(i2 - i1, j2 - j1) if op == "replace" else 0
        substituted += [f"{x} -> {y}" for x, y in zip(expected[i1:i1 + paired], spoken[j1:j1 + paired], strict=True)]
        if op in ("replace", "insert"):
            added += spoken[j1 + paired:j2]
    coverage = len(matched) / len(expected)
    accuracy = matcher.ratio()
    pct = round((coverage * 0.6 + accuracy * 0.4) * 100)
    missed = [w for i, w in enumerate(expected) if i not in matched]
    verdict = "correct" if pct >= CORRECT_AT else "partly" if pct >= PARTLY_AT else "wrong"
    reason = f"You said {len(matched)} of {len(expected)} words clearly."
    if missed:
        reason += f" Missed or unclear: {', '.join(missed[:8])}{'...' if len(missed) > 8 else ''}."
    if added:
        reason += f" Extra words: {', '.join(added[:5])}{'...' if len(added) > 5 else ''}."
    return _result(
        q, pct / 100, verdict, reason, "rules", percent=pct,
        # coverage stands in for pronunciation (only the transcript is checked), order and accuracy for fluency
        dimensions={"pronunciation": round(coverage * 100), "fluency": round(accuracy * 100)},
        missed_words=missed[:30], substituted_words=substituted[:20], added_words=added[:20],
        transcript=a.transcript or "",
    )


# ---------- AI ----------


def _task_text(q: dict[str, Any]) -> str:
    parts = [q["question_title"], q.get("question_description", "")]
    if q.get("instructions"):
        parts.append(f"Instructions: {q['instructions']}")
    rubric = q.get("rubric") or {}
    if rubric.get("criteria"):
        parts.append("Criteria: " + "; ".join(rubric["criteria"]))
    if q.get("max_words"):
        parts.append(f"Word limit: {q['max_words']}.")
    return "\n".join(p for p in parts if p)


def _from_ai(q: dict[str, Any], result: AIScore, by: str) -> EvaluationOut:
    pct = max(0, min(100, result.overall))
    verdict = "correct" if pct >= CORRECT_AT else "partly" if pct >= PARTLY_AT else "wrong"
    reason = result.summary.strip()
    if result.improvements:
        reason += " To improve: " + " ".join(result.improvements[:2])
    return _result(
        q, pct / 100, verdict, reason, by,
        percent=pct,
        dimensions={d.name: d.score for d in result.dimensions},
        dimension_reasons={d.name: d.reason for d in result.dimensions},
        strengths=result.strengths[:3],
        improvements=result.improvements[:3],
        corrected_version=result.corrected_version,
    )


async def _image(q: dict[str, Any]) -> tuple[bytes, str] | None:
    """The question's first image, for TF's describe-image scorer."""
    ids = q.get("image_ids") or []
    if not ids:
        return None
    try:
        return await media_service.download(ids[0])
    except AppError:
        return None


async def _tf_agent(
    q: dict[str, Any], response: str, spoken: bool, reference: str, rubric: str, heard: str = ""
) -> AIScore | None:
    """TF's AI service, the way TF calls it (see app/ai/agent_platform.py)."""
    qtype = q["type"]
    dims = SPOKEN_DIMS if spoken else WRITTEN_DIMS
    if qtype in rubric_agent.RUBRIC_TYPES:
        statement = rubric_agent.problem_statement(qtype, _task_text(q), reference, heard if spoken else "")
        return await rubric_agent.evaluate(qtype=qtype, statement=statement, answer=response, wanted=dims)
    if spoken:
        return await agent_platform.evaluate_spoken(
            qtype=qtype, passage=reference or heard or q.get("question_description", ""), question=_task_text(q),
            transcript=response, student_id=str(q.get("_id", "")),
            image=await _image(q) if qtype == T.DESCRIBE_IMAGE else None, wanted=dims,
            target_band=float(q.get("marks") or 0),
        )
    task = _task_text(q) + (f"\nReference: {reference}" if reference else "")
    return await agent_platform.evaluate_written(
        qtype=qtype, question=task, answer=response, rubric=rubric,
        exam_type="IELTS" if q.get("applications") == ["ielts"] else "GENERIC",
        subject=q.get("component", ""), topic=q.get("topic") or q.get("module", ""),
        difficulty=q.get("difficulty_level", "medium"), wanted=dims,
    )


async def _ai(q: dict[str, Any], response: str, spoken: bool, passage_text: str) -> EvaluationOut:
    """TF's AI service first, then Claude directly, then the offline scorer."""
    qtype = QuestionType(q["type"])
    dims = SPOKEN_DIMS if spoken else WRITTEN_DIMS
    rubric = (q.get("rubric") or {}).get("instructions") or type_rubric(qtype.value, spoken)
    solution = q.get("solution") or {}
    reference = "\n".join(x for x in (solution.get("reference_text", ""), passage_text or solution.get("passage", ""), solution.get("answer_explanation", "")) if x)
    # Listening questions: what the clip says (its script, or its recording as text, as TF does).
    heard = await clip_text.heard(q) if spoken else ""
    agent = await _tf_agent(q, response, spoken, reference, rubric, heard)
    if agent is not None:
        return _from_ai(q, agent, "tf_agent")
    context = "\n".join(x for x in (f"What the student heard: {heard}" if heard else "", reference) if x)
    result = await ai.structured(SCORER_SYSTEM, scoring_prompt(rubric, _task_text(q), context, response, dims), AIScore)
    if result is not None:
        return _from_ai(q, result, "ai")
    fallback = score_open_response("email_writing" if qtype == T.EMAIL else "essay_writing" if not spoken else "just_a_minute", response, dims, reference)
    return _from_ai(q, fallback, "offline")


async def _read_aloud(q: dict[str, Any], a: AnswerIn) -> EvaluationOut:
    """Word-by-word rules; TF's passage-reading agent sets the mark when it is reachable."""
    rules = _speech_match(q, a)
    reference = (q.get("solution") or {}).get("reference_text") or q.get("question_description", "")
    agent = await _tf_agent(q, (a.transcript or "").strip(), True, reference, "")
    if agent is None:
        return rules
    scored = _from_ai(q, agent, "tf_agent")
    keep = ("missed_words", "substituted_words", "added_words", "transcript")
    scored.details.update({k: rules.details[k] for k in keep if k in rules.details})
    return scored


async def _repeat_sentence(q: dict[str, Any], a: AnswerIn) -> EvaluationOut:
    """Word-by-word rules; TF's rubric agent sets the mark when reachable, never above the share repeated."""
    rules = _speech_match(q, a)
    reference = (q.get("solution") or {}).get("reference_text", "")
    agent = await _tf_agent(q, (a.transcript or "").strip(), True, reference, "")
    if agent is None:
        return rules
    repeated = rules.details.get("percent")
    if isinstance(repeated, int | float):
        agent = agent.model_copy(update={"overall": min(agent.overall, round(repeated))})
    scored = _from_ai(q, agent, "tf_agent")
    keep = ("missed_words", "substituted_words", "added_words", "transcript")
    scored.details.update({k: rules.details[k] for k in keep if k in rules.details})
    return scored


async def evaluate(q: dict[str, Any], a: AnswerIn, passage_text: str = "") -> EvaluationOut:
    """Score `a` for question document `q` (with its solution)."""
    if is_blank(q, a):
        return _result(q, 0, "unanswered", "Not answered.", "rules")
    qtype = QuestionType(q["type"])
    if qtype in OPTION_TYPES or qtype == T.SELECT_IN_PASSAGE:
        return _options(q, a)
    if qtype in TEXT_BLANK_TYPES:
        return _text_blanks(q, a)
    if qtype == T.FILL_IN_THE_BLANKS or qtype in BANK_BLANK_TYPES:
        return _choice_blanks(q, a)
    if qtype in MATCH_TYPES:
        return _matching(q, a)
    if qtype in ORDER_TYPES:
        return _ordering(q, a)
    if qtype == T.READ_ALOUD:
        return await _read_aloud(q, a)
    if qtype == T.REPEAT_SENTENCE:
        return await _repeat_sentence(q, a)
    if qtype in SPEECH_MATCH_TYPES:
        return _speech_match(q, a)
    if qtype in WRITTEN_TYPES:
        return await _ai(q, (a.answer or "").strip(), spoken=False, passage_text=passage_text)
    if qtype in SPOKEN_TYPES:
        return await _ai(q, (a.transcript or "").strip(), spoken=True, passage_text=passage_text)
    raise ValueError(f"No evaluator for {qtype}")


def correct_answer(q: dict[str, Any]) -> dict[str, object]:
    """The answer key in a display-friendly form (shown only when the test allows it)."""
    s: dict[str, Any] = q.get("solution") or {}
    qtype = QuestionType(q["type"])
    out: dict[str, object] = {"explanation": s.get("answer_explanation", "")}
    if qtype in OPTION_TYPES or qtype == T.SELECT_IN_PASSAGE:
        out["options"] = s.get("correct_options", [])
    elif qtype in TEXT_BLANK_TYPES:
        out["blanks"] = {b["blank_id"]: [b.get("blank_answer", ""), *b.get("alternate_answers", [])] for b in s.get("blanks", [])}
    elif qtype == T.FILL_IN_THE_BLANKS or qtype in BANK_BLANK_TYPES:
        out["blanks"] = {b["blank_id"]: b.get("correct_options", []) for b in s.get("blanks", [])}
    elif qtype in MATCH_TYPES:
        out["matching"] = s.get("correct_matching", {})
    elif qtype in SPEECH_MATCH_TYPES:
        out["text"] = s.get("reference_text") or q.get("question_description", "")
    elif qtype in ORDER_TYPES:
        out["text"] = " ".join(s.get("pieces", []))
    return out
