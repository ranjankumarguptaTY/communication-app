"""GD topics, the AI participants and their offline lines.

Topics are a fixed practice bank (like interview roles); students may also
type their own topic.
"""

import random

MAX_STUDENT_TURNS = 6
MAX_LINES = 40
CUSTOM_TOPIC_MAX = 150

TOPICS: dict[str, tuple[str, str]] = {
    "ai_jobs": ("Will AI create more jobs than it destroys?", "Technology"),
    "wfh": ("Work from home is here to stay", "Workplace"),
    "social_media": ("Social media does more harm than good to students", "Society"),
    "online_education": ("Online education can replace classroom learning", "Education"),
    "ev": ("India should move fully to electric vehicles by 2035", "Environment"),
    "startups_vs_mnc": ("Freshers should join a startup rather than an MNC", "Career"),
    "cashless": ("A cashless economy is good for India", "Economy"),
    "four_day_week": ("A four-day work week would make companies more productive", "Workplace"),
    "privacy": ("Privacy is the price we pay for free apps", "Technology"),
    "exams": ("Marks are not a true measure of a student's ability", "Education"),
    "plastic_ban": ("A complete ban on single-use plastic is practical", "Environment"),
    "sports_careers": ("Sport deserves the same respect as academics as a career", "Society"),
}

# key -> (name, stance shown to the student, the GD agent's role: for / against / neutral)
PARTICIPANTS: dict[str, tuple[str, str, str]] = {
    "aarav": ("Aarav", "Argues for the motion with practical examples.", "for"),
    "meera": ("Meera", "Argues against the motion and questions assumptions.", "against"),
    "kabir": ("Kabir", "Stays balanced, brings facts and figures, and looks for middle ground.", "neutral"),
}

MODERATOR = "moderator"
STUDENT = "you"


def opening(topic: str) -> str:
    return (
        f"Good morning, everyone. Today's topic is: '{topic}'. Anyone may begin. "
        "Please let each other finish, and try to reach a conclusion together."
    )


CLOSING = "Thank you, everyone. Time is up, so let's end the discussion here."

_FALLBACK: dict[str, list[str]] = {
    "aarav": [
        "I'd like to support this. If we look around us, the change is already visible, and people who adapt early benefit the most.",
        "Building on that point, I think the advantages clearly outweigh the problems, as long as we plan the transition properly.",
        "Let me give an example. Many companies in our cities have already tried this, and the results have been mostly positive.",
        "I agree there are challenges, but every big change has them. The question is whether the long-term benefit is worth it, and I believe it is.",
    ],
    "meera": [
        "I see it differently. We are assuming this works the same for everyone, but in smaller towns the reality is very different.",
        "That sounds good in theory, but who bears the cost? Often it is the people with the least say in the decision.",
        "I'd like to question the point that was just made. Do we have evidence, or is it what we hope will happen?",
        "I'm not against change, but rushing it without preparing people could do more harm than good.",
    ],
    "kabir": [
        "Both sides have a point. Maybe the answer is not yes or no, but how and how fast.",
        "If we look at the numbers, the picture is mixed: some groups gain a lot, others lose out, at least in the short term.",
        "Could we agree that it works where the infrastructure exists, and needs support where it doesn't?",
        "I'd like to hear more from everyone before we conclude. What would make this work in practice?",
    ],
}


def fallback_lines(used: set[str], count: int) -> list[tuple[str, str]]:
    """Canned lines from different participants, avoiding ones already said."""
    speakers = random.sample(list(PARTICIPANTS), k=min(count, len(PARTICIPANTS)))
    lines: list[tuple[str, str]] = []
    for key in speakers:
        fresh = [t for t in _FALLBACK[key] if t not in used] or _FALLBACK[key]
        lines.append((key, random.choice(fresh)))
    return lines
