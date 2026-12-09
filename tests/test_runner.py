from __future__ import annotations

import pytest

from loglab.algorithms import get_algorithms
from loglab.reference import clear_cache
from loglab.runner import ValidationError, errors_digest, run_benchmark
from loglab.suites import Suite, build_suite


@pytest.fixture(scope="module")
def small_document():
    clear_cache()
    return run_benchmark(
        build_suite("random", seed=7, limit=80),
        bench_repeats=0,
    )


def test_document_shape(small_document) -> None:
    document = small_document
    assert document["schema"] == "loglab.results.v1"
    assert document["tool_version"] == "1.0.0"
    assert document["suite"]["name"] == "random"
    assert document["suite"]["count"] == 80
    assert document["algorithms"] == ["series", "cordic", "table"]
    assert document["validation"]["finite"] is True
    assert document["validation"]["monotonic"] is True
    assert len(document["errors"]["samples"]) == 80
    assert document["errors_sha256"] == errors_digest(document["errors"])
    assert document["timing"]["series"]["ns_per_call"] is None


def test_errors_are_reproducible(small_document) -> None:
    second = run_benchmark(
        build_suite("random", seed=7, limit=80),
        bench_repeats=0,
    )
    assert second["errors"] == small_document["errors"]
    assert second["errors_sha256"] == small_document["errors_sha256"]


def test_summary_metric_keys(small_document) -> None:
    summary = small_document["errors"]["summary"]
    for name in ("series", "cordic", "table"):
        entry = summary[name]
        assert entry["count"] == 80
        assert entry["worst_abs_error"] >= 0.0
        assert entry["worst_full_abs_error"] >= 0.0
        assert entry["worst_ulp"] >= 0
        assert entry["worst_ulp_non_near_one"] >= 0
        assert entry["worst_rel_error_non_near_one"] >= 0.0
        assert entry["near_one_count"] > 0
        assert entry["near_one_worst_abs_error"] >= 0.0
        assert entry["non_near_one_count"] == entry["count"] - entry["near_one_count"]
        assert set(entry["ulp_histogram"]) == {
            "0",
            "1",
            "2",
            "3-4",
            "5-8",
            "9-16",
            "17-64",
            "65+",
        }


def test_edge_suite_passes_all_declared_criteria() -> None:
    clear_cache()
    document = run_benchmark(build_suite("edge"), bench_repeats=0)
    assert document["passed"] is True
    assert all(entry["passed"] for entry in document["errors"]["criteria"].values())
    assert document["errors"]["summary"]["series"]["worst_ulp_non_near_one"] <= 8
    assert document["errors"]["summary"]["cordic"]["worst_abs_error"] <= 1e-15
    assert document["errors"]["summary"]["table"]["worst_abs_error"] <= 4e-6
    at_one = next(record for record in document["errors"]["samples"] if record["x"] == 1.0)
    for name in ("series", "cordic", "table"):
        assert at_one[name]["rel_error"] == 0.0


def test_selected_algorithm_only_records_that_algorithm() -> None:
    document = run_benchmark(
        build_suite("random", seed=1, limit=20),
        get_algorithms(["series"]),
        bench_repeats=0,
    )
    assert document["algorithms"] == ["series"]
    assert set(document["errors"]["criteria"]) == {"series"}
    sample = document["errors"]["samples"][0]
    assert "series" in sample
    assert "cordic" not in sample
    assert "table" not in sample


def test_timing_is_separate_from_errors() -> None:
    suite = build_suite("random", seed=3, limit=20)
    untimed = run_benchmark(suite, bench_repeats=0)
    timed = run_benchmark(suite, bench_repeats=1)
    assert timed["errors"] == untimed["errors"]
    assert timed["errors_sha256"] == untimed["errors_sha256"]
    assert timed["timing"]["series"]["ns_per_call"] is not None
    assert untimed["timing"]["series"]["ns_per_call"] is None


def test_bad_arguments_are_rejected() -> None:
    suite = build_suite("edge")
    with pytest.raises(ValueError):
        run_benchmark(suite, bench_repeats=-1)
    with pytest.raises(ValueError):
        run_benchmark(Suite(name="empty", values=(), seed=None, limit=None))
    with pytest.raises(ValueError):
        run_benchmark(suite, ())


def test_validation_error_type_exists() -> None:
    assert issubclass(ValidationError, RuntimeError)
