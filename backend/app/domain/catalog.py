"""Static definition of the 11 learning modules and the 8 APS dimensions."""

from dataclasses import dataclass
from enum import StrEnum
from typing import Literal

ExerciseKind = Literal["speech_match", "mcq", "ordering", "ai_open"]


class Dimension(StrEnum):
    FLUENCY = "fluency"
    PRONUNCIATION = "pronunciation"
    GRAMMAR = "grammar"
    VOCABULARY = "vocabulary"
    COMPREHENSION = "comprehension"
    WRITING = "writing"
    THOROUGHNESS = "thoroughness"
    ATTENTION = "attention"


DIMENSIONS: tuple[Dimension, ...] = tuple(Dimension)
DIMENSION_MAX = 150  # 8 x 150 = 1200
APS_MAX = DIMENSION_MAX * len(DIMENSIONS)

UNLOCK_THRESHOLD = 80.0  # accuracy needed to open a module assessment
PASS_THRESHOLD = 80.0  # assessment score needed to complete a module
ACCURACY_WINDOW = 10  # rolling window of practice attempts
ASSESSMENT_ITEMS = 3  # exercises per module assessment


@dataclass(frozen=True, slots=True)
class ModuleDef:
    key: str
    title: str
    description: str
    skill: Literal["speaking", "reading", "writing", "grammar", "listening"]
    kind: ExerciseKind
    tags: tuple[str, ...]
    dimensions: tuple[Dimension, ...]


MODULES: tuple[ModuleDef, ...] = (
    ModuleDef(
        "sentence_repeating", "Sentence Repeating",
        "Listen to a sentence once, then repeat it from memory.",
        "speaking", "speech_match", ("Pronunciation", "Memory", "Fluency"),
        (Dimension.PRONUNCIATION, Dimension.FLUENCY, Dimension.ATTENTION),
    ),
    ModuleDef(
        "short_stories", "Short Stories",
        "Read a short story and answer questions about it.",
        "reading", "mcq", ("Comprehension", "Vocabulary", "Reading"),
        (Dimension.COMPREHENSION, Dimension.VOCABULARY),
    ),
    ModuleDef(
        "just_a_minute", "Just a Minute",
        "Speak for up to a minute on an open-ended question.",
        "speaking", "ai_open", ("Critical Thinking", "Fluency", "Confidence"),
        (Dimension.FLUENCY, Dimension.THOROUGHNESS, Dimension.VOCABULARY, Dimension.GRAMMAR),
    ),
    ModuleDef(
        "sentence_reading", "Sentence Reading",
        "Read sentences aloud with clear pronunciation and intonation.",
        "speaking", "speech_match", ("Pronunciation", "Fluency", "Accuracy"),
        (Dimension.PRONUNCIATION, Dimension.FLUENCY),
    ),
    ModuleDef(
        "passage_comprehension", "Passage Comprehension",
        "Read a passage and answer comprehension questions.",
        "reading", "mcq", ("Comprehension", "Analysis", "Attention"),
        (Dimension.COMPREHENSION, Dimension.ATTENTION),
    ),
    ModuleDef(
        "grammar", "Grammar",
        "Practise grammar rules with targeted questions and explanations.",
        "grammar", "mcq", ("Grammar", "Syntax", "Accuracy"),
        (Dimension.GRAMMAR,),
    ),
    ModuleDef(
        "essay_writing", "Essay Writing",
        "Write a structured essay on a given topic.",
        "writing", "ai_open", ("Writing", "Organization", "Grammar"),
        (Dimension.WRITING, Dimension.GRAMMAR, Dimension.THOROUGHNESS, Dimension.VOCABULARY),
    ),
    ModuleDef(
        "jumbled_sentences", "Jumbled Sentences",
        "Rearrange words into a meaningful, grammatical sentence.",
        "grammar", "ordering", ("Grammar", "Syntax", "Logic"),
        (Dimension.GRAMMAR, Dimension.ATTENTION),
    ),
    ModuleDef(
        "story_retelling", "Story Retelling",
        "Listen to a story, then retell it in your own words.",
        "listening", "ai_open", ("Comprehension", "Fluency", "Memory"),
        (Dimension.COMPREHENSION, Dimension.FLUENCY, Dimension.THOROUGHNESS),
    ),
    ModuleDef(
        "email_writing", "Email Writing",
        "Compose professional emails for real workplace scenarios.",
        "writing", "ai_open", ("Writing", "Professional Tone", "Grammar"),
        (Dimension.WRITING, Dimension.GRAMMAR),
    ),
    ModuleDef(
        "error_identification", "Error Identification",
        "Spot the grammatical error in a sentence, or judge that there is none.",
        "grammar", "mcq", ("Grammar", "Attention to Detail", "Accuracy"),
        (Dimension.GRAMMAR, Dimension.ATTENTION),
    ),
)

MODULES_BY_KEY: dict[str, ModuleDef] = {module.key: module for module in MODULES}
MODULE_KEYS: tuple[str, ...] = tuple(MODULES_BY_KEY)


def get_module(key: str) -> ModuleDef | None:
    return MODULES_BY_KEY.get(key)


LEVEL_BANDS: tuple[tuple[int, str, str], ...] = (
    (300, "Beginner", "A1"),
    (500, "Elementary", "A2"),
    (700, "Intermediate", "B1"),
    (850, "Upper Intermediate", "B2"),
    (1000, "Expert", "C1"),
    (APS_MAX + 1, "Mastery", "C2"),
)


def level_for(score: int) -> tuple[str, str]:
    for upper, label, cefr in LEVEL_BANDS:
        if score < upper:
            return label, cefr
    return LEVEL_BANDS[-1][1], LEVEL_BANDS[-1][2]
