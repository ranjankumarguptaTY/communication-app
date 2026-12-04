"""Test (assessment) and attempt schemas.

A test is built from bank questions, frozen at save time (as TF does), and
assigned to students by batch, pass-out year or branch - or made by a student
for themselves. An attempt keeps a snapshot of every question, so later edits
to the bank never change a running or finished attempt.
"""

from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, Field, StringConstraints, model_validator

from app.domain.questions import Difficulty, QuestionType
from app.modules.questions.schemas import AnswerIn, EvaluationOut, QuestionView

ObjectIdStr = Annotated[str, StringConstraints(pattern=r"^[0-9a-f]{24}$")]
CatalogKey = Annotated[str, StringConstraints(pattern=r"^[a-z][a-z0-9_]{1,39}$")]
TestKind = Literal["assigned", "self", "module", "rci"]
TestStatus = Literal["draft", "published", "closed"]
MAX_QUESTIONS = 200


class DifficultyCounts(BaseModel):
    easy: Annotated[int, Field(ge=0, le=MAX_QUESTIONS)] = 0
    medium: Annotated[int, Field(ge=0, le=MAX_QUESTIONS)] = 0
    hard: Annotated[int, Field(ge=0, le=MAX_QUESTIONS)] = 0

    @property
    def total(self) -> int:
        return self.easy + self.medium + self.hard


class SectionRules(BaseModel):
    """Automatic selection: random approved questions matching these filters."""

    component: CatalogKey | None = None
    module: CatalogKey | None = None
    area: CatalogKey | None = None
    topic: CatalogKey | None = None
    type: QuestionType | None = None
    counts: DifficultyCounts


class SectionIn(BaseModel):
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]
    mode: Literal["manual", "automatic"]
    question_ids: Annotated[list[ObjectIdStr], Field(max_length=MAX_QUESTIONS)] = []
    rules: SectionRules | None = None

    @model_validator(mode="after")
    def _has_questions(self) -> "SectionIn":
        if self.mode == "manual" and not self.question_ids:
            raise ValueError(f"Pick at least one question for section '{self.name}'.")
        if self.mode == "automatic" and (self.rules is None or self.rules.counts.total == 0):
            raise ValueError(f"Say how many questions section '{self.name}' needs.")
        return self


class Assignment(BaseModel):
    all_students: bool = False
    group_ids: Annotated[list[ObjectIdStr], Field(max_length=50)] = []
    passout_years: Annotated[list[Annotated[int, Field(ge=2000, le=2100)]], Field(max_length=20)] = []
    branches: Annotated[list[Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=60)]], Field(max_length=30)] = []

    @property
    def is_empty(self) -> bool:
        return not (self.all_students or self.group_ids or self.passout_years or self.branches)


class TestSettings(BaseModel):
    show_result: bool = True
    show_answers: bool = False
    shuffle_questions: bool = False
    starts_at: datetime | None = None
    ends_at: datetime | None = None

    @model_validator(mode="after")
    def _window(self) -> "TestSettings":
        if self.starts_at and self.ends_at and self.ends_at <= self.starts_at:
            raise ValueError("The test must close after it opens.")
        return self


class TestIn(TestSettings):
    course: CatalogKey  # the course the test is for: its question pools, and who sees it
    title: Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=120)]
    description: Annotated[str, StringConstraints(strip_whitespace=True, max_length=1000)] = ""
    duration_minutes: Annotated[int, Field(ge=5, le=300)]
    sections: Annotated[list[SectionIn], Field(min_length=1, max_length=10)]
    assign: Assignment = Assignment()
    status: Literal["draft", "published"] = "draft"


class TestSettingsIn(TestSettings):
    status: TestStatus | None = None
    assign: Assignment | None = None


class SelfTestIn(BaseModel):
    """A practice test a student makes for themselves."""

    components: Annotated[list[CatalogKey], Field(max_length=10)] = []
    modules: Annotated[list[CatalogKey], Field(max_length=30)] = []
    # Narrow one module down to an area, or an area to a topic (from a weak spot in analytics).
    area: CatalogKey | None = None
    topic: CatalogKey | None = None
    difficulty: Literal["my_level", "mixed", "easy", "medium", "hard"] = "my_level"
    count: Annotated[int, Field(ge=3, le=50)] = 10
    duration_minutes: Annotated[int, Field(ge=5, le=120)] = 20

    @model_validator(mode="after")
    def _scope(self) -> "SelfTestIn":
        if not self.components and not self.modules:
            raise ValueError("Choose at least one skill or module.")
        if (self.area or self.topic) and (len(self.modules) != 1 or self.components):
            raise ValueError("An area or topic narrows exactly one module.")
        if self.topic and not self.area:
            raise ValueError("A topic needs its area.")
        return self


# ---------- staff views ----------


class SectionOut(BaseModel):
    name: str
    question_ids: list[str]


class BatchOption(BaseModel):
    id: str
    label: str  # platform tests: "Organisation - Batch"


class AssignOptionsOut(BaseModel):
    """What a new test can be assigned to: by batch, branch or pass-out year (never named students)."""

    audience: Literal["organization", "all"]  # "all": the platform's tests reach every organisation
    batches: list[BatchOption]
    passout_years: list[int]
    branches: list[str]


class TestOut(BaseModel):
    id: str
    title: str
    description: str
    kind: TestKind
    status: TestStatus
    duration_minutes: int
    question_count: int
    total_marks: float
    course: str | None
    audience: Literal["organization", "all"] = "organization"
    sections: list[SectionOut]
    assign: Assignment
    show_result: bool
    show_answers: bool
    shuffle_questions: bool
    starts_at: datetime | None
    ends_at: datetime | None
    created_by_name: str
    created_at: datetime
    attempt_count: int = 0


class AttemptRowOut(BaseModel):
    id: str
    user_id: str
    full_name: str
    email: str
    status: str
    score: float | None
    max_score: float
    percent: float | None
    started_at: datetime
    submitted_at: datetime | None


class AvailableOut(BaseModel):
    easy: int
    medium: int
    hard: int


# ---------- student views ----------


class MyTestOut(BaseModel):
    """A test as a student sees it in their list."""

    id: str
    title: str
    description: str
    kind: TestKind
    duration_minutes: int
    question_count: int
    total_marks: float
    starts_at: datetime | None
    ends_at: datetime | None
    state: Literal["upcoming", "open", "in_progress", "submitted", "closed"]
    attempt_id: str | None = None
    percent: float | None = None


class AttemptItemOut(BaseModel):
    index: int
    section: str
    question: QuestionView
    answer: AnswerIn | None = None
    visited: bool = False
    marked: bool = False


class AttemptOut(BaseModel):
    id: str
    test_id: str
    title: str
    kind: TestKind
    status: Literal["in_progress", "submitted"]
    started_at: datetime
    expires_at: datetime
    server_now: datetime
    sections: list[str]
    items: list[AttemptItemOut]


class SaveItemIn(BaseModel):
    answer: AnswerIn | None = None
    marked: bool | None = None
    visited: bool | None = None


class ItemResultOut(BaseModel):
    index: int
    section: str
    question: QuestionView
    answer: AnswerIn | None
    result: EvaluationOut
    correct_answer: dict[str, object] | None = None
    component: str
    module: str
    area: str | None
    topic: str | None


class ResultOut(BaseModel):
    attempt_id: str
    test_id: str
    title: str
    kind: TestKind
    submitted_at: datetime
    show_result: bool
    score: float | None = None
    max_score: float | None = None
    percent: float | None = None
    counts: dict[str, int] = {}
    items: list[ItemResultOut] = []
    module_passed: bool | None = None  # module tests only
    rci_score: int | None = None  # old RCI grand assessments only
    certificate_code: str | None = None
    difficulty_used: Difficulty | None = None
