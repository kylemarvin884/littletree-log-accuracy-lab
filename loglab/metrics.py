"""Error metrics: near-one bucketing and IEEE-754 ULP distance."""

from __future__ import annotations

import math
import struct
from collections.abc import Iterable

from .thresholds import NEAR_ONE_ABS

_SIGN_BIT = 1 << 63
_MASK64 = (1 << 64) - 1

ULP_BUCKETS: tuple[str, ...] = (
    "0",
    "1",
    "2",
    "3-4",
    "5-8",
    "9-16",
    "17-64",
    "65+",
)


def is_near_one(x: float) -> bool:
    """Return whether x lies in the absolute-error evaluation bucket."""

    return abs(x - 1.0) <= NEAR_ONE_ABS


def float_to_ordered(value: float) -> int:
    """Map a finite double to a monotonically ordered unsigned 64-bit integer.

    Adjacent representable doubles map to adjacent integers, including across
    zero and across sign changes.  Signed zero is normalized to positive zero.
    """

    if not math.isfinite(value):
        raise ValueError(f"ULP order is undefined for non-finite value {value!r}")
    if value == 0.0:
        value = 0.0
    bits = struct.unpack(">Q", struct.pack(">d", value))[0]
    if bits & _SIGN_BIT:
        return (~bits) & _MASK64
    return bits | _SIGN_BIT


def ulp_distance(a: float, b: float) -> int:
    """Return the number of representable doubles between a and b."""

    return abs(float_to_ordered(a) - float_to_ordered(b))


def ulp_bucket(distance: int) -> str:
    """Bucket a non-negative ULP distance for histogram reporting."""

    if distance <= 0:
        return "0"
    if distance == 1:
        return "1"
    if distance == 2:
        return "2"
    if distance <= 4:
        return "3-4"
    if distance <= 8:
        return "5-8"
    if distance <= 16:
        return "9-16"
    if distance <= 64:
        return "17-64"
    return "65+"


def ulp_histogram(distances: Iterable[int]) -> dict[str, int]:
    """Return counts for every bucket, in fixed order."""

    counts = {label: 0 for label in ULP_BUCKETS}
    for distance in distances:
        if distance < 0:
            raise ValueError("ULP distance must be non-negative")
        counts[ulp_bucket(distance)] += 1
    return counts
