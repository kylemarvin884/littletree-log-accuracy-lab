"""Benchmark orchestration and JSON document assembly."""

from __future__ import annotations

import hashlib
import json
import math
import statistics
import time
from decimal import Decimal, localcontext
from typing import Any

from . import __version__
from .algorithms import Algorithm, get_algorithms
from .metrics import is_near_one, ulp_distance, ulp_histogram
from .reference import REFERENCE_PRECISION, reference_log2, reference_rounded
from .suites import Suite
from .thresholds import DECLARED_THRESHOLDS, all_passed, evaluate_criteria

SCHEMA = "loglab.results.v1"
MONOTONIC_MIN_RATIO = 1.0001


class ValidationError(RuntimeError):
    """Raised when an implementation produces non-finite or non-monotonic output."""


def _abs_error(value: float, expected: Decimal) -> float:
    with localcontext() as ctx:
        ctx.prec = REFERENCE_PRECISION + 10
        return float(abs(Decimal(value) - expected))


def _reduced_reference(reference: Decimal, exponent: int) -> Decimal:
    with localcontext() as ctx:
        ctx.prec = REFERENCE_PRECISION + 10
        return reference - Decimal(exponent)


def _relative_error(value: float, expected: Decimal) -> float | None:
    """Return ``abs(value-expected)/abs(expected)``, or None at zero truth."""

    if expected == 0:
        return 0.0 if value == 0.0 else None
    with localcontext() as ctx:
        ctx.prec = REFERENCE_PRECISION + 10
        return float(abs(Decimal(value) - expected) / abs(expected))


def _canonical_json(payload: object) -> str:
    return json.dumps(
        payload,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
        allow_nan=False,
    )


def errors_digest(errors: dict[str, Any]) -> str:
    """Return the SHA-256 of the canonical error section."""

    return hashlib.sha256(_canonical_json(errors).encode("ascii")).hexdigest()


def _time_algorithms(
    algorithms: tuple[Algorithm, ...],
    values: tuple[float, ...],
    repeats: int,
) -> dict[str, dict[str, Any]]:
    n = len(values)
    timing: dict[str, dict[str, Any]] = {}
    for algorithm in algorithms:
        if repeats == 0:
            timing[algorithm.name] = {
                "ns_per_call": None,
                "repeats": 0,
                "samples": n,
            }
            continue
        for x in values[: min(32, n)]:
            algorithm.log2(x)
        runs: list[float] = []
        for _ in range(repeats):
            started = time.perf_counter_ns()
            for x in values:
                algorithm.log2(x)
            elapsed = time.perf_counter_ns() - started
            runs.append(elapsed / n)
        timing[algorithm.name] = {
            "ns_per_call": float(statistics.median(runs)),
            "repeats": repeats,
            "samples": n,
        }
    return timing


def _validate_monotonic(
    values: tuple[float, ...],
    records: list[dict[str, Any]],
    algorithms: tuple[Algorithm, ...],
) -> dict[str, Any]:
    by_value: dict[float, dict[str, Any]] = {}
    for record in records:
        by_value[record["x"]] = record
    ordered = sorted(by_value)
    checked = 0
    for a, b in zip(ordered, ordered[1:]):
        if b / a < MONOTONIC_MIN_RATIO:
            continue
        checked += 1
        left = by_value[a]
        right = by_value[b]
        for algorithm in algorithms:
            left_result = left[algorithm.name]["result"]
            right_result = right[algorithm.name]["result"]
            if right_result < left_result:
                raise ValidationError(
                    f"{algorithm.name} is not monotonic: log2({a!r})={left_result!r} "
                    f"> log2({b!r})={right_result!r}"
                )
    return {
        "finite": True,
        "monotonic": True,
        "monotonic_min_ratio": MONOTONIC_MIN_RATIO,
        "monotonic_pairs_checked": checked,
    }


def run_benchmark(
    suite: Suite,
    algorithms: tuple[Algorithm, ...] | None = None,
    *,
    bench_repeats: int = 3,
) -> dict[str, Any]:
    """Run a suite and return a complete, JSON-serializable result document.

    Error metrics are computed before timing so the ``errors`` section and its
    digest are reproducible.  Timing is machine-dependent and lives outside the
    digest.
    """

    if bench_repeats < 0:
        raise ValueError("bench repeats must be non-negative")
    if not suite.values:
        raise ValueError("suite must contain at least one value")
    algos = algorithms if algorithms is not None else get_algorithms()
    if not algos:
        raise ValueError("at least one algorithm must be selected")

    records: list[dict[str, Any]] = []
    state: dict[str, dict[str, Any]] = {}
    for algorithm in algos:
        state[algorithm.name] = {
            "worst_abs_error": -1.0,
            "worst_abs_error_x": None,
            "worst_full_abs_error": -1.0,
            "worst_full_abs_error_x": None,
            "worst_ulp": -1,
            "worst_ulp_x": None,
            "worst_ulp_non_near_one": -1,
            "worst_ulp_non_near_one_x": None,
            "near_one_count": 0,
            "near_one_worst_abs_error": -1.0,
            "near_one_worst_abs_error_x": None,
            "non_near_one_count": 0,
            "worst_rel_error_non_near_one": -1.0,
            "worst_rel_error_non_near_one_x": None,
            "non_near_one_ulps": [],
        }

    for x in suite.values:
        reference = reference_log2(x)
        rounded = reference_rounded(x)
        near_one = is_near_one(x)
        record: dict[str, Any] = {"x": x, "ref": rounded, "near_one": near_one}
        for algorithm in algos:
            result, reduced, exponent = algorithm.evaluate(x)
            if not math.isfinite(result):
                raise ValidationError(
                    f"{algorithm.name} produced a non-finite result for x={x!r}"
                )
            reduced_ref = _reduced_reference(reference, exponent)
            abs_error = _abs_error(reduced, reduced_ref)
            full_abs_error = _abs_error(result, reference)
            rel_error = _relative_error(result, reference)
            ulp = ulp_distance(result, rounded)
            record[algorithm.name] = {
                "result": result,
                "reduced": reduced,
                "exponent": exponent,
                "abs_error": abs_error,
                "full_abs_error": full_abs_error,
                "rel_error": rel_error,
                "ulp": ulp,
            }

            current = state[algorithm.name]
            if abs_error > current["worst_abs_error"]:
                current["worst_abs_error"] = abs_error
                current["worst_abs_error_x"] = x
            if full_abs_error > current["worst_full_abs_error"]:
                current["worst_full_abs_error"] = full_abs_error
                current["worst_full_abs_error_x"] = x
            if ulp > current["worst_ulp"]:
                current["worst_ulp"] = ulp
                current["worst_ulp_x"] = x
            if near_one:
                current["near_one_count"] += 1
                if full_abs_error > current["near_one_worst_abs_error"]:
                    current["near_one_worst_abs_error"] = full_abs_error
                    current["near_one_worst_abs_error_x"] = x
            else:
                current["non_near_one_count"] += 1
                current["non_near_one_ulps"].append(ulp)
                if ulp > current["worst_ulp_non_near_one"]:
                    current["worst_ulp_non_near_one"] = ulp
                    current["worst_ulp_non_near_one_x"] = x
                if rel_error is not None and rel_error > current["worst_rel_error_non_near_one"]:
                    current["worst_rel_error_non_near_one"] = rel_error
                    current["worst_rel_error_non_near_one_x"] = x
        records.append(record)

    summary: dict[str, dict[str, Any]] = {}
    for algorithm in algos:
        current = state[algorithm.name]
        non_near_ulps = current.pop("non_near_one_ulps")
        if current["worst_ulp_non_near_one"] < 0:
            current["worst_ulp_non_near_one"] = 0
        if current["near_one_worst_abs_error"] < 0:
            current["near_one_worst_abs_error"] = 0.0
        if current["worst_rel_error_non_near_one"] < 0:
            current["worst_rel_error_non_near_one"] = 0.0
        current["count"] = len(suite.values)
        current["ulp_histogram"] = ulp_histogram(non_near_ulps)
        summary[algorithm.name] = current

    criteria = evaluate_criteria(summary)
    validation = _validate_monotonic(suite.values, records, algos)
    errors: dict[str, Any] = {
        "samples": records,
        "summary": summary,
        "criteria": criteria,
        "declared_thresholds": DECLARED_THRESHOLDS,
    }
    digest = errors_digest(errors)
    passed = all_passed(criteria) and validation["finite"] and validation["monotonic"]

    return {
        "schema": SCHEMA,
        "tool_version": __version__,
        "suite": {
            "name": suite.name,
            "count": len(suite.values),
            "seed": suite.seed,
            "limit": suite.limit,
        },
        "algorithms": [algorithm.name for algorithm in algos],
        "errors": errors,
        "errors_sha256": digest,
        "timing": _time_algorithms(algos, suite.values, bench_repeats),
        "validation": validation,
        "passed": passed,
    }
