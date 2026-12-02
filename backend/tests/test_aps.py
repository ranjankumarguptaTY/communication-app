"""APS calculation and content-bank integrity tests."""

from app.content import all_exercises
from app.domain.catalog import APS_MAX, DIMENSIONS, MODULE_KEYS, MODULES, level_for
from app.modules.aps.calculator import compute_aps
from app.modules.practice.exercises import sanitize


def _perfect_items() -> list[tuple[str, int, dict[str, int]]]:
    return [(m.key, 100, {d.value: 100 for d in m.dimensions}) for m in MODULES]


def test_perfect_run_reaches_max_score() -> None:
    result = compute_aps(_perfect_items())
    assert result.total == APS_MAX
    assert result.cefr == "C2"
    assert set(result.dimensions) == {d.value for d in DIMENSIONS}


def test_zero_run_scores_zero() -> None:
    items = [(m.key, 0, {d.value: 0 for d in m.dimensions}) for m in MODULES]
    assert compute_aps(items).total == 0


def test_partial_run_is_capped_by_missing_dimensions() -> None:
    only_grammar = [("grammar", 100, {"grammar": 100})]
    result = compute_aps(only_grammar)
    assert 0 < result.total < APS_MAX
    assert result.dimensions["fluency"] == 0


def test_score_never_exceeds_max() -> None:
    inflated = [(m.key, 100, {d.value: 10_000 for d in m.dimensions}) for m in MODULES]
    assert compute_aps(inflated).total <= APS_MAX


def test_level_bands_are_ordered() -> None:
    assert level_for(0)[1] == "A1"
    assert level_for(945)[1] == "C1"
    assert level_for(APS_MAX)[1] == "C2"


def test_every_module_has_exercises() -> None:
    by_module: dict[str, int] = {}
    for item in all_exercises():
        by_module[item["module"]] = by_module.get(item["module"], 0) + 1
    for key in MODULE_KEYS:
        assert by_module.get(key, 0) >= 3, f"{key} needs at least 3 exercises"


def test_exercise_keys_are_unique() -> None:
    keys = [item["key"] for item in all_exercises()]
    assert len(keys) == len(set(keys))


def test_sanitized_exercises_never_leak_answers() -> None:
    for index, item in enumerate(all_exercises()):
        payload = sanitize({**item, "_id": index}).model_dump()
        blob = repr(payload)
        assert "answer_index" not in blob, item["key"]
        assert "'answer'" not in blob, item["key"]
        assert "explanation" not in blob, item["key"]


def test_jumbled_tokens_are_shuffled_but_complete() -> None:
    for item in all_exercises():
        if item["module"] != "jumbled_sentences":
            continue
        tokens = sanitize({**item, "_id": 1}).data["tokens"]
        expected = item["data"]["answer"].rstrip(".?!").split()
        assert sorted(t.lower() for t in tokens) == sorted(t.lower() for t in expected)
        assert " ".join(tokens) != " ".join(expected)
