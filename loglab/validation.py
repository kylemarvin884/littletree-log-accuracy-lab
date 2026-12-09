"""Shared input validation."""

from __future__ import annotations

import math


def validate_positive_finite(value: float, *, name: str = "x") -> float:
    """Return *value* as a float, rejecting zero, negatives, NaN and infinity.

    The benchmark domain is strictly positive finite doubles.  Subnormals are
    accepted because they exercise exponent reduction.
    """

    try:
        x = float(value)
    except (TypeError, ValueError) as exc:  # pragma: no cover - defensive
        raise ValueError(f"{name} must be a finite positive float") from exc
    if not math.isfinite(x) or x <= 0.0:
        raise ValueError(f"{name} must be a finite positive float, got {value!r}")
    return x
