"""Rhetora Communication Index (RCI) calculation - pure functions.

RCI (0-1200) = communication (0-600) + placement (0-600).

Communication comes from the learner's own module work, not from one sitting:
each published module scores a blend of recent practice (the last
ACCURACY_WINDOW answers) and the best module test. Each module feeds the
dimensions an admin configured for it; AI-scored answers bring their own
per-dimension marks, rule-scored ones count their overall percent. A dimension
that no published module feeds is left out instead of scoring 0.

Placement is the mean of the sources the learner has: recent interview prep
(AI HR interviews and group discussions) and recent assigned tests.
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field

from app.domain.catalog import (
    COMMUNICATION_MAX,
    DIMENSION_MAX,
    DIMENSIONS,
    PLACEMENT_MAX,
    PRACTICE_WEIGHT,
    RCI_MAX,
    ModuleDef,
    level_for,
)


@dataclass(frozen=True, slots=True)
class ModuleEvidence:
    """What one module has to go on: recent practice answers and the best module test."""

    answers: Sequence[tuple[float, Mapping[str, float]]] = ()  # (percent, AI dimension marks)
    best_test: float | None = None


@dataclass(frozen=True, slots=True)
class PlacementEvidence:
    interview_scores: Sequence[float] = ()  # interviews and group discussions, 0-100
    test_percents: Sequence[float] = ()  # assigned tests, 0-100


@dataclass(frozen=True, slots=True)
class RciResult:
    total: int
    communication: int  # 0..COMMUNICATION_MAX
    placement: int  # 0..PLACEMENT_MAX
    dimensions: dict[str, int]  # each 0..DIMENSION_MAX; only dimensions a module feeds
    level: str
    cefr: str
    parts: dict[str, int | None] = field(default_factory=dict)  # 0-100 per placement source


def _pct(value: float) -> float:
    return max(0.0, min(100.0, float(value)))


def _mean(values: Sequence[float]) -> float | None:
    return sum(values) / len(values) if values else None


def module_dimension(evidence: ModuleEvidence, dimension: str) -> float:
    """One module's 0-100 score on one dimension."""
    practice = _mean([_pct(dims.get(dimension, percent)) for percent, dims in evidence.answers])
    test = _pct(evidence.best_test) if evidence.best_test is not None else None
    if practice is None and test is None:
        return 0.0
    if practice is None:
        return test or 0.0
    if test is None:
        return practice
    return PRACTICE_WEIGHT * practice + (1 - PRACTICE_WEIGHT) * test


def communication_score(
    evidence: Mapping[str, ModuleEvidence], modules: Sequence[ModuleDef]
) -> tuple[int, dict[str, int]]:
    """(0..COMMUNICATION_MAX, dimension -> 0..DIMENSION_MAX) over the given (published) modules."""
    buckets: dict[str, list[float]] = {}
    for module in modules:
        ev = evidence.get(module.key, ModuleEvidence())
        for dimension in module.dimensions:
            buckets.setdefault(dimension.value, []).append(module_dimension(ev, dimension.value))
    means = {d.value: sum(buckets[d.value]) / len(buckets[d.value]) for d in DIMENSIONS if buckets.get(d.value)}
    if not means:
        return 0, {}
    overall = sum(means.values()) / len(means)
    dimensions = {name: round(value / 100 * DIMENSION_MAX) for name, value in means.items()}
    return round(overall / 100 * COMMUNICATION_MAX), dimensions


def placement_score(evidence: PlacementEvidence) -> tuple[int, dict[str, int | None]]:
    """(0..PLACEMENT_MAX, source -> 0-100 or None when the learner has none)."""
    interviews = _mean([_pct(s) for s in evidence.interview_scores])
    tests = _mean([_pct(p) for p in evidence.test_percents])
    present = [v for v in (interviews, tests) if v is not None]
    parts = {
        "interviews": round(interviews) if interviews is not None else None,
        "tests": round(tests) if tests is not None else None,
    }
    if not present:
        return 0, parts
    return round(sum(present) / len(present) / 100 * PLACEMENT_MAX), parts


def compute_rci(
    evidence: Mapping[str, ModuleEvidence],
    modules: Sequence[ModuleDef],
    placement: PlacementEvidence,
) -> RciResult:
    communication, dimensions = communication_score(evidence, modules)
    placed, parts = placement_score(placement)
    total = min(RCI_MAX, communication + placed)
    level, cefr = level_for(total)
    return RciResult(
        total=total, communication=communication, placement=placed,
        dimensions=dimensions, level=level, cefr=cefr, parts=parts,
    )
