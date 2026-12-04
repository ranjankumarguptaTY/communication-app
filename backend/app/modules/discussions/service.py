"""AI group discussion: three AI participants and a moderator with one student.

The GD agent (`discussions/agent.py`) writes the moderator's and participants'
lines for the speakers chosen here, and scores the student at the end. When it
cannot be reached: Claude, then canned lines and the offline score.
"""

import random
import re
from typing import Any

from app.ai import client as ai
from app.ai.prompts import GD_PARTICIPANTS_SYSTEM, gd_turn_prompt
from app.ai.schemas import GDCriterion, GDEvaluation, GDReplies
from app.core.errors import NotFoundError, ValidationAppError
from app.core.pagination import Page, PageParams
from app.db.utils import to_object_id, utcnow
from app.modules.analytics import pillars
from app.modules.discussions import agent, evaluation, repository
from app.modules.discussions.schemas import (
    CriterionOut,
    DiscussionOptionsOut,
    DiscussionOut,
    DiscussionSummaryOut,
    LineOut,
    ParticipantOut,
    StartDiscussionIn,
    TopicOut,
    TurnIn,
)
from app.modules.discussions.topics import (
    CLOSING,
    CUSTOM_TOPIC_MAX,
    MAX_LINES,
    MAX_STUDENT_TURNS,
    MODERATOR,
    PARTICIPANTS,
    STUDENT,
    TOPICS,
    fallback_lines,
    opening,
)

_PARTICIPANTS_OUT = [ParticipantOut(key=k, name=n, stance=s) for k, (n, s, _) in PARTICIPANTS.items()]
MAX_LINE_CHARS = 600


def options() -> DiscussionOptionsOut:
    return DiscussionOptionsOut(
        topics=[TopicOut(key=k, title=t, category=c) for k, (t, c) in TOPICS.items()],
        participants=_PARTICIPANTS_OUT,
        max_turns=MAX_STUDENT_TURNS,
        custom_topic_max=CUSTOM_TOPIC_MAX,
    )


def to_out(doc: dict[str, Any]) -> DiscussionOut:
    return DiscussionOut(
        id=str(doc["_id"]),
        topic=doc["topic"],
        status=doc["status"],
        participants=_PARTICIPANTS_OUT,
        lines=[LineOut(speaker=l["speaker"], text=l["text"]) for l in doc["lines"]],
        student_turns=doc.get("student_turns", 0),
        max_turns=MAX_STUDENT_TURNS,
        overall_score=doc.get("overall_score"),
        criteria=[CriterionOut.model_validate(c) for c in doc.get("criteria", [])],
        summary=doc.get("summary"),
        strengths=doc.get("strengths", []),
        improvements=doc.get("improvements", []),
        created_at=doc["created_at"],
    )


async def start(user: dict[str, Any], body: StartDiscussionIn, course: str | None = None) -> DiscussionOut:
    """`course`: the course the student is working in; analytics group the result by it."""
    if body.topic_key:
        if body.topic_key not in TOPICS:
            raise ValidationAppError("Unknown topic.")
        topic = TOPICS[body.topic_key][0]
    else:
        topic = " ".join((body.custom_topic or "").split())[:CUSTOM_TOPIC_MAX]
    doc = await repository.insert(
        {
            "user_id": user["_id"],
            "topic_key": body.topic_key,
            "topic": topic,
            "course": course,
            "status": "in_progress",
            "student_turns": 0,
            "lines": [{"speaker": MODERATOR, "text": await _opening(topic)}],
        }
    )
    return to_out(doc)


def on_topic(text: str, topic: str) -> bool:
    """True when the line names the topic: most of the topic's longer words appear in it."""
    words = {w for w in re.findall(r"[a-z0-9-]+", topic.lower()) if len(w) > 3}
    said = set(re.findall(r"[a-z0-9-]+", text.lower()))
    return not words or len(words & said) * 2 >= len(words)


async def _opening(topic: str) -> str:
    """The agent's opening when it states this topic (it has opened on another one); else ours."""
    lines = await agent.speak(topic, [], [MODERATOR])
    if lines and on_topic(lines[0]["text"], topic):
        return lines[0]["text"][:MAX_LINE_CHARS]
    return opening(topic)


def _speakers(lines: list[dict[str, Any]], count: int) -> list[str]:
    """Who answers next: `count` different participants, not opening with the last one who spoke."""
    last = next((l["speaker"] for l in reversed(lines) if l["speaker"] in PARTICIPANTS), None)
    order = random.sample(list(PARTICIPANTS), k=len(PARTICIPANTS))
    if order[0] == last:
        order.append(order.pop(0))
    return order[:count]


async def _load(user: dict[str, Any], discussion_id: str) -> dict[str, Any]:
    doc = await repository.get_for_user(to_object_id(discussion_id, "Discussion"), user["_id"])
    if doc is None:
        raise NotFoundError("Discussion not found.")
    return doc


async def _replies(topic: str, lines: list[dict[str, Any]], count: int) -> list[dict[str, str]]:
    """`count` lines from different AI participants: the GD agent, then Claude, then canned lines."""
    speakers = _speakers(lines, count)
    written = [{**l, "text": l["text"][:MAX_LINE_CHARS]} for l in await agent.speak(topic, lines, speakers)]
    if len(written) >= count:
        return written[:count]
    taken = {l["speaker"] for l in written}
    return written + await _claude_or_canned(topic, lines + written, count - len(written), taken)


async def _claude_or_canned(
    topic: str, lines: list[dict[str, Any]], count: int, taken_already: set[str]
) -> list[dict[str, str]]:
    roster = "\n".join(f"{k}: {n} - {s}" for k, (n, s, _) in PARTICIPANTS.items() if k not in taken_already)
    result = await ai.structured(
        GD_PARTICIPANTS_SYSTEM,
        gd_turn_prompt(topic, roster, evaluation.transcript_text(lines, last=20), count),
        GDReplies,
        max_tokens=1200,
    )
    replies: list[dict[str, str]] = []
    for line in result.lines if result else []:
        text = " ".join(line.text.split())[:MAX_LINE_CHARS]
        if (line.speaker in PARTICIPANTS and line.speaker not in taken_already and text
                and all(r["speaker"] != line.speaker for r in replies)):
            replies.append({"speaker": line.speaker, "text": text})
    if len(replies) < count:
        used = {l["text"] for l in lines}
        taken = {r["speaker"] for r in replies} | taken_already
        for speaker, text in fallback_lines(used, len(PARTICIPANTS)):
            if len(replies) < count and speaker not in taken:
                replies.append({"speaker": speaker, "text": text})
    return replies[:count]


async def turn(user: dict[str, Any], discussion_id: str, body: TurnIn) -> DiscussionOut:
    doc = await _load(user, discussion_id)
    if doc["status"] != "in_progress":
        raise ValidationAppError("This discussion has ended.")
    lines: list[dict[str, Any]] = doc["lines"]
    if len(lines) >= MAX_LINES:
        raise ValidationAppError("The discussion is long enough. End it to get your feedback.")
    spoken = " ".join(body.transcript.split())
    if spoken and doc.get("student_turns", 0) >= MAX_STUDENT_TURNS:
        raise ValidationAppError("You have used all your turns. End the discussion to get your feedback.")

    new: list[dict[str, Any]] = []
    if spoken:
        new.append({"speaker": STUDENT, "text": spoken, "duration_seconds": body.duration_seconds})
    count = 2 if not spoken else random.choice((1, 2))
    new.extend(await _replies(doc["topic"], lines + new, count))

    updated = await repository.append(doc["_id"], len(lines), new, student_turn=bool(spoken))
    if updated is None:
        raise ValidationAppError("The discussion moved on. Refresh and try again.")
    return to_out(updated)


async def finish(user: dict[str, Any], discussion_id: str) -> DiscussionOut:
    doc = await _load(user, discussion_id)
    if doc["status"] == "completed":
        return to_out(doc)
    if not any(l["speaker"] == STUDENT for l in doc["lines"]):
        raise ValidationAppError("Say something in the discussion before ending it.")
    ending: agent.Ending = "completed" if doc.get("student_turns", 0) >= MAX_STUDENT_TURNS else "submitted"
    result = await _score(doc["topic"], doc["lines"], ending)
    closing = await agent.speak(doc["topic"], doc["lines"], [MODERATOR], ending)
    fields = {
        "overall_score": result.overall_score,
        "criteria": [c.model_dump() for c in result.criteria],
        "summary": result.summary,
        "strengths": result.strengths,
        "improvements": result.improvements,
    }
    closing_text = closing[0]["text"][:MAX_LINE_CHARS] if closing else CLOSING
    finished = await repository.finish(doc["_id"], {"speaker": MODERATOR, "text": closing_text}, fields)
    await pillars.record_rows([pillars.discussion_row(doc, user, result.overall_score, result.summary, utcnow())])
    return to_out(finished or await _load(user, discussion_id))


async def _score(topic: str, lines: list[dict[str, Any]], ending: agent.Ending) -> GDEvaluation:
    """The GD agent's result when it scored every criterion; otherwise Claude, then offline."""
    result = await agent.final(topic, lines, ending)
    if result is not None and result.overall is not None:
        by_name = {agent.CRITERION_NAMES.get(c.name.strip().lower(), ""): c for c in result.criteria}
        criteria = [
            GDCriterion(name=name, score=c.score, comment=" ".join(c.reason.split())[:300])
            for name in evaluation.CRITERIA
            if (c := by_name.get(name)) is not None and c.score is not None
        ]
        if len(criteria) == len(evaluation.CRITERIA):
            return GDEvaluation(
                overall_score=result.overall, criteria=criteria, summary=" ".join(result.summary.split())[:800],
                strengths=result.strengths, improvements=result.improvements,
            )
    return await evaluation.evaluate(topic, lines)


async def get(user: dict[str, Any], discussion_id: str) -> DiscussionOut:
    return to_out(await _load(user, discussion_id))


async def history(user: dict[str, Any], params: PageParams) -> Page[DiscussionSummaryOut]:
    docs, total = await repository.page_for_user(user["_id"], params.skip, params.size)
    items = [
        DiscussionSummaryOut(
            id=str(d["_id"]), topic=d["topic"], status=d["status"],
            overall_score=d.get("overall_score"), created_at=d["created_at"],
        )
        for d in docs
    ]
    return Page[DiscussionSummaryOut].build(items, total, params)
