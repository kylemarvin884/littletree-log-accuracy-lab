from __future__ import annotations

import math
from decimal import Decimal, localcontext

import pytest

from loglab.reference import (
    REFERENCE_PRECISION,
    clear_cache,
    reference_log2,
    reference_rounded,
)


def test_known_values_are_correctly_rounded() -> None:
    assert reference_rounded(1.0) == 0.0
    assert reference_rounded(2.0) == 1.0
    assert reference_rounded(0.5) == -1.0
    assert reference_rounded(10.0) == 3.321928094887362
    assert reference_rounded(3.0) == 1.584962500721156
    assert reference_rounded(0.1) == -3.321928094887362


def test_known_decimal_prefix() -> None:
    text = str(reference_log2(10.0))
    assert text.startswith("3.32192809488736234787")


def test_powers_of_two_are_exact_integer_reference() -> None:
    for exponent in (-1074, -1023, -100, -1, 0, 1, 10, 100, 1023):
        value = math.ldexp(1.0, exponent)
        error = abs(reference_log2(value) - Decimal(exponent))
        assert error < Decimal("1e-45"), (exponent, error)


def test_near_one_matches_independent_series_expansion() -> None:
    delta = Decimal(2) ** -40
    with localcontext() as ctx:
        ctx.prec = 80
        expected = (delta - delta**2 / 2 + delta**3 / 3) / Decimal(2).ln()
    reference = reference_log2(1.0 + float(delta))
    assert abs(reference - expected) < Decimal("1e-45")


def test_smallest_subnormal_reference() -> None:
    value = math.ldexp(1.0, -1074)
    reference = reference_log2(value)
    assert abs(reference + Decimal(1074)) < Decimal("1e-45")
    assert math.isfinite(reference_rounded(value))


def test_large_finite_reference_rounds_to_1024() -> None:
    assert reference_rounded(float.fromhex("0x1.fffffffffffffp+1023")) == 1024.0


def test_rounded_matches_float_of_decimal() -> None:
    for value in (1e-300, 0.1, 0.75, 1.0, 1.5, 2.0, 1e300):
        assert reference_rounded(value) == float(reference_log2(value))


def test_decimal_to_float_uses_nearest_even() -> None:
    with localcontext() as ctx:
        ctx.prec = 80
        midpoint = Decimal(1) + Decimal(2) ** -53
    assert float(midpoint) == 1.0


def test_cache_is_used() -> None:
    clear_cache()
    first = reference_log2(1.25)
    second = reference_log2(1.25)
    assert first == second
    assert reference_log2.cache_info().hits >= 1
    clear_cache()


@pytest.mark.parametrize("value", [0.0, -1.0, float("nan"), float("inf"), -float("inf")])
def test_invalid_values_are_rejected(value: float) -> None:
    with pytest.raises(ValueError):
        reference_log2(value)
    with pytest.raises(ValueError):
        reference_rounded(value)


def test_reference_precision_is_at_least_50_digits() -> None:
    assert REFERENCE_PRECISION >= 50
