"""Question bank types - the communication subset of the TF question model.

Type names, solution shapes and evaluation rules follow TF_BE_Repo
(`Subject/.../data/enums/QuestionType.java`, `Solution.java`,
`ExecutionServiceImpl`). Differences, on purpose:
- one document per question; editing updates it in place (no versions);
- the answer key is stripped for *every* type before a question reaches a student;
- marks always come from the stored question, never from the client.
"""

import re
from enum import StrEnum
from typing import Literal

from app.domain.courses import CourseKey


class QuestionType(StrEnum):
    # ---- options ----
    MCQ = "MCQ"
    IDENTIFYING_INFORMATION = "IDENTIFYING_INFORMATION"  # TRUE / FALSE / NOT GIVEN
    READING_COMPREHENSION = "READING_COMPREHENSION"  # passage + options
    SELECT_IN_PASSAGE = "SELECT_IN_PASSAGE"  # click the right sentence
    # ---- typed blanks: `${blank}` in the description, one typed answer each ----
    BLANKS = "BLANKS"
    NOTE_COMPLETION = "NOTE_COMPLETION"
    SENTENCE_COMPLETION = "SENTENCE_COMPLETION"
    SUMMARY_COMPLETION = "SUMMARY_COMPLETION"
    TABLE_COMPLETION = "TABLE_COMPLETION"
    SHORT_ANSWERS = "SHORT_ANSWERS"
    # ---- choice blanks ----
    FILL_IN_THE_BLANKS = "FILL_IN_THE_BLANKS"  # each blank has its own options
    SUMMARY_COMPLETION_BLANKS = "SUMMARY_COMPLETION_BLANKS"  # one shared word bank
    MULTIPLE_SENTENCE_ENDINGS = "MULTIPLE_SENTENCE_ENDINGS"  # shared bank of endings
    FLOW_CHART_COMPLETION = "FLOW_CHART_COMPLETION"  # steps with blanks, shared bank
    # ---- matching ----
    MATCH_THE_FOLLOWING = "MATCH_THE_FOLLOWING"  # one-to-one
    MATCHING_FEATURES = "MATCHING_FEATURES"  # a feature may be used more than once
    PLAN_MAP_DIAGRAM_LABELLING = "PLAN_MAP_DIAGRAM_LABELLING"  # numbered spots on an image
    # ---- written, AI scored ----
    DESCRIPTIVE = "DESCRIPTIVE"
    ESSAY = "ESSAY"
    EMAIL = "EMAIL"
    PASSAGE_RECALL = "PASSAGE_RECALL"  # read for a while, then write it from memory
    # ---- spoken, AI scored ----
    READ_ALOUD = "READ_ALOUD"
    REPEAT_SENTENCE = "REPEAT_SENTENCE"
    RETELL_LECTURE = "RETELL_LECTURE"
    DESCRIBE_IMAGE = "DESCRIBE_IMAGE"
    CUE_CARD = "CUE_CARD"
    DISCUSSION = "DISCUSSION"
    LISTEN_AND_ANSWER = "LISTEN_AND_ANSWER"
    CONVERSATION_RESPONSE = "CONVERSATION_RESPONSE"
    FILL_MISSING_WORD = "FILL_MISSING_WORD"
    ERROR_CORRECTION = "ERROR_CORRECTION"
    # ordering
    JUMBLED_SENTENCES = "JUMBLED_SENTENCES"  # put words or sentences in the right order


T = QuestionType

OPTION_TYPES = frozenset({T.MCQ, T.IDENTIFYING_INFORMATION, T.READING_COMPREHENSION})
TEXT_BLANK_TYPES = frozenset(
    {T.BLANKS, T.NOTE_COMPLETION, T.SENTENCE_COMPLETION, T.SUMMARY_COMPLETION, T.TABLE_COMPLETION, T.SHORT_ANSWERS}
)
BANK_BLANK_TYPES = frozenset({T.SUMMARY_COMPLETION_BLANKS, T.MULTIPLE_SENTENCE_ENDINGS, T.FLOW_CHART_COMPLETION})
MATCH_TYPES = frozenset({T.MATCH_THE_FOLLOWING, T.MATCHING_FEATURES, T.PLAN_MAP_DIAGRAM_LABELLING})
ORDER_TYPES = frozenset({T.JUMBLED_SENTENCES})
WRITTEN_TYPES = frozenset({T.DESCRIPTIVE, T.ESSAY, T.EMAIL, T.PASSAGE_RECALL})
SPOKEN_TYPES = frozenset(
    {
        T.READ_ALOUD, T.REPEAT_SENTENCE, T.RETELL_LECTURE, T.DESCRIBE_IMAGE, T.CUE_CARD, T.DISCUSSION,
        T.LISTEN_AND_ANSWER, T.CONVERSATION_RESPONSE, T.FILL_MISSING_WORD, T.ERROR_CORRECTION,
    }
)
# Spoken types whose prompt is an audio clip the student must hear.
AUDIO_PROMPT_TYPES = frozenset(
    {
        T.REPEAT_SENTENCE, T.RETELL_LECTURE, T.LISTEN_AND_ANSWER, T.CONVERSATION_RESPONSE,
        T.FILL_MISSING_WORD, T.ERROR_CORRECTION,
    }
)
# Spoken types scored by matching the transcript against a reference text.
SPEECH_MATCH_TYPES = frozenset({T.READ_ALOUD, T.REPEAT_SENTENCE})
AI_TYPES = WRITTEN_TYPES | SPOKEN_TYPES - SPEECH_MATCH_TYPES
IMAGE_REQUIRED_TYPES = frozenset({T.DESCRIBE_IMAGE, T.PLAN_MAP_DIAGRAM_LABELLING})

TYPE_LABELS: dict[QuestionType, str] = {
    T.MCQ: "Multiple choice",
    T.IDENTIFYING_INFORMATION: "True / False / Not given",
    T.READING_COMPREHENSION: "Reading comprehension",
    T.SELECT_IN_PASSAGE: "Select in passage",
    T.BLANKS: "Fill in the blanks (typed)",
    T.NOTE_COMPLETION: "Note completion",
    T.SENTENCE_COMPLETION: "Sentence completion",
    T.SUMMARY_COMPLETION: "Summary completion",
    T.TABLE_COMPLETION: "Table completion",
    T.SHORT_ANSWERS: "Short answers",
    T.FILL_IN_THE_BLANKS: "Fill in the blanks (choose)",
    T.SUMMARY_COMPLETION_BLANKS: "Summary completion (word bank)",
    T.MULTIPLE_SENTENCE_ENDINGS: "Sentence endings",
    T.FLOW_CHART_COMPLETION: "Flow chart completion",
    T.MATCH_THE_FOLLOWING: "Match the following",
    T.MATCHING_FEATURES: "Matching features",
    T.PLAN_MAP_DIAGRAM_LABELLING: "Plan / map / diagram labelling",
    T.DESCRIPTIVE: "Descriptive answer",
    T.ESSAY: "Essay",
    T.EMAIL: "Email writing",
    T.PASSAGE_RECALL: "Passage recall",
    T.READ_ALOUD: "Read aloud",
    T.REPEAT_SENTENCE: "Repeat sentence",
    T.RETELL_LECTURE: "Retell lecture",
    T.DESCRIBE_IMAGE: "Describe image",
    T.CUE_CARD: "Cue card",
    T.DISCUSSION: "Discussion",
    T.LISTEN_AND_ANSWER: "Listen and answer",
    T.CONVERSATION_RESPONSE: "Conversation response",
    T.FILL_MISSING_WORD: "Fill the missing word (spoken)",
    T.ERROR_CORRECTION: "Error correction (spoken)",
    T.JUMBLED_SENTENCES: "Jumbled sentences (put in order)",
}

IDENTIFYING_OPTIONS: dict[str, str] = {"A": "TRUE", "B": "FALSE", "C": "NOT GIVEN"}

# Which courses a question is for: course keys (admin-managed, `app/domain/courses.py`).
Application = CourseKey
Difficulty = Literal["easy", "medium", "hard"]
DIFFICULTIES: tuple[Difficulty, ...] = ("easy", "medium", "hard")
QuestionStatus = Literal["draft", "approved", "archived"]
QUESTION_STATUSES: tuple[QuestionStatus, ...] = ("draft", "approved", "archived")
EvaluationType = Literal["automatic", "ai"]

OPTION_KEYS = tuple("ABCDEFGHIJ")  # at most 10 options, like TF
LEFT_KEYS = tuple("ABCDEFGHIJKLMNOPQRST")
MAX_PAIRS = 20
MIN_PIECES, MAX_PIECES = 3, 20  # jumbled sentences
BLANK_TOKEN = "${blank}"
_BLANK_RE = re.compile(re.escape(BLANK_TOKEN))


def evaluation_type(qtype: QuestionType) -> EvaluationType:
    return "ai" if qtype in AI_TYPES else "automatic"


def blank_ids(text: str) -> list[str]:
    """`${blank}` placeholders become b1, b2, ... in reading order."""
    return [f"b{i + 1}" for i in range(len(_BLANK_RE.findall(text or "")))]


def right_keys(count: int) -> list[str]:
    return [str(i + 1) for i in range(count)]
