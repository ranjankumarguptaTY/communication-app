"""Analytics trees (requirements: Analytics).

Test tree:        Test -> Question -> Component -> Module -> Area -> Topic
Performance tree: Pass-out year -> Branch -> Batch -> Student
"""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel

TreeLevel = Literal["test", "question", "component", "module", "area", "topic"]
# Where results come from: assigned / module / own tests, practice, IELTS prep, interview prep.
Pillar = Literal["tests", "practice", "ielts", "interview"]
PerformanceLevel = Literal["year", "branch", "batch", "student"]
NONE_KEY = "none"  # a student with no year / branch / batch


class LevelCounts(BaseModel):
    beginner: int = 0
    intermediate: int = 0
    advanced: int = 0


class TreeNodeOut(BaseModel):
    """One row of the test tree: results rolled up at that level."""

    key: str
    label: str
    percent: float  # marks scored / marks available, over every answer below this node
    answers: int
    students: int
    correct: int
    partly: int
    wrong: int
    unanswered: int
    submitted_at: datetime | None = None  # test level: latest submission
    type: str | None = None  # question level
    # Question level, one student: their verdict and the reason behind it.
    verdict: str | None = None
    reason: str | None = None
    # Question level: where the question sits, to "open" its component.
    component: str | None = None
    module: str | None = None
    area: str | None = None
    topic: str | None = None
    # Staff views: the students below this node by level group, and (assigned tests, test
    # level) how many of the students it was assigned to have submitted it.
    levels: LevelCounts | None = None
    completion: float | None = None


class PerformanceNodeOut(BaseModel):
    """A year, branch, batch or student: their results over assigned tests."""

    key: str
    label: str
    students: int
    attempted: int  # students with at least one submitted assigned test
    average: float | None  # mean score (%) of submitted assigned tests
    completion: float | None  # submitted / assigned-and-open tests, per student
    tests_taken: int
    levels: LevelCounts
    # The other pillars: mean of each student's average (practice / interview prep, 0-100)
    # and of each student's estimated overall IELTS band.
    practice: float | None = None
    interview: float | None = None
    ielts_band: float | None = None
    # Student level only
    email: str | None = None
    level: str | None = None
    passout_year: int | None = None
    branch: str | None = None


class StudentCoursesOut(BaseModel):
    """One student: their results over all courses, and per course they are enrolled in."""

    user_id: str
    full_name: str
    email: str | None = None
    level: str | None = None
    passout_year: int | None = None
    branch: str | None = None
    overall: PerformanceNodeOut
    courses: list[PerformanceNodeOut]  # key = course key, label = course title


class PerformanceOut(BaseModel):
    level: PerformanceLevel  # the level the nodes are at
    scope: PerformanceNodeOut  # totals for everything in the current filter
    nodes: list[PerformanceNodeOut]
    total: int
    page: int
    size: int
    pages: int
