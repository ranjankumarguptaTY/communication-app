"""AI interview simulator: generate questions, grade answers, summarise."""

from typing import Any

from app.ai import client as ai
from app.ai.heuristics import score_interview_answer
from app.ai.prompts import (
    INTERVIEW_GRADER_SYSTEM,
    INTERVIEWER_SYSTEM,
    interview_answer_prompt,
    interview_questions_prompt,
    interview_summary_prompt,
)
from app.ai.schemas import InterviewAnswerScore, InterviewQuestions, InterviewSummary
from app.core.errors import NotFoundError, ValidationAppError
from app.db.utils import to_object_id
from app.modules.interview import repository
from app.modules.interview.question_bank import (
    EXPERIENCE_LEVELS,
    QUESTIONS_PER_INTERVIEW,
    ROLES,
    fallback_questions,
)
from app.modules.interview.schemas import (
    AnswerIn,
    InterviewOptionsOut,
    InterviewOut,
    InterviewSummaryOut,
    OptionOut,
    QuestionOut,
    StartInterviewIn,
)


def options() -> InterviewOptionsOut:
    return InterviewOptionsOut(
        roles=[OptionOut(key=k, label=v) for k, v in ROLES.items()],
        experience_levels=[OptionOut(key=k, label=v) for k, v in EXPERIENCE_LEVELS.items()],
        questions_per_interview=QUESTIONS_PER_INTERVIEW,
    )


async def _generate_questions(role: str, experience: str) -> list[str]:
    result = await ai.structured(
        INTERVIEWER_SYSTEM,
        interview_questions_prompt(ROLES[role], EXPERIENCE_LEVELS[experience], QUESTIONS_PER_INTERVIEW),
        InterviewQuestions,
        max_tokens=2000,
    )
    questions = [q.strip() for q in (result.questions if result else []) if q.strip()]
    if len(questions) < QUESTIONS_PER_INTERVIEW:
        return fallback_questions(role)
    return questions[:QUESTIONS_PER_INTERVIEW]


def to_out(doc: dict[str, Any]) -> InterviewOut:
    return InterviewOut(
        id=str(doc["_id"]),
        role=doc["role"],
        role_label=ROLES.get(doc["role"], doc["role"]),
        experience=doc["experience"],
        status=doc["status"],
        questions=[QuestionOut.model_validate(q) for q in doc["questions"]],
        overall_score=doc.get("overall_score"),
        summary=doc.get("summary"),
        top_strengths=doc.get("top_strengths", []),
        focus_areas=doc.get("focus_areas", []),
        created_at=doc["created_at"],
    )


async def start(user: dict[str, Any], body: StartInterviewIn) -> InterviewOut:
    if body.role not in ROLES:
        raise ValidationAppError("Unknown role.")
    if body.experience not in EXPERIENCE_LEVELS:
        raise ValidationAppError("Unknown experience level.")
    questions = await _generate_questions(body.role, body.experience)
    doc = await repository.insert(
        {
            "user_id": user["_id"],
            "role": body.role,
            "experience": body.experience,
            "status": "in_progress",
            "questions": [
                {"index": i, "text": text, "answered": False, "transcript": None,
                 "score": None, "feedback": None, "strengths": [], "improvements": []}
                for i, text in enumerate(questions)
            ],
        }
    )
    return to_out(doc)


async def _load(user: dict[str, Any], interview_id: str) -> dict[str, Any]:
    doc = await repository.get_for_user(to_object_id(interview_id, "Interview"), user["_id"])
    if doc is None:
        raise NotFoundError("Interview not found.")
    return doc


async def answer(user: dict[str, Any], interview_id: str, index: int, body: AnswerIn) -> InterviewOut:
    doc = await _load(user, interview_id)
    if doc["status"] != "in_progress":
        raise ValidationAppError("This interview is already finished.")
    if not 0 <= index < len(doc["questions"]):
        raise NotFoundError("Question not found.")
    question = doc["questions"][index]
    if question["answered"]:
        raise ValidationAppError("You have already answered this question.")

    transcript = body.transcript.strip()
    graded = await ai.structured(
        INTERVIEW_GRADER_SYSTEM,
        interview_answer_prompt(ROLES[doc["role"]], question["text"], transcript),
        InterviewAnswerScore,
        max_tokens=1500,
    ) or score_interview_answer(transcript)

    updated = await repository.set_answer(
        doc["_id"],
        index,
        {
            "answered": True,
            "transcript": transcript,
            "duration_seconds": body.duration_seconds,
            "score": max(0, min(100, graded.score)),
            "feedback": graded.feedback,
            "strengths": graded.strengths[:3],
            "improvements": graded.improvements[:3],
        },
    )
    if updated is None:
        raise ValidationAppError("You have already answered this question.")
    return to_out(updated)


async def finish(user: dict[str, Any], interview_id: str) -> InterviewOut:
    doc = await _load(user, interview_id)
    if doc["status"] == "completed":
        return to_out(doc)
    answered = [q for q in doc["questions"] if q["answered"]]
    if not answered:
        raise ValidationAppError("Answer at least one question before finishing.")

    average = round(sum(q["score"] for q in answered) / len(answered))
    summary = await ai.structured(
        INTERVIEWER_SYSTEM,
        interview_summary_prompt(
            ROLES[doc["role"]], [(q["text"], q["score"], q["feedback"] or "") for q in answered]
        ),
        InterviewSummary,
        max_tokens=1500,
    )
    fields: dict[str, Any] = {
        "overall_score": max(0, min(100, summary.overall_score)) if summary else average,
        "summary": summary.summary if summary else (
            f"You answered {len(answered)} of {len(doc['questions'])} questions "
            f"with an average score of {average}/100."
        ),
        "top_strengths": summary.top_strengths[:3] if summary else [],
        "focus_areas": summary.focus_areas[:3] if summary else [],
    }
    finished = await repository.finish(doc["_id"], fields)
    return to_out(finished or await _load(user, interview_id))


async def get(user: dict[str, Any], interview_id: str) -> InterviewOut:
    return to_out(await _load(user, interview_id))


async def history(user: dict[str, Any], limit: int) -> list[InterviewSummaryOut]:
    docs = await repository.list_for_user(user["_id"], limit)
    return [
        InterviewSummaryOut(
            id=str(d["_id"]),
            role_label=ROLES.get(d["role"], d["role"]),
            status=d["status"],
            overall_score=d.get("overall_score"),
            created_at=d["created_at"],
        )
        for d in docs
    ]
