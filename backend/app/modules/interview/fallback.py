"""When the HR interview agent cannot be reached: Claude, then the offline HR round.

Questions come from a fixed plan written once (by Claude, or the offline set);
each answer is graded by Claude or the offline heuristic; the round is summed up
by Claude or as a plain average. Never a made-up score.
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
from app.modules.interview.question_bank import QUESTIONS_PER_INTERVIEW, hr_fallback_questions


async def planned_questions(role: str, job_description: str, resume: str) -> list[str]:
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


def next_main(doc: dict[str, Any]) -> str:
    """The next main question when the agent did not give one, never one already asked.

    A planned round follows its plan. In an agent interview the offline set stands in:
    the motivation question ("Why do you want to work as...") waits for the last slot.
    """
    asked = {q["text"].strip().lower() for q in doc.get("questions", [])}
    position = doc.get("main_asked", 0)
    if doc.get("fallback_questions"):
        plan = doc["fallback_questions"]
        fresh = [q for q in plan[min(position, len(plan) - 1):] if q.strip().lower() not in asked]
        return fresh[0] if fresh else plan[min(position, len(plan) - 1)]
    offline = hr_fallback_questions(
        doc["role"], bool(doc.get("resume_profile") or doc.get("used_resume")), bool(doc.get("job_description"))
    )
    motivation, middle = offline[1], offline[2:]
    planned = (doc.get("plan") or {}).get("main_questions", QUESTIONS_PER_INTERVIEW)
    if position >= planned - 1 and motivation.strip().lower() not in asked:
        return motivation
    fresh = [q for q in middle + [motivation] if q.strip().lower() not in asked]
    return fresh[0] if fresh else middle[-1]


async def grade(role: str, question: str, answer: str) -> dict[str, Any]:
    graded = await ai.structured(
        INTERVIEW_GRADER_SYSTEM, interview_answer_prompt(role, question, answer), InterviewAnswerScore, max_tokens=1500
    ) or score_interview_answer(answer)
    return {
        "score": max(0, min(100, graded.score)),
        "criteria": None,
        "feedback": graded.feedback,
        "strengths": graded.strengths[:3],
        "improvements": graded.improvements[:3],
    }


async def summary(role: str, answered: list[dict[str, Any]], planned: int) -> dict[str, Any]:
    average = round(sum(q["score"] for q in answered) / len(answered))
    result = await ai.structured(
        INTERVIEW_SUMMARY_SYSTEM,
        interview_summary_prompt(role, [(q["text"], q["score"], q.get("feedback") or "") for q in answered]),
        InterviewSummary,
        max_tokens=1500,
    )
    if result is None:
        mains = sum(1 for q in answered if q.get("kind", "main") == "main")
        return {
            "overall_score": average,
            "summary": f"You answered {mains} of {planned} questions with an average score of {average}/100.",
            "top_strengths": [],
            "focus_areas": [],
        }
    return {
        "overall_score": max(0, min(100, result.overall_score)),
        "summary": result.summary,
        "top_strengths": result.top_strengths[:3],
        "focus_areas": result.focus_areas[:3],
    }
