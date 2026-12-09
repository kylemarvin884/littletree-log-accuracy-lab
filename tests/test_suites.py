from __future__ import annotations

import math

import pytest

from loglab.metrics import is_near_one
from loglab.suites import build_suite, edge_values, per_exponent_values, random_values


def _assert_positive_finite(values) -> None:
    assert values
    assert all(math.isfinite(value) and value > 0.0 for value in values)


def test_edge_suite_covers_boundaries() -> None:
    values = edge_values()
    _assert_positive_finite(values)
    assert tuple(sorted(set(values))) == values
    assert math.ldexp(1.0, -1074) in values
    assert 1.0 in values
    assert math.ldexp(1.0, 1023) in values
    assert float.fromhex("0x1.fffffffffffffp+1023") in values
    assert sum(is_near_one(value) for value in values) >= 4
    assert any(not is_near_one(value) for value in values)


def test_per_exponent_suite_has_one_value_per_exponent() -> None:
    values = per_exponent_values()
    _assert_positive_finite(values)
    assert len(values) == 1024 + 1074
    assert values == tuple(sorted(values))
    assert values[0] == math.ldexp(1.0, -1074)
    assert values[-1] == math.ldexp(1.0, 1023)
    assert len(set(values)) == len(values)


def test_random_suite_is_deterministic() -> None:
    first = random_values(seed=1234, limit=100)
    second = random_values(seed=1234, limit=100)
    third = random_values(seed=1235, limit=100)
    assert first == second
    assert first != third
    assert len(first) == 100
    _assert_positive_finite(first)


def test_random_suite_exercises_near_one_and_wide_exponents() -> None:
    values = random_values(seed=99, limit=200)
    near = sum(is_near_one(value) for value in values)
    assert near >= 20
    assert any(value < 1e-100 for value in values)
    assert any(value > 1e100 for value in values)


def test_build_suite_metadata() -> None:
    edge = build_suite("edge")
    assert edge.name == "edge"
    assert edge.seed is None
    assert edge.limit is None
    random_suite = build_suite("random", seed=7, limit=25)
    assert random_suite.seed == 7
    assert random_suite.limit == 25
    assert len(random_suite.values) == 25


def test_build_suite_rejects_bad_arguments() -> None:
    with pytest.raises(ValueError):
        build_suite("unknown")
    with pytest.raises(ValueError):
        build_suite("random", limit=0)
    with pytest.raises(ValueError):
        build_suite("random", limit=-5)
