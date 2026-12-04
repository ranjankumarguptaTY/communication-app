"""HR round settings and the offline question set used when AI is unavailable."""

QUESTIONS_PER_INTERVIEW = 7
ROLE_MAX = 120  # the role the student types, e.g. "Java developer at a product startup"
JD_MAX = 8000  # pasted job description, optional


def hr_fallback_questions(role: str, has_resume: bool, has_jd: bool) -> list[str]:
    """A fixed HR round that still names the student's role (and resume / JD when given)."""
    project = (
        "Pick one project from your resume. What was your part, and what was the hardest problem you solved?"
        if has_resume
        else "Tell me about a project you worked on in college. What was your part, and what was the hardest problem?"
    )
    fit = (
        f"Looking at the job description for this {role} role, which requirement do you match best, and which one would you need to learn?"
        if has_jd
        else f"What do you think a {role} does day to day, and why does that suit you?"
    )
    return [
        "Tell me about yourself, starting from your education and what you have worked on.",
        f"Why do you want to work as a {role}?",
        project,
        fit,
        "Tell me about a time you worked in a team and something went wrong. What did you do?",
        "What is one weakness you are working on, and how?",
        "Where do you see yourself in the next three years, and why should we hire you?",
    ][:QUESTIONS_PER_INTERVIEW]
