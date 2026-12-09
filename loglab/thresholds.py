"""Accuracy thresholds and primary criteria, fixed before implementation.

Metric definitions used by this module and the JSON report
-----------------------------------------------------------
``worst_abs_error``
    Maximum absolute error of the *reduced* log2 contribution, i.e. the
    fractional part returned by an algorithm after its exact power-of-two
    exponent split.  This isolates algorithmic error from the unavoidable
    quantization of a large final double: adding an exact integer exponent to
    a fractional result can round by up to half an ULP of the full value, which
    is not an algorithm defect and is reported separately as
    ``worst_full_abs_error``.

``worst_ulp_non_near_one``
    Maximum IEEE-754 ordered-bit distance from the correctly rounded reference
    over samples with ``abs(x - 1) > NEAR_ONE_ABS``.  Near one, log2(x) tends
    to zero and ULP distance is dominated by cancellation, so that region is
    evaluated with an absolute-error budget instead.

``near_one_worst_abs_error``
    Maximum *full* absolute error on the near-one bucket.  Absolute error is
    the meaningful criterion there: a result of ``1e-16`` can be many ULPs
    below one even when it is numerically excellent.

Why these criteria
------------------
* ``series`` is evaluated in a centered atanh domain; its error is a small
  relative perturbation.  ULP distance is the right non-near-one measure, with
  an absolute budget near one.
* ``cordic`` accumulates additive error from its log-constant table and
  reduction steps, so reduced absolute error is its natural criterion.
* ``table`` is a linear interpolation with a known analytic bound of about
  ``h**2 / (8 * ln 2)`` (roughly 2.75e-6 for 256 intervals).  Reduced absolute
  error is likewise its natural criterion.

The constants below are contractual.  Changing them to make a failing run pass
invalidates the benchmark; numerical changes should instead be justified in a
review.  The test suite pins the values.
"""

from __future__ import annotations

from typing import Any

NEAR_ONE_ABS = 1e-6

DECLARED_THRESHOLDS: dict[str, dict[str, Any]] = {
    "series": {
        "primary_metric": "worst_ulp_non_near_one",
        "limit": 8.0,
        "secondary_metric": "near_one_worst_abs_error",
        "secondary_limit": 1e-15,
        "rationale": (
            "Centered atanh series has relative error; use ULP distance away "
            "from one and an absolute budget where log2(x) approaches zero."
        ),
    },
    "cordic": {
        "primary_metric": "worst_abs_error",
        "limit": 1e-15,
        "rationale": (
            "Multiplicative CORDIC accumulates additive error in the reduced "
            "log2 fraction; reduced absolute error is the primary measure."
        ),
    },
    "table": {
        "primary_metric": "worst_abs_error",
        "limit": 4e-6,
        "rationale": (
            "Linear interpolation over 256 intervals has an analytic absolute "
            "error bound of about h^2/(8*ln 2) = 2.75e-6; 4e-6 leaves margin."
        ),
    },
}


def evaluate_criteria(summary: dict[str, dict[str, Any]]) -> dict[str, dict[str, Any]]:
    """Compare algorithm summaries with the declared thresholds."""

    criteria: dict[str, dict[str, Any]] = {}
    for name, spec in DECLARED_THRESHOLDS.items():
        if name not in summary:
            continue
        metrics = summary[name]
        observed = metrics[spec["primary_metric"]]
        primary_passed = bool(observed <= spec["limit"])
        entry: dict[str, Any] = {
            "metric": spec["primary_metric"],
            "limit": spec["limit"],
            "observed": observed,
            "passed": primary_passed,
            "rationale": spec["rationale"],
        }
        if "secondary_metric" in spec:
            secondary_observed = metrics[spec["secondary_metric"]]
            secondary_passed = bool(secondary_observed <= spec["secondary_limit"])
            entry["secondary"] = {
                "metric": spec["secondary_metric"],
                "limit": spec["secondary_limit"],
                "observed": secondary_observed,
                "passed": secondary_passed,
            }
            entry["passed"] = primary_passed and secondary_passed
        criteria[name] = entry
    return criteria


def all_passed(criteria: dict[str, dict[str, Any]]) -> bool:
    """Return ``True`` when every selected criterion passed."""

    return all(entry["passed"] for entry in criteria.values())
