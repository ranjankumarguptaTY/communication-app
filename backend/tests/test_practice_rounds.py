"""Practice rounds: no question repeats until the student has answered every one."""

from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from bson import ObjectId

from app.modules.practice import rounds

Q = [ObjectId() for _ in range(4)]
T0 = datetime(2026, 1, 1, tzinfo=UTC)


class FakeBank:
    """Questions Q, answers with times, one round start; stands in for the repositories."""

    def __init__(self, answered: list[ObjectId], start: datetime | None = None) -> None:
        self.answers = [(q, T0 + timedelta(minutes=i)) for i, q in enumerate(answered)]
        self.start = start
        self.rounds_started = 0

    async def sample(self, query: dict[str, Any], count: int, exclude: list[ObjectId] | None = None) -> list[dict[str, Any]]:
        left = [q for q in Q if q not in (exclude or [])]
        return [{"_id": left[0]}] if left else []

    async def answered_since(self, user_id: ObjectId, key: str, since: datetime | None) -> list[ObjectId]:
        return list(dict.fromkeys(q for q, at in self.answers if since is None or at >= since))

    async def round_start(self, user_id: ObjectId, scope: str, key: str) -> datetime | None:
        return self.start

    async def start_round(self, user_id: ObjectId, scope: str, key: str) -> None:
        self.rounds_started += 1
        self.start = T0 + timedelta(days=1)


@pytest.fixture
def bank(monkeypatch: pytest.MonkeyPatch) -> FakeBank:
    fake = FakeBank([])
    monkeypatch.setattr(rounds.questions_repo, "sample", fake.sample)
    monkeypatch.setattr(rounds.practice_repo, "round_start", fake.round_start)
    monkeypatch.setattr(rounds.practice_repo, "start_round", fake.start_round)
    return fake


async def _pick(bank: FakeBank, recent: list[ObjectId] | None = None, skipped: list[ObjectId] | None = None) -> ObjectId | None:
    q = await rounds.pick(ObjectId(), "practice", "grammar", [{}], bank.answered_since, recent or [], skipped or [])
    return q["_id"] if q else None


async def test_never_repeats_inside_a_round(bank: FakeBank) -> None:
    bank.answers = [(Q[0], T0), (Q[1], T0), (Q[2], T0)]
    assert await _pick(bank) == Q[3]
    assert bank.rounds_started == 0


async def test_skipped_question_waits_until_nothing_else_is_left(bank: FakeBank) -> None:
    bank.answers = [(Q[0], T0), (Q[1], T0)]
    assert await _pick(bank, skipped=[Q[2]]) == Q[3]
    bank.answers.append((Q[3], T0))
    assert await _pick(bank, skipped=[Q[2]]) == Q[2]  # only the skipped one is left in the round
    assert bank.rounds_started == 0


async def test_skipped_questions_come_back_oldest_first(bank: FakeBank, monkeypatch: pytest.MonkeyPatch) -> None:
    bank.answers = [(Q[0], T0), (Q[1], T0)]

    async def last_left(query: dict[str, Any], count: int, exclude: list[ObjectId] | None = None) -> list[dict[str, Any]]:
        left = [q for q in Q if q not in (exclude or [])]
        return [{"_id": left[-1]}] if left else []  # a random pick could land on any of them

    monkeypatch.setattr(rounds.questions_repo, "sample", last_left)
    assert await _pick(bank, skipped=[Q[3], Q[2]]) == Q[3]  # both skipped: the one skipped first returns


async def test_new_round_once_every_question_is_answered(bank: FakeBank) -> None:
    bank.answers = [(q, T0) for q in Q]
    assert await _pick(bank, recent=[Q[0]]) == Q[1]  # repeats allowed again, not the one just answered
    assert bank.rounds_started == 1


async def test_answers_before_the_round_started_do_not_count(bank: FakeBank) -> None:
    bank.answers = [(q, T0) for q in Q]
    bank.start = T0 + timedelta(hours=1)
    assert await _pick(bank) == Q[0]
    assert bank.rounds_started == 0


async def test_empty_module_starts_no_round(bank: FakeBank, monkeypatch: pytest.MonkeyPatch) -> None:
    async def nothing(*_: Any, **__: Any) -> list[dict[str, Any]]:
        return []

    monkeypatch.setattr(rounds.questions_repo, "sample", nothing)
    assert await _pick(bank) is None
    assert bank.rounds_started == 0


def test_count_in_rounds() -> None:
    later = T0 + timedelta(days=2)
    rows = [("grammar", T0), ("grammar", later), ("reading", T0), ("writing", T0)]
    counts = rounds.count_in_rounds(rows, {"grammar": T0 + timedelta(days=1), "reading": T0})
    assert counts == {"grammar": 1, "reading": 1, "writing": 1}  # writing never had a round: all answers count


def test_skipped_ids_drop_junk() -> None:
    good = str(ObjectId())
    assert rounds.skipped_ids([good, "not-an-id", "$ne"]) == [ObjectId(good)]
