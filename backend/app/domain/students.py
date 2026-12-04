"""What is kept for each student (requirements A4): pass-out year, branch, batch (a
group), and a level group with its history. Courses are enrollments
(`app/domain/courses.py`), approved by the student's organisation.
"""

from typing import Annotated, Literal

from pydantic import Field, StringConstraints

Branch = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=60)]
PassoutYear = Annotated[int, Field(ge=2000, le=2100)]

Level = Literal["beginner", "intermediate", "advanced"]
LEVELS: tuple[Level, ...] = ("beginner", "intermediate", "advanced")
DEFAULT_LEVEL: Level = "beginner"

# Practice follows the student's group: each level is served questions of this difficulty first.
DIFFICULTY_FOR_LEVEL: dict[Level, str] = {"beginner": "easy", "intermediate": "medium", "advanced": "hard"}

# A student's level is re-calculated from their recent scored tests.
LEVEL_WINDOW = 5  # most recent tests considered
INTERMEDIATE_FROM = 50.0  # average percentage
ADVANCED_FROM = 75.0


def level_for(average_percent: float) -> Level:
    if average_percent >= ADVANCED_FROM:
        return "advanced"
    if average_percent >= INTERMEDIATE_FROM:
        return "intermediate"
    return "beginner"
