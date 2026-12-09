from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from loglab import cli
from loglab.runner import run_benchmark
from loglab.suites import build_suite

ROOT = Path(__file__).resolve().parents[1]


def run_cli(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-m", "loglab", *args],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=180,
        check=False,
    )


def test_edge_suite_stdout_json() -> None:
    result = run_cli("run", "--suite", "edge", "--bench-repeats", "0")
    assert result.returncode == 0, result.stderr
    document = json.loads(result.stdout)
    assert document["passed"] is True
    assert document["suite"]["name"] == "edge"
    assert document["errors"]["summary"]["series"]["worst_ulp_non_near_one"] <= 8
    assert document["errors"]["summary"]["cordic"]["worst_abs_error"] <= 1e-15
    assert document["timing"]["series"]["ns_per_call"] is None


def test_json_and_html_outputs(tmp_path: Path) -> None:
    json_path = tmp_path / "results.json"
    html_path = tmp_path / "report.html"
    result = run_cli(
        "run",
        "--suite",
        "random",
        "--limit",
        "40",
        "--seed",
        "5",
        "--bench-repeats",
        "0",
        "--json",
        str(json_path),
        "--html",
        str(html_path),
    )
    assert result.returncode == 0, result.stderr
    assert result.stdout.startswith("loglab: ")
    document = json.loads(json_path.read_text(encoding="utf-8"))
    assert document["suite"]["seed"] == 5
    assert document["suite"]["count"] == 40
    html = html_path.read_text(encoding="utf-8")
    assert "http://" not in html
    assert "https://" not in html
    assert "<svg" in html


def test_errors_are_reproducible_across_processes(tmp_path: Path) -> None:
    first = tmp_path / "first.json"
    second = tmp_path / "second.json"
    common = (
        "run",
        "--suite",
        "random",
        "--limit",
        "50",
        "--seed",
        "20261209",
        "--bench-repeats",
        "0",
        "--quiet",
    )
    result = run_cli(*common, "--json", str(first))
    assert result.returncode == 0, result.stderr
    result = run_cli(*common, "--json", str(second))
    assert result.returncode == 0, result.stderr
    first_doc = json.loads(first.read_text(encoding="utf-8"))
    second_doc = json.loads(second.read_text(encoding="utf-8"))
    assert first_doc["errors"] == second_doc["errors"]
    assert first_doc["errors_sha256"] == second_doc["errors_sha256"]


def test_selected_algorithm() -> None:
    result = run_cli(
        "run",
        "--suite",
        "edge",
        "--algorithm",
        "series",
        "--algorithm",
        "series",
        "--bench-repeats",
        "0",
    )
    assert result.returncode == 0, result.stderr
    document = json.loads(result.stdout)
    assert document["algorithms"] == ["series"]
    assert set(document["errors"]["criteria"]) == {"series"}


def test_invalid_limit_returns_usage_error() -> None:
    result = run_cli("run", "--suite", "edge", "--limit", "0")
    assert result.returncode == 2
    assert "--limit" in result.stderr


def test_invalid_suite_returns_usage_error() -> None:
    result = run_cli("run", "--suite", "nope")
    assert result.returncode == 2
    assert "invalid choice" in result.stderr


def test_same_output_path_is_rejected(tmp_path: Path) -> None:
    path = tmp_path / "same.out"
    result = run_cli("run", "--suite", "edge", "--json", str(path), "--html", str(path))
    assert result.returncode == 2
    assert "different files" in result.stderr
    assert not path.exists()


def test_version_flag() -> None:
    result = run_cli("--version")
    assert result.returncode == 0
    assert "loglab 1.0.0" in result.stdout


def test_main_returns_one_on_threshold_failure(monkeypatch) -> None:
    document = run_benchmark(build_suite("edge"), bench_repeats=0)
    document["passed"] = False
    monkeypatch.setattr(cli, "run_benchmark", lambda *args, **kwargs: document)
    assert cli.main(["run", "--suite", "edge", "--bench-repeats", "0"]) == 1
