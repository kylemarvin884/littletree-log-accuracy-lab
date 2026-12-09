"""Three independent log2 implementations.

All implementations share the same exact power-of-two reduction
(``math.frexp`` followed by a multiplication by two) and accept only finite
positive doubles.  No implementation calls ``math.log2`` or ``math.log``.

The CORDIC implementation uses a double-double accumulator for its running
value and log-constant sum, then applies a short centered atanh correction for
the residual.  This keeps its reduced absolute error below 1e-15 while the
public result is still a single double.
"""

from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import dataclass
from decimal import Decimal, localcontext

from .validation import validate_positive_finite

# 2 / ln(2), correctly rounded to a double.
_TWO_OVER_LN2 = 2.8853900817779268
_SQRT2 = 1.4142135623730951
_INV_SQRT2 = 0.7071067811865476
_TABLE_INTERVALS = 256
_SERIES_TERMS = 18
_CORDIC_ITERATIONS = 52
_SPLIT = 134217729.0  # 2**27 + 1, for error-free two-product


def _build_table() -> tuple[float, ...]:
    with localcontext() as ctx:
        ctx.prec = 60
        ln2 = Decimal(2).ln()
        scale = Decimal(_TABLE_INTERVALS)
        return tuple(
            float((Decimal(1) + Decimal(k) / scale).ln() / ln2)
            for k in range(_TABLE_INTERVALS + 1)
        )


def _build_cordic_data() -> tuple[
    tuple[tuple[float, float], ...], tuple[tuple[float, float], ...]
]:
    log_plus: list[tuple[float, float]] = []
    factors: list[tuple[float, float]] = []
    with localcontext() as ctx:
        ctx.prec = 60
        ln2 = Decimal(2).ln()
        for i in range(1, _CORDIC_ITERATIONS + 1):
            f = Decimal(1) + Decimal(1) / (Decimal(2) ** i)
            c = f.ln() / ln2
            hi = float(c)
            lo = float(c - Decimal(hi))
            log_plus.append((hi, lo))
            factors.append((float(f), float(Decimal(1) / f)))
    return tuple(log_plus), tuple(factors)


_TABLE = _build_table()
_DD_LOG_PLUS, _CORDIC_FACTORS = _build_cordic_data()


def _reduce_binary(x: float) -> tuple[float, int]:
    """Return ``(m, e)`` with ``x == m * 2**e`` and ``m`` in ``[1, 2)``.

    ``math.frexp`` returns a mantissa in ``[0.5, 1)``; multiplying it by two is
    exact for every finite positive double, including subnormals.
    """

    m, e = math.frexp(x)
    return m * 2.0, e - 1


def _series_fraction(m: float) -> float:
    """Return log2(m) for ``m`` in ``[1/sqrt(2), sqrt(2)]``.

    In that interval ``abs((m-1)/(m+1)) <= 0.1716``, so the atanh series
    converges quickly.  Callers must recenter and adjust the exponent first;
    doing the ``+1`` shift inside this function would reintroduce cancellation
    when the outer exponent is ``-1``.
    """

    t = (m - 1.0) / (m + 1.0)
    t2 = t * t
    term = t
    total = t
    for k in range(1, _SERIES_TERMS + 1):
        term *= t2
        total += term / (2 * k + 1)
    return total * _TWO_OVER_LN2


def _reduce_series(x: float) -> tuple[float, int]:
    """Return a centered mantissa and the adjusted exact exponent."""

    m, e = _reduce_binary(x)
    if m > _SQRT2:
        m *= 0.5
        e += 1
    elif m < _INV_SQRT2:
        m *= 2.0
        e -= 1
    return m, e


# --- double-double helpers -------------------------------------------------


def _two_sum(a: float, b: float) -> tuple[float, float]:
    s = a + b
    bb = s - a
    return s, (a - (s - bb)) + (b - bb)


def _two_prod(a: float, b: float) -> tuple[float, float]:
    p = a * b
    a1 = _SPLIT * a
    ah = a1 - (a1 - a)
    al = a - ah
    b1 = _SPLIT * b
    bh = b1 - (b1 - b)
    bl = b - bh
    err = ((ah * bh - p) + ah * bl + al * bh) + al * bl
    return p, err


def _dd_add(hi1: float, lo1: float, hi2: float, lo2: float) -> tuple[float, float]:
    s, e = _two_sum(hi1, hi2)
    return s, e + lo1 + lo2


def _dd_mul_d(hi: float, lo: float, d: float) -> tuple[float, float]:
    ph, pl = _two_prod(hi, d)
    return ph, pl + lo * d


def _dd_div_d(hi: float, lo: float, d: float) -> tuple[float, float]:
    q1 = hi / d
    ph, pl = _two_prod(q1, d)
    residual = ((hi - ph) - pl) + lo
    return q1, residual / d


# --- individual algorithms -------------------------------------------------


def _cordic_mantissa(m: float) -> float:
    y_hi = m
    y_lo = 0.0
    sum_hi = 0.0
    sum_lo = 0.0
    for i in range(_CORDIC_ITERATIONS):
        factor, reciprocal = _CORDIC_FACTORS[i]
        y = y_hi + y_lo
        if y >= factor:
            y_hi, y_lo = _dd_div_d(y_hi, y_lo, factor)
            c_hi, c_lo = _DD_LOG_PLUS[i]
            sum_hi, sum_lo = _dd_add(sum_hi, sum_lo, c_hi, c_lo)
        elif y <= reciprocal:
            y_hi, y_lo = _dd_mul_d(y_hi, y_lo, factor)
            c_hi, c_lo = _DD_LOG_PLUS[i]
            sum_hi, sum_lo = _dd_add(sum_hi, sum_lo, -c_hi, -c_lo)
    return (sum_hi + sum_lo) + _series_fraction(y_hi + y_lo)


def _table_mantissa(m: float) -> float:
    scaled = (m - 1.0) * float(_TABLE_INTERVALS)
    index = int(scaled)
    if index < 0:
        index = 0
    elif index > _TABLE_INTERVALS - 1:
        index = _TABLE_INTERVALS - 1
    weight = scaled - index
    lower = _TABLE[index]
    return lower + weight * (_TABLE[index + 1] - lower)


def log2_series(x: float) -> float:
    """Return log2(x) using a centered atanh power series."""

    x = validate_positive_finite(x)
    m, e = _reduce_series(x)
    return e + _series_fraction(m)


def log2_cordic(x: float) -> float:
    """Return log2(x) using a signed plus-factor multiplicative CORDIC."""

    x = validate_positive_finite(x)
    m, e = _reduce_binary(x)
    return e + _cordic_mantissa(m)


def log2_table(x: float) -> float:
    """Return log2(x) using 256-interval table lookup and linear interpolation."""

    x = validate_positive_finite(x)
    m, e = _reduce_binary(x)
    return e + _table_mantissa(m)


def evaluate_series(x: float) -> tuple[float, float, int]:
    """Return ``(result, reduced_fraction, exponent)`` for the series method."""

    x = validate_positive_finite(x)
    m, e = _reduce_series(x)
    frac = _series_fraction(m)
    return e + frac, frac, e


def evaluate_cordic(x: float) -> tuple[float, float, int]:
    """Return ``(result, reduced_fraction, exponent)`` for CORDIC."""

    x = validate_positive_finite(x)
    m, e = _reduce_binary(x)
    frac = _cordic_mantissa(m)
    return e + frac, frac, e


def evaluate_table(x: float) -> tuple[float, float, int]:
    """Return ``(result, reduced_fraction, exponent)`` for the table method."""

    x = validate_positive_finite(x)
    m, e = _reduce_binary(x)
    frac = _table_mantissa(m)
    return e + frac, frac, e


@dataclass(frozen=True)
class Algorithm:
    """A named log2 implementation with a reduced-error evaluation path."""

    name: str
    description: str
    log2: Callable[[float], float]
    evaluate: Callable[[float], tuple[float, float, int]]


ALGORITHMS: dict[str, Algorithm] = {
    "series": Algorithm(
        name="series",
        description="Centered atanh power series with 18 terms",
        log2=log2_series,
        evaluate=evaluate_series,
    ),
    "cordic": Algorithm(
        name="cordic",
        description="Signed plus-factor multiplicative CORDIC with double-double state",
        log2=log2_cordic,
        evaluate=evaluate_cordic,
    ),
    "table": Algorithm(
        name="table",
        description="256-interval log2 table with linear interpolation",
        log2=log2_table,
        evaluate=evaluate_table,
    ),
}


def algorithm_names() -> tuple[str, ...]:
    """Return algorithm names in report order."""

    return tuple(ALGORITHMS)


def get_algorithms(names: list[str] | tuple[str, ...] | None = None) -> tuple[Algorithm, ...]:
    """Return selected algorithms, validating names and removing duplicates."""

    if names is None:
        return tuple(ALGORITHMS.values())
    selected: list[Algorithm] = []
    seen: set[str] = set()
    for name in names:
        if name not in ALGORITHMS:
            valid = ", ".join(ALGORITHMS)
            raise ValueError(f"unknown algorithm {name!r}; choose one of: {valid}")
        if name not in seen:
            seen.add(name)
            selected.append(ALGORITHMS[name])
    if not selected:
        raise ValueError("at least one algorithm must be selected")
    return tuple(selected)
