"""Articula Proficiency Score (APS) calculation — pure functions."""

from dataclasses import dataclass

from app.domain.catalog import APS_MAX, DIMENSION_MAX, DIMENSIONS, MODULES_BY_KEY, level_for


@dataclass(frozen=True, slots=True)
class ApsResult:
    total: int
    dimensions: dict[str, int]  # each 0..150
    level: str
    cefr: str


def compute_aps(item_results: list[tuple[str, int, dict[str, int]]]) -> ApsResult:
    """item_results: (module_key, overall_score_0_100, dimension_scores_0_100).

    Each dimension is the mean of every contributing item's score for that dimension
    (falling back to the item's overall score), scaled to 0..150. Dimensions with no
    contributing items score 0, so skipping modules lowers the result.
    """
    buckets: dict[str, list[int]] = {d.value: [] for d in DIMENSIONS}
    for module_key, overall, dims in item_results:
        module = MODULES_BY_KEY.get(module_key)
        if module is None:
            continue
        for dimension in module.dimensions:
            buckets[dimension.value].append(dims.get(dimension.value, overall))

    scaled = {
        name: round((sum(values) / len(values)) / 100 * DIMENSION_MAX) if values else 0
        for name, values in buckets.items()
    }
    total = min(APS_MAX, sum(scaled.values()))
    level, cefr = level_for(total)
    return ApsResult(total=total, dimensions=scaled, level=level, cefr=cefr)
