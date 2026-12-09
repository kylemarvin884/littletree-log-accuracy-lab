from __future__ import annotations

import math
from decimal import Decimal

import pytest

from loglab.algorithms import (
    ALGORITHMS,
    algorithm_names,
    get_algorithms,
    log2_cordic,
    log2_series,
    log2_table,
)
from loglab.metrics import is_near_one, ulp_distance
from loglab.reference import reference_log2, reference_rounded

REDUCED_LIMITS = {
    "series": Decimal("1e-15"),
    "cordic": Decimal("1e-15"),
    "table": Decimal("4e-6"),
}


def test_registry_order_and_selection() -> None:
    assert algorithm_names() == ("series", "cordic", "table")
    assert [algorithm.name for algorithm in get_algorithms()] == ["series", "cordic", "table"]
    assert [algorithm.name for algorithm in get_algorithms(["table", "table"])] == ["table"]
    with pytest.raises(ValueError):
        get_algorithms(["missing"])
    with pytest.raises(ValueError):
        get_algorithms([])


def test_powers_of_two_are_exact() -> None:
    for exponent in (-1074, -1023, -100, -1, 0, 1, 10, 100, 1023):
        value = math.ldexp(1.0, exponent)
        for algorithm in ALGORITHMS.values():
            assert algorithm.log2(value) == float(exponent), (algorithm.name, exponent)


def test_evaluate_is_consistent_with_public_log2() -> None:
    for value in (5e-324, 0.1, 0.75, 1.0, 1.5, 10.0, 1e300):
        for algorithm in ALGORITHMS.values():
            result, reduced, exponent = algorithm.evaluate(value)
            assert result == exponent + reduced
            assert result == algorithm.log2(value)
            assert math.isfinite(result)


def test_reduced_accuracy_on_spread_of_inputs() -> None:
    values = (5e-324, 0.1, 0.3, 0.7, 1.1, 1.7, 10.0, 1e300)
    for algorithm in ALGORITHMS.values():
        for value in values:
            _, reduced, exponent = algorithm.evaluate(value)
            expected = reference_log2(value) - Decimal(exponent)
            error = abs(Decimal(reduced) - expected)
            assert error <= REDUCED_LIMITS[algorithm.name], (
                algorithm.name,
                value,
                error,
            )


def test_series_ulp_and_table_full_error() -> None:
    values = (5e-324, 0.1, 0.3, 0.7, 1.1, 1.7, 10.0, 1e300)
    for value in values:
        series_result = log2_series(value)
        if not is_near_one(value):
            assert ulp_distance(series_result, reference_rounded(value)) <= 8
        table_result = log2_table(value)
        assert abs(Decimal(table_result) - reference_log2(value)) <= Decimal("4e-6")


def test_near_one_series_absolute_error() -> None:
    for value in (1.0 - 1e-8, 1.0, 1.0 + 1e-8):
        assert abs(Decimal(log2_series(value)) - reference_log2(value)) <= Decimal("1e-15")


def test_results_are_monotonic_on_separated_inputs() -> None:
    values = (
        1e-300,
        1e-100,
        1e-10,
        0.1,
        0.5,
        0.9,
        1.0,
        1.1,
        2.0,
        10.0,
        1e10,
        1e100,
        1e300,
    )
    for algorithm in ALGORITHMS.values():
        outputs = [algorithm.log2(value) for value in values]
        assert outputs == sorted(outputs), algorithm.name


def test_extreme_finite_inputs_are_finite() -> None:
    for value in (math.ldexp(1.0, -1074), float.fromhex("0x1.fffffffffffffp+1023")):
        for algorithm in ALGORITHMS.values():
            assert math.isfinite(algorithm.log2(value))


@pytest.mark.parametrize("log2_impl", [log2_series, log2_cordic, log2_table])
@pytest.mark.parametrize("value", [0.0, -1.0, float("nan"), float("inf"), -float("inf")])
def test_invalid_inputs_are_rejected(log2_impl, value: float) -> None:
    with pytest.raises(ValueError):
        log2_impl(value)
