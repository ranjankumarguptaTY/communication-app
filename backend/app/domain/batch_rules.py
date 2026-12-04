"""Batch rules: which batch a new student joins, from their branch and pass-out year.

A batch may carry a rule - a branch, a pass-out year, or both. A new student
(self-registered, or onboarded without a batch) is matched against the rules of
their organisation's batches:

- the most specific matching rules win (branch and year beats branch only or year only);
- exactly one winner: the student joins it;
- several winners (Section A and Section B of the same branch and year): the
  student joins none and waits, with those batches as the choices, until staff
  place them;
- no match: the student stays without a batch, as before.
"""

from dataclasses import dataclass, field
from typing import Any

from bson import ObjectId

from app.domain.branches import key as branch_key


@dataclass(frozen=True)
class Placement:
    """Where a student goes: one batch, or a choice staff must make."""

    join: ObjectId | None = None
    choices: list[ObjectId] = field(default_factory=list)


def rule_of(group: dict[str, Any]) -> dict[str, Any] | None:
    rule = group.get("rule")
    if not rule or (rule.get("branch_key") is None and rule.get("passout_year") is None):
        return None
    return rule


def matches(rule: dict[str, Any], branch: str | None, year: int | None) -> bool:
    if rule.get("branch_key") is not None and (not branch or branch_key(branch) != rule["branch_key"]):
        return False
    return rule.get("passout_year") is None or rule["passout_year"] == year


def specificity(rule: dict[str, Any]) -> int:
    return int(rule.get("branch_key") is not None) + int(rule.get("passout_year") is not None)


def place(groups: list[dict[str, Any]], branch: str | None, year: int | None) -> Placement:
    """Decide from the organisation's batches that carry a rule."""
    hits = [(specificity(r), g["_id"]) for g in groups if (r := rule_of(g)) and matches(r, branch, year)]
    if not hits:
        return Placement()
    best = max(score for score, _ in hits)
    winners = [group_id for score, group_id in hits if score == best]
    return Placement(join=winners[0]) if len(winners) == 1 else Placement(choices=winners)
