"""Command-line entry point."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Sequence

from . import __version__
from .algorithms import algorithm_names, get_algorithms
from .report import render_html
from .runner import ValidationError, run_benchmark
from .suites import DEFAULT_LIMIT, DEFAULT_SEED, SUITE_NAMES, build_suite


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="loglab",
        description=(
            "Offline log2 accuracy and speed benchmark. Compares atanh series, "
            "multiplicative CORDIC, and table interpolation against a high-precision "
            "Decimal reference."
        ),
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    subparsers = parser.add_subparsers(dest="command", required=True)

    run = subparsers.add_parser("run", help="run a deterministic benchmark suite")
    run.add_argument(
        "--suite",
        choices=SUITE_NAMES,
        default="edge",
        help="input suite (default: edge)",
    )
    run.add_argument(
        "--algorithm",
        action="append",
        choices=algorithm_names(),
        dest="algorithms",
        metavar="NAME",
        help="algorithm to include; repeatable (default: all three)",
    )
    run.add_argument(
        "--limit",
        type=int,
        default=DEFAULT_LIMIT,
        help=f"random suite sample count (default: {DEFAULT_LIMIT})",
    )
    run.add_argument(
        "--seed",
        type=int,
        default=DEFAULT_SEED,
        help=f"random suite seed (default: {DEFAULT_SEED})",
    )
    run.add_argument("--json", metavar="PATH", help="write the full result document as JSON")
    run.add_argument("--html", metavar="PATH", help="write a self-contained HTML report")
    run.add_argument(
        "--bench-repeats",
        type=int,
        default=3,
        help="timing repetitions per algorithm; 0 disables timing (default: 3)",
    )
    run.add_argument(
        "--quiet",
        action="store_true",
        help="suppress the stdout summary when --json is used",
    )
    return parser


def _write_text(path: str, text: str) -> None:
    destination = Path(path)
    with destination.open("w", encoding="utf-8", newline="\n") as handle:
        handle.write(text)


def _summary_line(document: dict) -> str:
    criteria = document["errors"]["criteria"]
    parts = [
        f"suite={document['suite']['name']}",
        f"samples={document['suite']['count']}",
        f"status={'pass' if document['passed'] else 'fail'}",
        f"sha256={document['errors_sha256'][:16]}",
    ]
    for name in document["algorithms"]:
        parts.append(f"{name}={'pass' if criteria[name]['passed'] else 'fail'}")
    return "loglab: " + " ".join(parts)


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command != "run":  # pragma: no cover - argparse enforces run
        parser.error("a command is required")

    try:
        if args.limit <= 0:
            raise ValueError("--limit must be a positive integer")
        if args.bench_repeats < 0:
            raise ValueError("--bench-repeats must be non-negative")
        if args.json and args.html and Path(args.json).resolve() == Path(args.html).resolve():
            raise ValueError("--json and --html must point to different files")
        suite = build_suite(args.suite, seed=args.seed, limit=args.limit)
        algorithms = get_algorithms(args.algorithms)
        document = run_benchmark(suite, algorithms, bench_repeats=args.bench_repeats)
        text = json.dumps(document, indent=2, sort_keys=True, allow_nan=False) + "\n"
        if args.json:
            _write_text(args.json, text)
        if args.html:
            _write_text(args.html, render_html(document))
        if args.json:
            if not args.quiet:
                print(_summary_line(document))
        else:
            sys.stdout.write(text)
        return 0 if document["passed"] else 1
    except (ValueError, OSError, ValidationError) as exc:
        print(f"loglab: error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
