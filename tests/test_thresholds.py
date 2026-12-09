from __future__ import annotations

from loglab.thresholds import (
    DECLARED_THRESHOLDS,
    NEAR_ONE_ABS,
    all_passed,
    evaluate_criteria,
)


def _summary(**overrides):
    summary = {
        "series": {
            "worst_ulp_non_near_one": 2,
            "near_one_worst_abs_error": 1e-17,
        },
        "cordic": {"worst_abs_error": 2e-16},
        "table": {"worst_abs_error": 2.7e-6},
    }
    for name, values in overrides.items():
        summary[name].update(values)
    return summary


def test_thresholds_are_pinned() -> None:
    assert NEAR_ONE_ABS == 1e-6
    assert DECLARED_THRESHOLDS["series"]["limit"] == 8.0
    assert DECLARED_THRESHOLDS["series"]["secondary_limit"] == 1e-15
    assert DECLARED_THRESHOLDS["cordic"]["limit"] == 1e-15
    assert DECLARED_THRESHOLDS["table"]["limit"] == 4e-6


def test_all_criteria_pass() -> None:
    criteria = evaluate_criteria(_summary())
    assert set(criteria) == {"series", "cordic", "table"}
    assert all(entry["passed"] for entry in criteria.values())
    assert all_passed(criteria)


def test_primary_failure_is_reported() -> None:
    criteria = evaluate_criteria(_summary(table={"worst_abs_error": 5e-6}))
    assert criteria["table"]["passed"] is False
    assert criteria["series"]["passed"] is True
    assert not all_passed(criteria)


def test_series_secondary_failure_is_reported() -> None:
    criteria = evaluate_criteria(_summary(series={"near_one_worst_abs_error": 2e-15}))
    assert criteria["series"]["secondary"]["passed"] is False
    assert criteria["series"]["passed"] is False


def test_only_selected_algorithms_have_criteria() -> None:
    criteria = evaluate_criteria({"series": _summary()["series"]})
    assert set(criteria) == {"series"}
    assert all_passed(criteria)
