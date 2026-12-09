from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"


def test_site_files_exist() -> None:
    assert (SITE / "index.html").is_file()
    assert (SITE / "styles.css").is_file()
    assert (SITE / "sample-report.html").is_file()


def test_site_uses_relative_assets_and_no_trackers() -> None:
    index = (SITE / "index.html").read_text(encoding="utf-8")
    assert 'href="styles.css"' in index
    assert 'href="sample-report.html"' in index
    assert 'lang="en"' in index
    assert "<main" in index
    assert "<h1" in index
    assert "http://" not in index
    assert "https://" not in index
    assert "<script" not in index.lower()
    assert "<iframe" not in index.lower()


def test_site_stylesheet_is_offline() -> None:
    css = (SITE / "styles.css").read_text(encoding="utf-8")
    assert "@media" in css
    assert "@import" not in css
    assert "url(" not in css.lower()
    assert "http://" not in css
    assert "https://" not in css


def test_sample_report_is_offline_and_complete() -> None:
    report = (SITE / "sample-report.html").read_text(encoding="utf-8")
    assert report.startswith("<!DOCTYPE html>")
    assert "Log Accuracy Lab" in report
    assert "<svg" in report
    assert "Declared thresholds" in report
    assert "http://" not in report
    assert "https://" not in report
    assert "<script" not in report.lower()
