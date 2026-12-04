"""Turn a stored question into what a student may see.

Unlike TF's `processQuestionStudent`, this builds the student shape from an
allow-list, so no answer key (correct options, blank answers, matches,
reference text, explanation) can leak for any type.
"""

import random
from typing import Any

from app.core.config import get_settings
from app.core.security import create_listen_token
from app.domain.questions import (
    BANK_BLANK_TYPES,
    MATCH_TYPES,
    OPTION_TYPES,
    ORDER_TYPES,
    TEXT_BLANK_TYPES,
    TYPE_LABELS,
    QuestionType,
    blank_ids,
)
from app.modules.questions.schemas import BlankView, ChoiceOut, PassageView, QuestionView

T = QuestionType


def media_url(token: str) -> str:
    return f"{get_settings().api_prefix}/media/{token}"


def listen_url(question_id: str) -> str:
    """The question's text read aloud by the server; a signed link, so the text never reaches the browser."""
    return f"{get_settings().api_prefix}/speech/listen/{create_listen_token(question_id)}"


def _choices(options: dict[str, str] | None, shuffle: bool, seed: str) -> list[ChoiceOut]:
    items = [ChoiceOut(key=k, text=v) for k, v in (options or {}).items()]
    if shuffle:
        random.Random(seed).shuffle(items)  # stable per question+attempt, so a reload keeps the order
    return items


def shuffled_pieces(pieces: list[str], seed: str) -> list[str]:
    """Pieces in a stable random order that is never already the right one."""
    out = list(pieces)
    random.Random(seed).shuffle(out)
    if out == pieces and len(set(pieces)) > 1:
        out = out[1:] + out[:1]
    return out


def to_view(doc: dict[str, Any], passage: dict[str, Any] | None = None, seed: str = "") -> QuestionView:
    qtype = QuestionType(doc["type"])
    solution: dict[str, Any] = doc.get("solution") or {}
    resource: dict[str, Any] = doc.get("resource") or {}
    shuffle = bool(doc.get("is_shuffle_option"))
    seed = seed or str(doc["_id"])

    view = QuestionView(
        id=str(doc["_id"]),
        type=qtype,
        type_label=TYPE_LABELS[qtype],
        question_title=doc["question_title"],
        question_description=doc.get("question_description", ""),
        instructions=doc.get("instructions", ""),
        marks=doc.get("marks", 1),
        duration=doc.get("duration", 60),
        difficulty_level=doc["difficulty_level"],
        image_urls=[media_url(t) for t in resource.get("image_ids", [])],
        # Older questions may still have a recording; listening text is read aloud by the server.
        audio_url=media_url(resource["audio_id"]) if resource.get("audio_id")
        else listen_url(str(doc["_id"])) if resource.get("audio_script") else None,
        audio_script="",  # never sent: for listening questions it may hold the answer
        max_words=doc.get("max_words"),
        speaking_time=doc.get("speaking_time"),
        preparation_time=doc.get("preparation_time"),
        replay_limit=doc.get("replay_limit"),
        passage_view_time=doc.get("passage_view_time"),
    )

    if passage is not None:
        view.passage = PassageView(
            title=passage["title"], text=passage["text"],
            image_urls=[media_url(t) for t in passage.get("image_ids", [])],
        )
    elif solution.get("passage") and qtype in (T.READING_COMPREHENSION, T.PASSAGE_RECALL):
        view.passage = PassageView(title="Passage", text=solution["passage"])

    if qtype in OPTION_TYPES or qtype == T.SELECT_IN_PASSAGE:
        view.options = _choices(solution.get("options"), shuffle and qtype != T.SELECT_IN_PASSAGE, seed)
        view.is_multi_answer = bool(doc.get("is_multi_answer"))
        view.correct_option_limit = doc.get("correct_option_limit")
    elif qtype == T.FILL_IN_THE_BLANKS:
        view.blanks = [
            BlankView(blank_id=b["blank_id"], options=_choices(b.get("options"), shuffle, seed + b["blank_id"]))
            for b in solution.get("blanks", [])
        ]
    elif qtype in BANK_BLANK_TYPES:
        view.options = _choices(solution.get("options"), shuffle, seed)
        source = "\n".join(solution.get("steps", [])) if qtype == T.FLOW_CHART_COMPLETION else view.question_description
        view.blanks = [BlankView(blank_id=i) for i in blank_ids(source)]
        view.steps = list(solution.get("steps", []))
    elif qtype in MATCH_TYPES:
        matching: dict[str, str] = solution.get("matching") or {}
        view.left_items = [ChoiceOut(key=k, text=v) for k, v in matching.items() if k.isalpha()]
        right = [ChoiceOut(key=k, text=v) for k, v in matching.items() if k.isdigit()]
        if shuffle:
            random.Random(seed).shuffle(right)
        view.right_items = right
        view.left_column_label = solution.get("left_column_label", "")
        view.right_column_label = solution.get("right_column_label", "")
    elif qtype in TEXT_BLANK_TYPES:
        view.blanks = [BlankView(blank_id=i) for i in blank_ids(view.question_description)]
    elif qtype in ORDER_TYPES:
        view.pieces = shuffled_pieces(list(solution.get("pieces", [])), seed)
    return view
