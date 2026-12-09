from __future__ import annotations

import math

import pytest

from loglab.metrics import (
    ULP_BUCKETS,
    float_to_ordered,
    is_near_one,
    ulp_bucket,
    ulp_distance,
    ulp_histogram,
)


def test_adjacent_doubles_have_distance_one() -> None:
    one = 1.0
    assert ulp_distance(one, math.nextafter(one, 2.0)) == 1
    assert ulp_distance(one, math.nextafter(one, 0.0)) == 1
    assert ulp_distance(-1.0, math.nextafter(-1.0, -math.inf)) == 1
    assert ulp_distance(one, one) == 0


def test_distance_is_symmetric() -> None:
    pairs = [(0.1, 0.2), (-3.0, 7.0), (1e-300, 1e300), (0.0, 5e-324)]
    for a, b in pairs:
        assert ulp_distance(a, b) == ulp_distance(b, a)


def test_signed_zero_is_normalized() -> None:
    assert ulp_distance(0.0, -0.0) == 0
    assert float_to_ordered(0.0) == float_to_ordered(-0.0)


def test_ordered_mapping_is_monotonic() -> None:
    values = [
        -float.fromhex("0x1.fffffffffffffp+1023"),
        -1e300,
        -1.0,
        -0.0,
        0.0,
        5e-324,
        1.0,
        1e300,
        float.fromhex("0x1.fffffffffffffp+1023"),
    ]
    ordered = [float_to_ordered(value) for value in values]
    assert ordered == sorted(ordered)
    assert ordered[3] == ordered[4]


def test_buckets_and_histogram() -> None:
    distances = [0, 1, 2, 3, 4, 5, 8, 9, 16, 17, 64, 65, 1000]
    histogram = ulp_histogram(distances)
    assert tuple(histogram) == ULP_BUCKETS
    assert histogram == {
        "0": 1,
        "1": 1,
        "2": 1,
        "3-4": 2,
        "5-8": 2,
        "9-16": 2,
        "17-64": 2,
        "65+": 2,
    }
    assert ulp_bucket(0) == "0"
    assert ulp_bucket(65) == "65+"


def test_near_one_bucket() -> None:
    assert is_near_one(1.0)
    assert is_near_one(1.0 + 1e-8)
    assert is_near_one(1.0 - 1e-8)
    assert not is_near_one(1.0 + 2.1e-6)
    assert not is_near_one(0.5)


@pytest.mark.parametrize("value", [float("nan"), float("inf"), -float("inf")])
def test_ordered_mapping_rejects_non_finite(value: float) -> None:
    with pytest.raises(ValueError):
        float_to_ordered(value)
    with pytest.raises(ValueError):
        ulp_distance(value, 1.0)


def test_histogram_rejects_negative_distance() -> None:
    with pytest.raises(ValueError):
        ulp_histogram([-1])
