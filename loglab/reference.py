"""High-precision log2 reference built on :mod:`decimal`.

The reference is deliberately independent of every implementation under test
and of the platform libm.  A float is converted to ``Decimal`` exactly (as
documented by Python), its natural logarithm is computed at 60 significant
digits, and the result is divided by the 60-digit value of ``ln(2)``.

The correctly rounded double is obtained with ``float(Decimal)``, which CPython
implements with round-to-nearest ties-to-even conversion.
"""

from __future__ import annotations

from decimal import Decimal, localcontext
from functools import lru_cache

from .validation import validate_positive_finite

REFERENCE_PRECISION = 60

with localcontext() as _ctx:
    _ctx.prec = REFERENCE_PRECISION
    _LN2 = Decimal(2).ln()


@lru_cache(maxsize=16384)
def reference_log2(x: float) -> Decimal:
    """Return ``log2(x)`` as a 60-digit :class:`~decimal.Decimal`."""

    x = validate_positive_finite(x)
    with localcontext() as ctx:
        ctx.prec = REFERENCE_PRECISION
        return Decimal(x).ln() / _LN2


@lru_cache(maxsize=16384)
def reference_rounded(x: float) -> float:
    """Return the correctly rounded double nearest to ``log2(x)``."""

    return float(reference_log2(x))


def clear_cache() -> None:
    """Drop cached reference values (useful for memory-sensitive callers)."""

    reference_log2.cache_clear()
    reference_rounded.cache_clear()
