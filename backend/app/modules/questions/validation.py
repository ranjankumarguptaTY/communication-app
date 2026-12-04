"""Per-type rules for a question's answer key (pure; no I/O).

The rules mirror TF's authoring form (`areSolutionDetailsFilled` + Yup schema)
and its bulk-upload checks. `check()` returns the question with derived fields
normalised, or raises ValidationAppError with a message an author can act on.
"""

from app.core.errors import ValidationAppError
from app.domain.questions import (
    AUDIO_PROMPT_TYPES,
    BANK_BLANK_TYPES,
    IDENTIFYING_OPTIONS,
    LEFT_KEYS,
    MATCH_TYPES,
    MAX_PAIRS,
    MAX_PIECES,
    MIN_PIECES,
    OPTION_KEYS,
    OPTION_TYPES,
    ORDER_TYPES,
    SPOKEN_TYPES,
    TEXT_BLANK_TYPES,
    WRITTEN_TYPES,
    QuestionType,
    blank_ids,
    right_keys,
)
from app.modules.questions.schemas import BlankSolution, QuestionIn, Solution

T = QuestionType


def _fail(message: str) -> None:
    raise ValidationAppError(message)


def _check_options(options: dict[str, str] | None, keys: tuple[str, ...] | list[str], what: str = "options") -> dict[str, str]:
    options = options or {}
    if len(options) < 2:
        _fail(f"Add at least 2 {what}.")
    expected = list(keys[: len(options)])
    if list(options) != expected:
        _fail(f"The {what} must be labelled {', '.join(expected)} in order.")
    texts = [text.strip().lower() for text in options.values()]
    if len(set(texts)) != len(texts):
        _fail(f"Two {what} have the same text.")
    return options


def _check_correct(correct: list[str], options: dict[str, str], single: bool, what: str = "answer") -> list[str]:
    if not correct:
        _fail(f"Mark the correct {what}.")
    if any(key not in options for key in correct):
        _fail(f"The correct {what} must be one of the options.")
    if single and len(correct) != 1:
        _fail(f"Mark exactly one correct {what}.")
    return sorted(set(correct))


def _option_family(q: QuestionIn) -> Solution:
    s = q.solution
    if q.type == T.IDENTIFYING_INFORMATION:
        s.options = dict(IDENTIFYING_OPTIONS)
        q.is_multi_answer = False
    options = _check_options(s.options, OPTION_KEYS)
    s.correct_options = _check_correct(s.correct_options, options, single=not q.is_multi_answer)
    if q.is_multi_answer and q.correct_option_limit is not None and q.correct_option_limit < len(s.correct_options):
        _fail("The answer limit is smaller than the number of correct options.")
    if not q.is_multi_answer:
        q.correct_option_limit = None
    if q.type == T.READING_COMPREHENSION and not (s.passage or q.paragraph_id):
        _fail("Add the passage, or link a saved passage.")
    return s


def _select_in_passage(q: QuestionIn) -> Solution:
    s = q.solution
    options = _check_options(s.options, [str(i) for i in range(50)], "sentences")
    s.correct_options = _check_correct(s.correct_options, options, single=True, what="sentence")
    return s


def _text_blanks(q: QuestionIn) -> Solution:
    s = q.solution
    ids = blank_ids(q.question_description)
    if not ids:
        _fail("Put at least one ${blank} in the question text.")
    by_id = {b.blank_id: b for b in s.blanks}
    blanks: list[BlankSolution] = []
    for blank_id in ids:
        blank = by_id.get(blank_id)
        if blank is None or not blank.blank_answer:
            _fail(f"Give the answer for blank {blank_id[1:]}.")
        assert blank is not None
        blanks.append(BlankSolution(blank_id=blank_id, blank_answer=blank.blank_answer, alternate_answers=[a for a in blank.alternate_answers if a]))
    s.blanks = blanks
    return s


def _choice_blanks(q: QuestionIn) -> Solution:
    s = q.solution
    ids = blank_ids(q.question_description)
    if not ids:
        _fail("Put at least one ${blank} in the question text.")
    by_id = {b.blank_id: b for b in s.blanks}
    blanks: list[BlankSolution] = []
    for blank_id in ids:
        blank = by_id.get(blank_id)
        if blank is None:
            _fail(f"Add the options for blank {blank_id[1:]}.")
        assert blank is not None
        options = _check_options(blank.options, OPTION_KEYS, f"options for blank {blank_id[1:]}")
        correct = _check_correct(blank.correct_options, options, single=True, what=f"option for blank {blank_id[1:]}")
        blanks.append(BlankSolution(blank_id=blank_id, options=options, correct_options=correct))
    s.blanks = blanks
    return s


def _bank_blanks(q: QuestionIn) -> Solution:
    s = q.solution
    if q.type == T.FLOW_CHART_COMPLETION:
        if len([step for step in s.steps if step]) < 2:
            _fail("A flow chart needs at least 2 steps.")
        ids = blank_ids("\n".join(s.steps))
    else:
        ids = blank_ids(q.question_description)
    if not ids:
        _fail("Put at least one ${blank} in the " + ("steps." if q.type == T.FLOW_CHART_COMPLETION else "question text."))
    options = _check_options(s.options, OPTION_KEYS, "words in the bank")
    by_id = {b.blank_id: b for b in s.blanks}
    blanks: list[BlankSolution] = []
    for blank_id in ids:
        blank = by_id.get(blank_id)
        correct = _check_correct(blank.correct_options if blank else [], options, single=True, what=f"word for blank {blank_id[1:]}")
        blanks.append(BlankSolution(blank_id=blank_id, correct_options=correct))
    if q.type == T.MULTIPLE_SENTENCE_ENDINGS:
        chosen = [b.correct_options[0] for b in blanks]
        if len(set(chosen)) != len(chosen):
            _fail("Each sentence needs a different correct ending.")
    s.blanks = blanks
    return s


def _matching(q: QuestionIn) -> Solution:
    s = q.solution
    matching = s.matching or {}
    left = {k: v for k, v in matching.items() if k.isalpha()}
    right = {k: v for k, v in matching.items() if k.isdigit()}
    if len(left) < 2 or len(right) < 2:
        _fail("Add at least 2 items on each side.")
    if len(left) > MAX_PAIRS or len(right) > MAX_PAIRS:
        _fail(f"At most {MAX_PAIRS} items on each side.")
    if list(left) != list(LEFT_KEYS[: len(left)]) or list(right) != right_keys(len(right)):
        _fail("Label the left items A, B, C... and the right items 1, 2, 3... in order.")
    if q.type == T.MATCH_THE_FOLLOWING and len(left) != len(right):
        _fail("Match the following needs the same number of items on both sides.")
    for key in left:
        target = s.correct_matching.get(key)
        if target not in right:
            _fail(f"Choose the match for item {key}.")
    s.correct_matching = {key: s.correct_matching[key] for key in left}
    if q.type == T.MATCH_THE_FOLLOWING and len(set(s.correct_matching.values())) != len(left):
        _fail("Each item must match a different answer.")
    if q.type == T.PLAN_MAP_DIAGRAM_LABELLING and not q.resource.image_ids:
        _fail("Upload the plan, map or diagram image.")
    s.matching = {**left, **right}
    return s


def _ordering(q: QuestionIn) -> Solution:
    s = q.solution
    pieces = [p for p in s.pieces if p]
    if len(pieces) < MIN_PIECES:
        _fail(f"Add at least {MIN_PIECES} pieces, in the correct order.")
    if len(pieces) > MAX_PIECES:
        _fail(f"Use at most {MAX_PIECES} pieces.")
    if len({p.lower() for p in pieces}) < 2:
        _fail("The pieces must not all be the same.")
    s.pieces = pieces
    return s


def _written(q: QuestionIn) -> Solution:
    if not q.question_description and not q.question_title:
        _fail("Describe the task.")
    if q.type == T.PASSAGE_RECALL:
        if not (q.solution.passage or q.paragraph_id):
            _fail("Add the passage the student must recall, or link a saved passage.")
        if q.passage_view_time is None or q.passage_view_time >= q.duration:
            _fail("Set a reading time shorter than the question's duration.")
    return q.solution


def _spoken(q: QuestionIn) -> Solution:
    s = q.solution
    if q.type == T.REPEAT_SENTENCE:  # the sentence heard is the sentence to repeat
        q.resource.audio_script = q.resource.audio_script or s.reference_text
        s.reference_text = s.reference_text or q.resource.audio_script
    if q.type in AUDIO_PROMPT_TYPES and not q.resource.audio_script:
        _fail("Type what the student hears. The app reads it aloud.")
    if q.type == T.DESCRIBE_IMAGE and not q.resource.image_ids:
        _fail("Upload the image to describe.")
    if q.type == T.READ_ALOUD and len(q.question_description) < 5:
        _fail("Put the text to read aloud in the question text.")
    if q.speaking_time is not None and q.speaking_time > q.duration:
        _fail("Speaking time cannot be longer than the question's duration.")
    return s


def check(q: QuestionIn) -> QuestionIn:
    """Validate and normalise a question's type-specific fields."""
    # Listening is text only, read aloud by the server: no audio files are kept.
    q.resource.audio_id = None
    if q.type in OPTION_TYPES:
        q.solution = _option_family(q)
    elif q.type == T.SELECT_IN_PASSAGE:
        q.solution = _select_in_passage(q)
    elif q.type in TEXT_BLANK_TYPES:
        q.solution = _text_blanks(q)
    elif q.type == T.FILL_IN_THE_BLANKS:
        q.solution = _choice_blanks(q)
    elif q.type in BANK_BLANK_TYPES:
        q.solution = _bank_blanks(q)
    elif q.type in MATCH_TYPES:
        q.solution = _matching(q)
    elif q.type in ORDER_TYPES:
        q.solution = _ordering(q)
    elif q.type in WRITTEN_TYPES:
        q.solution = _written(q)
    elif q.type in SPOKEN_TYPES:
        q.solution = _spoken(q)
    if q.area is None:
        q.topic = None
    return q
