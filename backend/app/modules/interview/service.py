"""AI HR interview: the student types the role; a job description and resume are optional.

The HR interview agent (`interview/agent.py`) runs it one turn at a time: it asks
the opening question, then scores each answer and asks the next main question or
one cross-question on a vague answer. Scores stay hidden until the end, when the
agent writes the result. When the agent cannot be reached, a planned HR round is
used instead (`interview/fallback.py`: Claude, then offline).
"""

from typing import Any

from app.core.errors import NotFoundError, ValidationAppError
from app.core.pagination import Page, PageParams
from app.db.utils import to_object_id, utcnow
from app.modules.analytics import pillars
from app.modules.interview import agent, fallback, repository
from app.modules.interview.question_bank import JD_MAX, QUESTIONS_PER_INTERVIEW, ROLE_MAX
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
PLAN = {"main_questions": QUESTIONS_PER_INTERVIEW, "max_cross_questions": 3}
READY_AT = 75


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


def _question_out(q: dict[str, Any], show_scores: bool) -> QuestionOut:
    data = {**q, "kind": q.get("kind", "main")}
    if not show_scores:  # scores are kept until the end, then shown together
        data.update(score=None, criteria=None, feedback=None, strengths=[], improvements=[])
    return QuestionOut.model_validate(data)


def to_out(doc: dict[str, Any]) -> InterviewOut:
    done = doc["status"] == "completed"
    plan = doc.get("plan") or {"main_questions": len(doc["questions"])}
    return InterviewOut(
        id=str(doc["_id"]),
        role=role_text(doc),
        has_job_description=bool(doc.get("job_description")),
        used_resume=bool(doc.get("used_resume") or doc.get("mode") == "resume_hr"),
        status=doc["status"],
        questions=[_question_out(q, done) for q in doc["questions"]],
        main_questions=plan["main_questions"],
        main_asked=doc.get("main_asked", len(doc["questions"])),
        overall_score=doc.get("overall_score"),
        readiness=doc.get("readiness"),
        criteria=doc.get("criteria"),
        summary=doc.get("summary"),
        top_strengths=doc.get("top_strengths", []),
        focus_areas=doc.get("focus_areas", []),
        created_at=doc["created_at"],
    )


def _question(index: int, text: str, kind: str, question_kind: str) -> dict[str, Any]:
    return {"index": index, "text": text, "kind": kind, "question_kind": question_kind, "answered": False,
            "transcript": None, "score": None, "criteria": None, "feedback": None, "strengths": [], "improvements": []}


async def start(user: dict[str, Any], body: StartInterviewIn, course: str | None = None) -> InterviewOut:
    """`course`: the course the student is working in; analytics group the result by it."""
    role = " ".join(body.role.split())[:ROLE_MAX]
    if len(role) < 2:
        raise ValidationAppError("Type the role you are preparing for.")
    job_description = clean(body.job_description, JD_MAX)
    resume = await resumes.for_interview(user["_id"]) if body.use_resume else None
    doc: dict[str, Any] = {
        "user_id": user["_id"], "mode": "hr", "course": course, "role": role,
        "job_description": job_description, "used_resume": resume is not None,
        "resume_profile": resume["profile"] if resume else None,
        "plan": PLAN, "main_asked": 0, "cross_asked": 0, "status": "in_progress", "questions": [],
    }
    opening = await agent.turn(doc, None)
    if opening and opening.question:
        doc["engine"] = "agent"
        first = _question(0, opening.question, "main", opening.question_kind or "introduction")
    else:  # agent unreachable: a planned round, written once
        doc["engine"] = "fallback"
        doc["fallback_questions"] = await fallback.planned_questions(role, job_description, resume["text"] if resume else "")
        first = _question(0, doc["fallback_questions"][0], "main", "introduction")
    doc.update(questions=[first], main_asked=1)
    return to_out(await repository.insert(doc))


async def _load(user: dict[str, Any], interview_id: str) -> dict[str, Any]:
    doc = await repository.get_for_user(to_object_id(interview_id, "Interview"), user["_id"])
    if doc is None:
        raise NotFoundError("Interview not found.")
    return doc


def _can_cross(doc: dict[str, Any], question: dict[str, Any]) -> bool:
    """At most one cross-question per main question, none after the introduction, within the plan."""
    plan = doc.get("plan") or PLAN
    return (
        question.get("kind", "main") == "main"
        and question.get("question_kind") != "introduction"
        and question["index"] > 0
        and doc.get("cross_asked", 0) < plan["max_cross_questions"]
    )


def _next(doc: dict[str, Any], question: dict[str, Any], turn: agent.Turn | None) -> tuple[str, str, str] | None:
    """(text, kind, question_kind) of what comes next, or None when the round is complete."""
    if turn and turn.next_action == "cross" and turn.question and _can_cross(doc, question):
        return turn.question, "cross", "cross"
    plan = doc.get("plan") or PLAN
    if doc.get("main_asked", 0) >= plan["main_questions"]:
        return None
    if turn and turn.next_action == "main" and turn.question:
        return turn.question, "main", turn.question_kind or "main"
    return fallback.next_main(doc), "main", "main"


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
    planned_round = "plan" not in doc  # interviews from before the agent: all questions written up front

    # One engine per interview: an interview that started without the agent stays on the plan.
    turn = await agent.turn(doc, transcript) if doc.get("engine") == "agent" else None
    if turn and turn.answer_score:
        s = turn.answer_score
        graded: dict[str, Any] = {
            "score": s.overall, "criteria": {k: getattr(s, k) for k in agent.CRITERIA},
            "feedback": s.feedback, "strengths": [s.strength] if s.strength else [],
            "improvements": [s.improvement] if s.improvement else [],
        }
    else:
        graded = await fallback.grade(role_text(doc), question["text"], transcript)

    following = None
    if not planned_round and index == len(doc["questions"]) - 1:
        if (step := _next(doc, question, turn)) is not None:
            text, kind, question_kind = step
            following = _question(len(doc["questions"]), text, kind, question_kind)

    updated = await repository.record_answer(
        doc["_id"], index,
        {"answered": True, "transcript": transcript, "duration_seconds": body.duration_seconds, **graded},
        following,
    )
    if updated is None:
        raise ValidationAppError("You have already answered this question.")
    if all(q["answered"] for q in updated["questions"]):
        return await _finish(user, updated)
    return to_out(updated)


def _readiness(overall: int, mains: int, planned: int) -> str:
    if overall >= READY_AT and mains * 2 >= planned:
        return "Ready"
    return "Almost ready" if overall >= 50 else "Not ready yet"


async def _finish(user: dict[str, Any], doc: dict[str, Any]) -> InterviewOut:
    answered = [q for q in doc["questions"] if q["answered"]]
    if not answered:
        raise ValidationAppError("Answer at least one question before finishing.")
    planned = (doc.get("plan") or {"main_questions": len(doc["questions"])})["main_questions"]
    mains = sum(1 for q in answered if q.get("kind", "main") == "main")
    ending: agent.Ending = "completed" if mains >= planned else "submitted"

    result = await agent.final(doc, answered, ending) if doc.get("engine") == "agent" else None
    if result is not None and result.overall is not None:
        fields: dict[str, Any] = {
            "overall_score": result.overall,
            "readiness": result.readiness or _readiness(result.overall, mains, planned),
            "criteria": result.criteria,
            "summary": result.summary,
            "top_strengths": result.strengths[:3],
            "focus_areas": [f"{f.area}: {f.next_step}" if f.area else f.next_step for f in result.focus_areas if f.next_step][:3],
        }
    else:
        fields = await fallback.summary(role_text(doc), answered, planned)
        fields["readiness"] = _readiness(fields["overall_score"], mains, planned)
    fields["ending"] = ending
    finished = await repository.finish(doc["_id"], fields)
    await pillars.record_rows(pillars.interview_rows(doc, user, f"HR interview: {role_text(doc)}"[:200], utcnow()))
    return to_out(finished or await _load(user, str(doc["_id"])))


async def finish(user: dict[str, Any], interview_id: str) -> InterviewOut:
    doc = await _load(user, interview_id)
    if doc["status"] == "completed":
        return to_out(doc)
    return await _finish(user, doc)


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
