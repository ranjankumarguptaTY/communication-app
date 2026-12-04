"""IELTS test prep schemas."""

from pydantic import BaseModel

from app.domain.ielts import Section
from app.modules.questions.schemas import AnswerIn, EvaluationOut


class SectionOut(BaseModel):
    key: Section
    title: str
    description: str
    open: bool  # the student's course includes this section
    question_count: int
    answers: int
    questions_answered: int  # different questions answered in the current round
    band: float | None  # estimated band, once there are enough answers
    answers_for_band: int  # answers needed before a band shows


class IeltsOverviewOut(BaseModel):
    sections: list[SectionOut]
    overall_band: float | None  # once every section has a band


class IeltsAnswerIn(BaseModel):
    question_id: str
    answer: AnswerIn


class IeltsAnswerOut(BaseModel):
    result: EvaluationOut
    correct_answer: dict[str, object]
    band: float  # this answer's band
    section_band: float | None  # the section's estimate after this answer
    answers: int
    questions_answered: int  # different questions answered in the current round
    round_complete: bool = False  # every question answered: the next one starts a new round
