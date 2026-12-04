"""Scoring framework and catalogue types.

Skills and modules themselves are data: admins manage them in the `skills` and
`modules` collections (see app/modules/catalog). The defaults that are seeded on
first start live in app/content/catalog_defaults.py. What stays here is the part
that is genuinely fixed by the scoring engine: the eight RCI dimensions and the thresholds.
"""

from dataclasses import dataclass
from enum import StrEnum

# Lower-case slug used as the stable identifier of skills and modules.
KEY_PATTERN = r"^[a-z][a-z0-9_]{1,39}$"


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
RCI_MAX = DIMENSION_MAX * len(DIMENSIONS)

UNLOCK_THRESHOLD = 80.0  # practice accuracy needed to open a module test
PASS_THRESHOLD = 80.0  # module test score needed to complete a module
ACCURACY_WINDOW = 10  # rolling window of practice attempts
MIN_QUESTIONS_TO_PUBLISH = 3  # approved bank questions a module needs before learners see it

# The RCI is half communication, half placement readiness.
COMMUNICATION_MAX = RCI_MAX // 2  # from module practice and module tests (the eight dimensions)
PLACEMENT_MAX = RCI_MAX - COMMUNICATION_MAX  # from interviews, group discussions and assigned tests
PRACTICE_WEIGHT = 0.5  # share of a module's score from recent practice; the rest is its best module test
PLACEMENT_WINDOW = 5  # most recent interviews / discussions / assigned tests that count
MIN_PLACEMENT_ACTIVITIES = 3  # finished interviews or group discussions before a certificate
CERTIFICATE_COOLDOWN_DAYS = 7  # one certificate per learner per week


@dataclass(frozen=True, slots=True)
class SkillDef:
    key: str
    title: str
    description: str = ""
    order: int = 0
    active: bool = True


@dataclass(frozen=True, slots=True)
class TopicDef:
    key: str
    title: str


@dataclass(frozen=True, slots=True)
class AreaDef:
    """Component -> Module -> Area -> Topic: the analytics tree a question is tagged with."""

    key: str
    title: str
    topics: tuple[TopicDef, ...] = ()


@dataclass(frozen=True, slots=True)
class ModuleDef:
    key: str
    title: str
    description: str
    skill: str
    tags: tuple[str, ...]
    dimensions: tuple[Dimension, ...]
    order: int = 0
    active: bool = True
    areas: tuple[AreaDef, ...] = ()


LEVEL_BANDS: tuple[tuple[int, str, str], ...] = (
    (300, "Beginner", "A1"),
    (500, "Elementary", "A2"),
    (700, "Intermediate", "B1"),
    (850, "Upper Intermediate", "B2"),
    (1000, "Expert", "C1"),
    (RCI_MAX + 1, "Mastery", "C2"),
)


def level_for(score: int) -> tuple[str, str]:
    for upper, label, cefr in LEVEL_BANDS:
        if score < upper:
            return label, cefr
    return LEVEL_BANDS[-1][1], LEVEL_BANDS[-1][2]
