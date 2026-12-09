"""Deterministic input suites.

* ``edge`` covers subnormals, the smallest normal, powers of two, values next
  to one and two, and the largest finite double.
* ``per-exponent`` contains one power of two for every binary exponent from
  -1074 through 1023.
* ``random`` is generated from a seed.  Every tenth sample is a near-one value
  (absolute offset below 1e-9) and every tenth is a small offset around one;
  the rest are log-uniform over the full finite exponent range.
"""

from __future__ import annotations

import math
import random
import sys
from dataclasses import dataclass

SUITE_NAMES: tuple[str, ...] = ("edge", "per-exponent", "random")
DEFAULT_SEED = 20261209
DEFAULT_LIMIT = 2000

_MIN_SUBNORMAL = math.ldexp(1.0, -1074)
_MIN_NORMAL = sys.float_info.min
_MAX_FINITE = sys.float_info.max


@dataclass(frozen=True)
class Suite:
    """A named, deterministic sequence of positive finite doubles."""

    name: str
    values: tuple[float, ...]
    seed: int | None
    limit: int | None


def _finite_positive(values: list[float]) -> tuple[float, ...]:
    unique = {x for x in values if math.isfinite(x) and x > 0.0}
    return tuple(sorted(unique))


def edge_values() -> tuple[float, ...]:
    """Return the fixed edge-case suite."""

    values = [
        _MIN_SUBNORMAL,
        math.nextafter(_MIN_SUBNORMAL, math.inf),
        _MIN_NORMAL,
        math.nextafter(_MIN_NORMAL, 0.0),
        math.ldexp(1.0, -1022),
        math.ldexp(1.0, -1000),
        math.ldexp(1.0, -100),
        0.1,
        1.0 / 3.0,
        0.5,
        0.7,
        math.nextafter(1.0, 0.0),
        1.0 - math.ldexp(1.0, -30),
        1.0 - 1e-7,
        1.0 - 1e-8,
        1.0,
        1.0 + 1e-8,
        1.0 + 1e-7,
        1.0 + math.ldexp(1.0, -30),
        math.nextafter(1.0, 2.0),
        math.sqrt(0.5),
        1.2,
        math.sqrt(2.0),
        1.5,
        2.0,
        math.nextafter(2.0, 0.0),
        math.nextafter(2.0, math.inf),
        3.0,
        10.0,
        math.ldexp(1.0, 100),
        1e100,
        math.ldexp(1.0, 1023),
        1e300,
        _MAX_FINITE,
    ]
    return _finite_positive(values)


def per_exponent_values() -> tuple[float, ...]:
    """Return one power of two per binary exponent, -1074 through 1023."""

    return tuple(math.ldexp(1.0, exponent) for exponent in range(-1074, 1024))


def random_values(seed: int = DEFAULT_SEED, limit: int = DEFAULT_LIMIT) -> tuple[float, ...]:
    """Return a deterministic random suite.

    A fixed seed and limit always produce exactly the same sequence.
    """

    if limit <= 0:
        raise ValueError("limit must be a positive integer")
    rng = random.Random(seed)
    values: list[float] = []
    for index in range(limit):
        if index % 10 == 0:
            offset = (rng.random() * 2.0 - 1.0) * 1e-9
            x = 1.0 + offset
            if x == 1.0:
                x = math.nextafter(1.0, 2.0)
        elif index % 10 == 1:
            offset = (rng.random() * 2.0 - 1.0) * 1e-5
            x = 1.0 + offset
        else:
            exponent = rng.randint(-1074, 1023)
            mantissa = 1.0 + rng.random()
            x = math.ldexp(mantissa, exponent)
            if not math.isfinite(x):
                x = _MAX_FINITE
        values.append(x)
    return tuple(values)


def build_suite(
    name: str = "edge",
    *,
    seed: int = DEFAULT_SEED,
    limit: int = DEFAULT_LIMIT,
) -> Suite:
    """Build a suite by name, validating arguments."""

    if name == "edge":
        return Suite(name=name, values=edge_values(), seed=None, limit=None)
    if name == "per-exponent":
        return Suite(name=name, values=per_exponent_values(), seed=None, limit=None)
    if name == "random":
        values = random_values(seed=seed, limit=limit)
        return Suite(name=name, values=values, seed=seed, limit=limit)
    valid = ", ".join(SUITE_NAMES)
    raise ValueError(f"unknown suite {name!r}; choose one of: {valid}")
