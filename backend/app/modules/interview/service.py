"""AI HR interview: the student types the role; a job description and resume are optional.

Questions are written by AI from the role, the job description and the resume
(all sent as data inside tags), with a fixed HR round as the offline fallback.
Each spoken answer is graded and the round is summarised at the end.
"""

from typing import Any

from app.ai import client as ai
from app.ai.heuristics import score_interview_answer
from app.ai.prompts import (
    HR_INTERVIEWER_SYSTEM,
    INTERVIEW_GRADER_SYSTEM,
    INTERVIEW_SUMMARY_SYSTEM,
    hr_questions_prompt,
    interview_answer_prompt,
    interview_summary_prompt,
)
from app.ai.schemas import InterviewAnswerScore, InterviewQuestions, InterviewSummary
from app.core.errors import NotFoundError, ValidationAppError
from app.core.pagination import Page, PageParams
from app.db.utils import to_object_id, utcnow
from app.modules.analytics import pillars
from app.modules.interview import repository
from app.modules.interview.question_bank import JD_MAX, QUESTIONS_PER_INTERVIEW, ROLE_MAX, hr_fallback_questions
from app.modules.interview.schemas import (
    AnswerIn,
    InterviewOptionsOut,
    InterviewOut,
    InterviewSummaryOut,
    QuestionOut,
    StartInterviewIn,
)
from app.modules.resumes import service as resumes

# Interviews from before the HR-only change stored a role key; show it readably.
_OLD_ROLE_KEYS = {"general": "Graduate / fresher role", "qa": "QA / Test Engineer", "hr": "HR Executive"}


def options() -> InterviewOptionsOut:
    return InterviewOptionsOut(
        questions_per_interview=QUESTIONS_PER_INTERVIEW, role_max=ROLE_MAX, job_description_max=JD_MAX
    )


def role_text(doc: dict[str, Any]) -> str:
    role = str(doc.get("role") or "")
    if " " in role or not role.islower():
        return role
    return _OLD_ROLE_KEYS.get(role, role.replace("_", " ").title())


def clean(text: str | None, limit: int) -> str:
    """Collapses runs of blank lines and trims; the text stays data for the model."""
    lines = [line.rstrip() for line in (text or "").replace("\r", "").split("\n")]
    out: list[str] = []
    for line in lines:
        if line or (out and out[-1]):
            out.append(line)
    return "\n".join(out).strip()[:limit]


async def _questions(role: str, job_description: str, resume: str) -> list[str]:
    result = await ai.structured(
        HR_INTERVIEWER_SYSTEM,
        hr_questions_prompt(role, job_description, resume, QUESTIONS_PER_INTERVIEW),
        InterviewQuestions,
        max_tokens=2000,
    )
    questions = [q.strip()[:400] for q in (result.questions if result else []) if q.strip()]
    if len(questions) < QUESTIONS_PER_INTERVIEW:
        return hr_fallback_questions(role, bool(resume), bool(job_description))
    return questions[:QUESTIONS_PER_INTERVIEW]


def to_out(doc: dict[str, Any]) -> InterviewOut:
    return InterviewOut(
        id=str(doc["_id"]),
        role=role_text(doc),
        has_job_description=bool(doc.get("job_description")),
        used_resume=bool(doc.get("used_resume") or doc.get("mode") == "resume_hr"),
        status=doc["status"],
        questions=[QuestionOut.model_validate(q) for q in doc["questions"]],
        overall_score=doc.get("overall_score"),
        summary=doc.get("summary"),
        top_strengths=doc.get("top_strengths", []),
        focus_areas=doc.get("focus_areas", []),
        created_at=doc["created_at"],
    )


async def start(user: dict[str, Any], body: StartInterviewIn, course: str | None = None) -> InterviewOut:
    """`course`: the course the student is working in; analytics group the result by it."""
    role = " ".join(body.role.split())[:ROLE_MAX]
    if len(role) < 2:
        raise ValidationAppError("Type the role you are preparing for.")
    job_description = clean(body.job_description, JD_MAX)
    resume = (await resumes.text_for(user["_id"]) or "") if body.use_resume else ""
    questions = await _questions(role, job_description, resume)
    doc = await repository.insert(
        {
            "user_id": user["_id"],
            "mode": "hr",
            "course": course,
            "role": role,
            "job_description": job_description,
            "used_resume": bool(resume),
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
        interview_answer_prompt(role_text(doc), question["text"], transcript),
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
        INTERVIEW_SUMMARY_SYSTEM,
        interview_summary_prompt(role_text(doc), [(q["text"], q["score"], q["feedback"] or "") for q in answered]),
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
    await pillars.record_rows(pillars.interview_rows(doc, user, f"HR interview: {role_text(doc)}"[:200], utcnow()))
    return to_out(finished or await _load(user, interview_id))


async def get(user: dict[str, Any], interview_id: str) -> InterviewOut:
    return to_out(await _load(user, interview_id))


async def history(user: dict[str, Any], params: PageParams) -> Page[InterviewSummaryOut]:
    docs, total = await repository.page_for_user(user["_id"], params.skip, params.size)
    items = [
        InterviewSummaryOut(
            id=str(d["_id"]), role=role_text(d), status=d["status"],
            overall_score=d.get("overall_score"), created_at=d["created_at"],
        )
        for d in docs
    ]
    return Page[InterviewSummaryOut].build(items, total, params)
