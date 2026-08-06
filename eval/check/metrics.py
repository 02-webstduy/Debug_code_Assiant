from __future__ import annotations

from eval.check.base import CheckResult


DEFAULT_WEIGHTS = {
    "finished": 0.30,
    "step_bounds": 0.20,
    "expected_tools": 0.25,
    "forbidden_tools": 0.15,
    "must_mention": 0.10,
}


def overall_score(
    checks: list[CheckResult],
    weights: dict[str, float] | None = None,
) -> float:
    if not checks:
        return 0.0

    active_weights = weights or DEFAULT_WEIGHTS
    weighted_sum = 0.0
    total_weight = 0.0

    for check in checks:
        weight = active_weights.get(check.name, 1.0)
        weighted_sum += check.score * weight
        total_weight += weight

    if total_weight == 0:
        return 0.0
    return round(weighted_sum / total_weight, 4)


def passed(checks: list[CheckResult]) -> bool:
    return all(check.passed for check in checks)
