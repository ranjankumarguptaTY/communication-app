"""Rounds: no question comes back until the student has answered them all.

A round is every question of a practice module (or an IELTS section) answered
once. Inside a round the next question is always one the student has not
answered in it yet. When none is left, a new round starts and questions may
come back, never the one just answered first. Skipped questions stay out while
others remain (the client sends them, oldest first) and then return in turn.

Shared by module practice and IELTS prep; each passes the lookup of its own
answers (`answered_since`).
"""

from collections.abc import Awaitable, Callable
from datetime import datetime
from typing import Any, Literal

from bson import ObjectId

from app.modules.practice import repository as practice_repo
from app.modules.questions import repository as questions_repo

Scope = Literal["practice", "ielts"]
AnsweredSince = Callable[[ObjectId, str, datetime | None], Awaitable[list[ObjectId]]]

MAX_SKIPPED = 50  # skipped ids the client may send back


def skipped_ids(raw: list[str]) -> list[ObjectId]:
    """The client's skipped question ids; anything that is not an id is dropped."""
    return [ObjectId(s) for s in raw[:MAX_SKIPPED] if ObjectId.is_valid(s)]


def count_in_rounds(last_answered: list[tuple[str, datetime]], starts: dict[str, datetime]) -> dict[str, int]:
    """Different questions answered in each key's current round, from (key, last answered) pairs."""
    counts: dict[str, int] = {}
    for key, last in last_answered:
        start = starts.get(key)
        if start is None or last >= start:
            counts[key] = counts.get(key, 0) + 1
    return counts


async def answered_in_round(user_id: ObjectId, scope: Scope, key: str, answered_since: AnsweredSince) -> int:
    start = await practice_repo.round_start(user_id, scope, key)
    return len(await answered_since(user_id, key, start))


async def _first(queries: list[dict[str, Any]], excludes: list[list[ObjectId]]) -> dict[str, Any] | None:
    """The first random question found, trying each exclusion list over every query in order."""
    for exclude in excludes:
        for query in queries:
            picks = await questions_repo.sample(query, 1, exclude=exclude)
            if picks:
                return picks[0]
    return None


async def pick(
    user_id: ObjectId,
    scope: Scope,
    key: str,
    queries: list[dict[str, Any]],
    answered_since: AnsweredSince,
    recent: list[ObjectId],
    skipped: list[ObjectId],
) -> dict[str, Any] | None:
    """The next question. `queries` go from preferred (the student's level) to any.

    `recent` are the last few answered, kept away from the start of a new round.
    """
    start = await practice_repo.round_start(user_id, scope, key)
    done = await answered_since(user_id, key, start)
    # Not answered in this round and not skipped; else the oldest skipped one
    # (the client sends skips oldest first), so skipped questions come back in turn.
    question = await _first(queries, [done + skipped, done + skipped[1:], done])
    if question is not None or not done:
        return question  # None with nothing answered: the module has no questions
    # Every question of the round is answered: a new round, repeats allowed.
    await practice_repo.start_round(user_id, scope, key)
    return await _first(queries, [recent + skipped, recent, []])
