from __future__ import annotations

import copy
from html.parser import HTMLParser

import pytest

from loglab.report import render_html
from loglab.runner import run_benchmark
from loglab.suites import build_suite


class _Parser(HTMLParser):
    def error(self, message):  # pragma: no cover - legacy API
        raise AssertionError(message)


@pytest.fixture(scope="module")
def document():
    return run_benchmark(
        build_suite("random", seed=11, limit=40),
        bench_repeats=0,
    )


@pytest.fixture(scope="module")
def html(document) -> str:
    return render_html(document)


def test_report_is_self_contained(html: str) -> None:
    assert html.startswith("<!DOCTYPE html>")
    assert "http://" not in html
    assert "https://" not in html
    assert "<script" not in html.lower()
    assert "url(" not in html.lower()
    assert "cdn" not in html.lower()


def test_report_has_required_visuals_and_tables(html: str) -> None:
    assert "<svg" in html
    assert 'role="img"' in html
    assert "aria-labelledby" in html
    assert "ULP distance histogram" in html
    assert "Error versus magnitude" in html
    assert "Declared thresholds" in html
    assert "Near-one bucket" in html
    assert "Relative error" in html
    assert "Reproducibility" in html
    assert "<table" in html


def test_report_contains_digest_and_values(html: str, document) -> None:
    assert document["errors_sha256"] in html
    assert "PASS" in html
    assert "series" in html
    assert "cordic" in html
    assert "table" in html


def test_report_escapes_dynamic_suite_name(document) -> None:
    unsafe = copy.deepcopy(document)
    unsafe["suite"]["name"] = '<bad & "name">'
    rendered = render_html(unsafe)
    assert '<bad & "name">' not in rendered
    assert "&lt;bad &amp; &quot;name&quot;&gt;" in rendered


def test_report_parses_as_html(html: str) -> None:
    parser = _Parser()
    parser.feed(html)
    parser.close()
