"""RCI calculation: half communication (module practice + module tests), half placement."""

from dataclasses import replace
from datetime import UTC, datetime, timedelta

from app.content.catalog_defaults import DEFAULT_MODULES
from app.domain.catalog import (
    COMMUNICATION_MAX,
    DIMENSION_MAX,
    PLACEMENT_MAX,
    RCI_MAX,
    Dimension,
    level_for,
)
from app.modules.rci.calculator import (
    ModuleEvidence,
    PlacementEvidence,
    communication_score,
    compute_rci,
    module_dimension,
    placement_score,
)
from app.modules.rci.service import latest_scores, module_evidence

MODULES = list(DEFAULT_MODULES)


def _all(percent: float, test: float | None = None) -> dict[str, ModuleEvidence]:
    return {m.key: ModuleEvidence(answers=[(percent, {})] * 10, best_test=test) for m in MODULES}


def test_halves_add_up_to_max() -> None:
    assert COMMUNICATION_MAX + PLACEMENT_MAX == RCI_MAX


def test_perfect_learner_reaches_max() -> None:
    result = compute_rci(_all(100, 100), MODULES, PlacementEvidence([100, 100], [100]))
    assert result.total == RCI_MAX
    assert (result.communication, result.placement) == (COMMUNICATION_MAX, PLACEMENT_MAX)
    assert result.cefr == "C2"


def test_nothing_done_scores_zero() -> None:
    result = compute_rci({}, MODULES, PlacementEvidence())
    assert result.total == 0
    assert result.parts == {"interviews": None, "tests": None}


def test_each_half_is_worth_half() -> None:
    only_comm = compute_rci(_all(100, 100), MODULES, PlacementEvidence())
    only_place = compute_rci({}, MODULES, PlacementEvidence([100], [100]))
    assert only_comm.total == COMMUNICATION_MAX
    assert only_place.total == PLACEMENT_MAX


def test_module_blends_practice_and_best_test() -> None:
    ev = ModuleEvidence(answers=[(60, {}), (80, {})], best_test=90)
    assert module_dimension(ev, "grammar") == 0.5 * 70 + 0.5 * 90
    assert module_dimension(ModuleEvidence(best_test=85), "grammar") == 85
    assert module_dimension(ModuleEvidence(answers=[(40, {})]), "grammar") == 40
    assert module_dimension(ModuleEvidence(), "grammar") == 0


def test_ai_dimension_marks_beat_the_overall_percent() -> None:
    ev = ModuleEvidence(answers=[(80, {"fluency": 50}), (80, {})])
    assert module_dimension(ev, "fluency") == 65
    assert module_dimension(ev, "grammar") == 80


def test_unfed_dimension_is_left_out_not_zero() -> None:
    """A dimension no published module feeds must not drag the score down."""
    grammar = replace(MODULES[0], key="grammar", dimensions=(Dimension.GRAMMAR,))
    score, dims = communication_score({"grammar": ModuleEvidence(best_test=100)}, [grammar])
    assert dims == {"grammar": DIMENSION_MAX}
    assert score == COMMUNICATION_MAX


def test_unpractised_module_counts_as_zero() -> None:
    a = replace(MODULES[0], key="a", dimensions=(Dimension.GRAMMAR,))
    b = replace(MODULES[0], key="b", dimensions=(Dimension.GRAMMAR,))
    score, dims = communication_score({"a": ModuleEvidence(best_test=100)}, [a, b])
    assert dims["grammar"] == DIMENSION_MAX // 2
    assert score == COMMUNICATION_MAX // 2


def test_placement_averages_the_sources_present() -> None:
    assert placement_score(PlacementEvidence([80, 60], []))[0] == round(0.7 * PLACEMENT_MAX)
    score, parts = placement_score(PlacementEvidence([80], [40]))
    assert score == round(0.6 * PLACEMENT_MAX)
    assert parts == {"interviews": 80, "tests": 40}


def test_scores_are_clamped() -> None:
    result = compute_rci(_all(10_000, 500), MODULES, PlacementEvidence([900], [-50]))
    assert result.total <= RCI_MAX
    assert all(0 <= v <= DIMENSION_MAX for v in result.dimensions.values())


def test_unknown_modules_are_ignored() -> None:
    result = compute_rci({"deleted": ModuleEvidence(best_test=100)}, MODULES, PlacementEvidence())
    assert result.communication == 0


def test_evidence_from_stored_docs() -> None:
    recent = {"grammar": [{"percent": 50, "dims": None}, {"percent": 70, "dims": {"grammar": 90}}]}
    progress = {"grammar": {"best_assessment_score": 85}, "essay": {"best_assessment_score": None}}
    ev = module_evidence(recent, progress)
    assert ev["grammar"].answers == [(50, {}), (70, {"grammar": 90})]
    assert ev["grammar"].best_test == 85
    assert ev["essay"].answers == [] and ev["essay"].best_test is None


def test_latest_scores_merges_interviews_and_discussions() -> None:
    now = datetime.now(UTC)
    interviews = [(now - timedelta(days=1), 70.0), (now - timedelta(days=5), 10.0)]
    discussions = [(now, 90.0), (now - timedelta(days=3), 50.0)]
    assert latest_scores(interviews, discussions, limit=3) == [90.0, 70.0, 50.0]


def test_level_bands_are_ordered() -> None:
    assert level_for(0)[1] == "A1"
    assert level_for(945)[1] == "C1"
    assert level_for(RCI_MAX)[1] == "C2"
