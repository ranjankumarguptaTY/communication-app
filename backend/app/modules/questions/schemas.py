"""Question bank schemas.

Field meanings follow TF's `Question` + `Version` + `Solution`, merged into one
document and written in this API's snake_case (`questionTitle` -> `question_title`).
"""

from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, Field, StringConstraints

from app.domain.questions import (
    Application,
    Difficulty,
    EvaluationType,
    QuestionStatus,
    QuestionType,
)

ShortText = Annotated[str, StringConstraints(strip_whitespace=True, max_length=300)]
OptionText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=1000)]
Key = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=8)]
CatalogKey = Annotated[str, StringConstraints(strip_whitespace=True, pattern=r"^[a-z][a-z0-9_]{1,39}$")]
MediaToken = Annotated[str, StringConstraints(pattern=r"^[A-Za-z0-9_-]{16,64}$")]
Keyword = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=40)]


class BlankSolution(BaseModel):
    """One `${blank}`: a typed answer (with accepted alternatives) or a choice."""

    blank_id: Annotated[str, StringConstraints(pattern=r"^b\d{1,2}$")]
    blank_answer: Annotated[str, StringConstraints(strip_whitespace=True, max_length=200)] | None = None
    alternate_answers: Annotated[list[Annotated[str, StringConstraints(strip_whitespace=True, max_length=200)]], Field(max_length=10)] = []
    options: dict[Key, OptionText] | None = None  # FILL_IN_THE_BLANKS: per-blank options
    correct_options: Annotated[list[Key], Field(max_length=10)] = []


class Solution(BaseModel):
    """The answer key. Which fields are used depends on the type (see validation.py)."""

    options: dict[Key, OptionText] | None = None
    correct_options: Annotated[list[Key], Field(max_length=10)] = []
    blanks: Annotated[list[BlankSolution], Field(max_length=40)] = []
    steps: Annotated[list[Annotated[str, StringConstraints(strip_whitespace=True, max_length=500)]], Field(max_length=20)] = []
    matching: dict[Key, OptionText] | None = None  # {"A": left item, "1": right item}
    correct_matching: dict[Key, Key] = {}  # {"A": "1"}
    left_column_label: ShortText = ""
    right_column_label: ShortText = ""
    # JUMBLED_SENTENCES: the pieces in the correct order (students get them shuffled).
    pieces: Annotated[list[Annotated[str, StringConstraints(strip_whitespace=True, max_length=300)]], Field(max_length=20)] = []
    passage: Annotated[str, StringConstraints(strip_whitespace=True, max_length=20000)] = ""
    # What the audio says / what should be spoken. Used for scoring, never shown.
    reference_text: Annotated[str, StringConstraints(strip_whitespace=True, max_length=5000)] = ""
    answer_explanation: Annotated[str, StringConstraints(strip_whitespace=True, max_length=5000)] = ""


class Resource(BaseModel):
    image_ids: Annotated[list[MediaToken], Field(max_length=5)] = []
    audio_id: MediaToken | None = None
    # No recording? The app reads this script aloud to the student instead (browser speech).
    audio_script: Annotated[str, StringConstraints(strip_whitespace=True, max_length=5000)] = ""


class Rubric(BaseModel):
    criteria: Annotated[list[Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=300)]], Field(max_length=10)] = []
    instructions: Annotated[str, StringConstraints(strip_whitespace=True, max_length=2000)] = ""


class QuestionIn(BaseModel):
    question_title: Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=500)]
    question_description: Annotated[str, StringConstraints(strip_whitespace=True, max_length=20000)] = ""
    instructions: Annotated[str, StringConstraints(strip_whitespace=True, max_length=2000)] = ""
    type: QuestionType
    applications: Annotated[list[Application], Field(min_length=1, max_length=10)]
    difficulty_level: Difficulty
    status: QuestionStatus = "draft"
    component: CatalogKey
    module: CatalogKey
    area: CatalogKey | None = None
    topic: CatalogKey | None = None
    marks: Annotated[float, Field(gt=0, le=99)] = 1
    duration: Annotated[int, Field(ge=10, le=7200)] = 60  # seconds
    is_multi_answer: bool = False
    is_shuffle_option: bool = False
    correct_option_limit: Annotated[int, Field(ge=1, le=10)] | None = None
    paragraph_id: Annotated[str, StringConstraints(pattern=r"^[0-9a-f]{24}$")] | None = None
    resource: Resource = Resource()
    rubric: Rubric = Rubric()
    max_words: Annotated[int, Field(ge=10, le=5000)] | None = None
    speaking_time: Annotated[int, Field(ge=5, le=600)] | None = None
    preparation_time: Annotated[int, Field(ge=0, le=600)] | None = None
    replay_limit: Annotated[int, Field(ge=0, le=5)] | None = None
    passage_view_time: Annotated[int, Field(ge=5, le=1800)] | None = None
    keywords: Annotated[list[Keyword], Field(max_length=20)] = []
    solution: Solution = Solution()


class QuestionOut(QuestionIn):
    """Admin view: everything, including the answer key."""

    id: str
    evaluation_type: EvaluationType
    created_by_name: str = ""
    updated_by_name: str = ""
    created_at: datetime
    updated_at: datetime
    in_use: bool = False


class QuestionRowOut(BaseModel):
    """One row of the bank list (no answer key, no long text)."""

    id: str
    question_title: str
    type: QuestionType
    type_label: str
    applications: list[Application]
    difficulty_level: Difficulty
    status: QuestionStatus
    component: str
    module: str
    area: str | None
    topic: str | None
    marks: float
    updated_at: datetime


class QuestionTypeOut(BaseModel):
    type: QuestionType
    label: str
    family: str
    evaluation_type: EvaluationType


class TreeTopicOut(BaseModel):
    key: str
    title: str


class TreeAreaOut(TreeTopicOut):
    topics: list[TreeTopicOut]


class TreeModuleOut(TreeTopicOut):
    published: bool
    areas: list[TreeAreaOut]


class TreeComponentOut(TreeTopicOut):
    modules: list[TreeModuleOut]


class StatusIn(BaseModel):
    status: QuestionStatus


# ---------- what a student sees ----------


class ChoiceOut(BaseModel):
    key: str
    text: str


class BlankView(BaseModel):
    blank_id: str
    options: list[ChoiceOut] = []  # FILL_IN_THE_BLANKS only


class PassageView(BaseModel):
    title: str
    text: str
    image_urls: list[str] = []


class QuestionView(BaseModel):
    """A question as served to a student: never contains the answer key."""

    id: str
    type: QuestionType
    type_label: str
    question_title: str
    question_description: str
    instructions: str
    marks: float
    duration: int
    difficulty_level: Difficulty
    image_urls: list[str] = []
    audio_url: str | None = None
    audio_script: str = ""  # read aloud by the browser when there is no recording
    passage: PassageView | None = None
    options: list[ChoiceOut] = []
    is_multi_answer: bool = False
    correct_option_limit: int | None = None
    blanks: list[BlankView] = []
    steps: list[str] = []
    pieces: list[str] = []  # jumbled sentences, shuffled
    left_items: list[ChoiceOut] = []
    right_items: list[ChoiceOut] = []
    left_column_label: str = ""
    right_column_label: str = ""
    max_words: int | None = None
    speaking_time: int | None = None
    preparation_time: int | None = None
    replay_limit: int | None = None
    passage_view_time: int | None = None


class AnswerIn(BaseModel):
    """A student's answer; the field used depends on the type (same as TF's execution request)."""

    options: Annotated[list[Key], Field(max_length=10)] | None = None
    blank_options: dict[Annotated[str, StringConstraints(pattern=r"^b\d{1,2}$")], Annotated[str, StringConstraints(max_length=200)]] | None = None
    blanks_options_set: dict[Annotated[str, StringConstraints(pattern=r"^b\d{1,2}$")], Annotated[list[Key], Field(max_length=10)]] | None = None
    matching: dict[Key, Key] | None = None
    order: Annotated[list[Annotated[str, StringConstraints(max_length=300)]], Field(max_length=20)] | None = None  # jumbled: pieces in order
    answer: Annotated[str, StringConstraints(max_length=20000)] | None = None
    transcript: Annotated[str, StringConstraints(max_length=20000)] | None = None
    duration_seconds: Annotated[float, Field(ge=0, le=7200)] | None = None


class EvaluationOut(BaseModel):
    score: float
    max_score: float
    verdict: str  # correct | partly | wrong | unanswered
    reason: str
    scored_by: str  # rules | tf_agent | ai | offline
    details: dict[str, object] = {}
