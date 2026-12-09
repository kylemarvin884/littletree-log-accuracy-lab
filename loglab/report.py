"""Self-contained HTML report with inline CSS and SVG.

The generated document contains no scripts, external stylesheets, fonts, or
network references.  It can be opened directly from ``file://``.
"""

from __future__ import annotations

import math
from html import escape
from typing import Any

from .algorithms import ALGORITHMS
from .metrics import ULP_BUCKETS
from .thresholds import NEAR_ONE_ABS

_SERIES_COLORS = {
    "series": "#2563eb",
    "cordic": "#b45309",
    "table": "#047857",
}

_CSS = """
:root {
  color-scheme: light dark;
  --bg: #f7f8fa;
  --panel: #ffffff;
  --ink: #17202a;
  --muted: #5b6775;
  --line: #d8dee6;
  --accent: #1d4ed8;
  --pass-bg: #e7f6ec;
  --pass-ink: #14532d;
  --fail-bg: #fdecec;
  --fail-ink: #7f1d1d;
  --code-bg: #eef1f5;
}
@media (prefers-color-scheme: dark) {
  :root {
    --bg: #10141a;
    --panel: #171d25;
    --ink: #e7ecf2;
    --muted: #a9b4c2;
    --line: #2c3540;
    --accent: #93b4ff;
    --pass-bg: #12351f;
    --pass-ink: #a7f3c4;
    --fail-bg: #3a1717;
    --fail-ink: #ffc9c9;
    --code-bg: #222a34;
  }
}
* { box-sizing: border-box; }
body {
  margin: 0;
  background: var(--bg);
  color: var(--ink);
  font-family: system-ui, -apple-system, "Segoe UI", Roboto, sans-serif;
  line-height: 1.55;
}
main { max-width: 1120px; margin: 0 auto; padding: 2rem 1rem 4rem; }
header { padding: 1rem 0 1.5rem; border-bottom: 1px solid var(--line); }
h1 { margin: 0 0 .35rem; font-size: clamp(1.8rem, 4vw, 2.7rem); letter-spacing: -.02em; }
h2 { margin: 2.2rem 0 .8rem; font-size: 1.35rem; }
h3 { margin: 1.4rem 0 .5rem; font-size: 1.05rem; }
p { margin: .5rem 0; }
.lede { color: var(--muted); max-width: 75ch; }
.meta { display: flex; flex-wrap: wrap; gap: .5rem 1.25rem; color: var(--muted); font-size: .92rem; }
.mono, code, pre, table.data { font-family: ui-monospace, SFMono-Regular, Consolas, "Liberation Mono", monospace; }
code { background: var(--code-bg); padding: .12rem .32rem; border-radius: .3rem; }
pre { background: var(--code-bg); padding: 1rem; border-radius: .55rem; overflow-x: auto; }
.cards { display: grid; grid-template-columns: repeat(auto-fit, minmax(190px, 1fr)); gap: .8rem; margin: 1rem 0; }
.card { background: var(--panel); border: 1px solid var(--line); border-radius: .7rem; padding: .85rem 1rem; }
.card .label { color: var(--muted); font-size: .8rem; text-transform: uppercase; letter-spacing: .06em; }
.card .value { font-size: 1.2rem; font-weight: 650; margin-top: .15rem; }
.badge { display: inline-block; padding: .15rem .55rem; border-radius: 999px; font-weight: 700; font-size: .8rem; letter-spacing: .03em; }
.badge.pass { background: var(--pass-bg); color: var(--pass-ink); }
.badge.fail { background: var(--fail-bg); color: var(--fail-ink); }
.scroll { overflow-x: auto; border: 1px solid var(--line); border-radius: .7rem; background: var(--panel); }
table.data { width: 100%; border-collapse: collapse; font-size: .86rem; }
table.data caption { text-align: left; color: var(--muted); padding: .7rem .9rem .2rem; }
table.data th, table.data td { padding: .55rem .7rem; border-bottom: 1px solid var(--line); text-align: left; vertical-align: top; }
table.data th { color: var(--muted); font-weight: 650; white-space: nowrap; }
table.data tr:last-child td { border-bottom: 0; }
.num { text-align: right; font-variant-numeric: tabular-nums; white-space: nowrap; }
.figure { background: var(--panel); border: 1px solid var(--line); border-radius: .7rem; padding: .8rem; margin: 1rem 0; }
.figure svg { display: block; width: 100%; height: auto; }
.figure figcaption { color: var(--muted); font-size: .86rem; margin-top: .5rem; }
svg .axis { stroke: var(--line); stroke-width: 1; }
svg .grid { stroke: var(--line); stroke-width: 1; stroke-dasharray: 3 4; }
svg .tick { fill: var(--muted); font-size: 11px; }
svg .axis-label { fill: var(--muted); font-size: 12px; }
svg .legend { fill: var(--ink); font-size: 12px; }
ul, ol { padding-left: 1.3rem; }
li { margin: .3rem 0; }
footer { margin-top: 3rem; padding-top: 1rem; border-top: 1px solid var(--line); color: var(--muted); font-size: .86rem; }
@media (max-width: 640px) {
  main { padding: 1.1rem .7rem 3rem; }
  table.data th, table.data td { padding: .45rem .5rem; }
}
"""


def _fmt(value: float | int | None, digits: int = 3) -> str:
    if value is None:
        return "n/a"
    if value == 0:
        return "0"
    return f"{value:.{digits}e}"


def _fmt_int(value: int | None) -> str:
    if value is None:
        return "n/a"
    return f"{value:,}"


def _badge(passed: bool) -> str:
    kind = "pass" if passed else "fail"
    label = "PASS" if passed else "FAIL"
    return f'<span class="badge {kind}">{label}</span>'


def _histogram_svg(errors: dict[str, Any], algorithms: list[str]) -> str:
    width, height = 860, 350
    left, right, top, bottom = 70, 20, 42, 62
    plot_w = width - left - right
    plot_h = height - top - bottom
    summary = errors["summary"]
    counts = {
        name: summary[name]["ulp_histogram"]
        for name in algorithms
    }
    max_count = max(
        (counts[name][label] for name in algorithms for label in ULP_BUCKETS),
        default=0,
    )
    max_count = max(max_count, 1)
    group_w = plot_w / len(ULP_BUCKETS)
    bar_w = group_w / (len(algorithms) + 1.4)

    parts = [
        f'<svg viewBox="0 0 {width} {height}" role="img" aria-labelledby="ulp-title ulp-desc">',
        '<title id="ulp-title">ULP distance histogram</title>',
        '<desc id="ulp-desc">Grouped bars of ULP distance from the correctly rounded '
        "reference for samples outside the near-one bucket. Lower is better.</desc>",
    ]
    # horizontal grid and count ticks
    tick_count = 4
    for t in range(tick_count + 1):
        y = top + plot_h - (t / tick_count) * plot_h
        value = round(max_count * t / tick_count)
        parts.append(f'<line class="grid" x1="{left}" y1="{y:.1f}" x2="{left + plot_w}" y2="{y:.1f}"/>')
        parts.append(f'<text class="tick" x="{left - 8}" y="{y + 4:.1f}" text-anchor="end">{value}</text>')
    parts.append(f'<line class="axis" x1="{left}" y1="{top}" x2="{left}" y2="{top + plot_h}"/>')
    parts.append(f'<line class="axis" x1="{left}" y1="{top + plot_h}" x2="{left + plot_w}" y2="{top + plot_h}"/>')

    for bucket_index, label in enumerate(ULP_BUCKETS):
        base_x = left + bucket_index * group_w
        for algo_index, name in enumerate(algorithms):
            count = counts[name][label]
            bar_h = (count / max_count) * plot_h
            x = base_x + (algo_index + 0.7) * bar_w
            y = top + plot_h - bar_h
            color = _SERIES_COLORS.get(name, "#555")
            parts.append(
                f'<rect x="{x:.1f}" y="{y:.1f}" width="{max(bar_w - 2, 1):.1f}" '
                f'height="{bar_h:.1f}" fill="{color}" rx="1.5">'
                f"<title>{escape(name)}: {label} ULP, {count} samples</title></rect>"
            )
        label_x = base_x + group_w / 2
        parts.append(
            f'<text class="tick" x="{label_x:.1f}" y="{top + plot_h + 20}" '
            f'text-anchor="middle">{escape(label)}</text>'
        )
    parts.append(
        f'<text class="axis-label" x="{left + plot_w / 2:.1f}" y="{height - 12}" '
        'text-anchor="middle">ULP distance from correctly rounded reference (non-near-one samples)</text>'
    )
    # legend
    legend_x = left
    for name in algorithms:
        color = _SERIES_COLORS.get(name, "#555")
        parts.append(f'<rect x="{legend_x}" y="12" width="12" height="12" fill="{color}" rx="2"/>')
        parts.append(f'<text class="legend" x="{legend_x + 18}" y="23">{escape(name)}</text>')
        legend_x += 105
    parts.append("</svg>")
    return "".join(parts)


def _scatter_svg(errors: dict[str, Any], algorithms: list[str]) -> str:
    samples = errors["samples"]
    if not samples:
        return ""
    step = max(1, len(samples) // 300)
    width, height = 860, 390
    left, right, top, bottom = 80, 24, 44, 64
    plot_w = width - left - right
    plot_h = height - top - bottom
    x_min, x_max = -12.0, 4.0
    y_min, y_max = -18.0, -4.0

    def x_pos(value: float) -> float:
        clipped = min(max(math.log10(max(abs(value), 10.0**x_min)), x_min), x_max)
        return left + (clipped - x_min) / (x_max - x_min) * plot_w

    def y_pos(value: float) -> float:
        clipped = min(max(math.log10(max(value, 10.0**y_min)), y_min), y_max)
        return top + (1.0 - (clipped - y_min) / (y_max - y_min)) * plot_h

    parts = [
        f'<svg viewBox="0 0 {width} {height}" role="img" aria-labelledby="scatter-title scatter-desc">',
        '<title id="scatter-title">Reduced absolute error versus magnitude</title>',
        '<desc id="scatter-desc">A sampled scatter of reduced absolute error against the '
        "magnitude of log2(x), both on logarithmic axes. Points below the plot floor are clamped.</desc>",
    ]
    for x_tick in (-12, -8, -4, 0, 4):
        x = left + (x_tick - x_min) / (x_max - x_min) * plot_w
        parts.append(f'<line class="grid" x1="{x:.1f}" y1="{top}" x2="{x:.1f}" y2="{top + plot_h}"/>')
        parts.append(f'<text class="tick" x="{x:.1f}" y="{top + plot_h + 18}" text-anchor="middle">1e{x_tick}</text>')
    for y_tick in (-18, -14, -10, -6):
        y = top + (1.0 - (y_tick - y_min) / (y_max - y_min)) * plot_h
        parts.append(f'<line class="grid" x1="{left}" y1="{y:.1f}" x2="{left + plot_w}" y2="{y:.1f}"/>')
        parts.append(f'<text class="tick" x="{left - 8}" y="{y + 4:.1f}" text-anchor="end">1e{y_tick}</text>')
    parts.append(f'<line class="axis" x1="{left}" y1="{top}" x2="{left}" y2="{top + plot_h}"/>')
    parts.append(f'<line class="axis" x1="{left}" y1="{top + plot_h}" x2="{left + plot_w}" y2="{top + plot_h}"/>')

    for record in samples[::step]:
        magnitude = abs(record["ref"])
        for name in algorithms:
            error = record[name]["abs_error"]
            color = _SERIES_COLORS.get(name, "#555")
            parts.append(
                f'<circle cx="{x_pos(magnitude):.1f}" cy="{y_pos(error):.1f}" r="2.1" '
                f'fill="{color}" opacity="0.65">'
                f"<title>{escape(name)}: |log2(x)|={magnitude:.6g}, reduced abs error={error:.6g}</title>"
                "</circle>"
            )
    parts.append(
        f'<text class="axis-label" x="{left + plot_w / 2:.1f}" y="{height - 12}" '
        'text-anchor="middle">abs(log2(x)) (log scale)</text>'
    )
    parts.append(
        f'<text class="axis-label" x="18" y="{top + plot_h / 2:.1f}" text-anchor="middle" '
        f'transform="rotate(-90 18 {top + plot_h / 2:.1f})">reduced absolute error (log scale)</text>'
    )
    legend_x = left
    for name in algorithms:
        color = _SERIES_COLORS.get(name, "#555")
        parts.append(f'<circle cx="{legend_x + 5}" cy="16" r="4" fill="{color}"/>')
        parts.append(f'<text class="legend" x="{legend_x + 14}" y="20">{escape(name)}</text>')
        legend_x += 105
    parts.append("</svg>")
    return "".join(parts)


def render_html(document: dict[str, Any]) -> str:
    """Render a complete, offline HTML report for a result document."""

    suite = document["suite"]
    errors = document["errors"]
    summary = errors["summary"]
    criteria = errors["criteria"]
    validation = document.get("validation", {})
    timing = document.get("timing", {})
    algorithms = list(document["algorithms"])
    passed = bool(document["passed"])
    status = "All declared criteria pass" if passed else "One or more criteria failed"
    suite_label = escape(str(suite["name"]))
    seed_text = "n/a" if suite["seed"] is None else str(suite["seed"])
    limit_text = "n/a" if suite["limit"] is None else str(suite["limit"])

    cards = [
        ("Verdict", _badge(passed)),
        ("Samples", _fmt_int(suite["count"])),
        ("Suite", f'<span class="mono">{suite_label}</span>'),
        ("Errors SHA-256", f'<span class="mono">{escape(document["errors_sha256"][:16])}...</span>'),
    ]
    cards_html = "".join(
        f'<div class="card"><div class="label">{escape(label)}</div>'
        f'<div class="value">{value}</div></div>'
        for label, value in cards
    )

    threshold_rows: list[str] = []
    for name in algorithms:
        entry = criteria[name]
        threshold_rows.append(
            "<tr>"
            f"<td><span class=\"mono\">{escape(name)}</span></td>"
            f"<td>{escape(entry['metric'])}</td>"
            f"<td class=\"num\">{_fmt(entry['observed'])}</td>"
            f"<td class=\"num\">{_fmt(entry['limit'])}</td>"
            f"<td>{_badge(entry['passed'])}</td>"
            f"<td>{escape(entry['rationale'])}</td>"
            "</tr>"
        )
        secondary = entry.get("secondary")
        if secondary:
            threshold_rows.append(
                "<tr>"
                f"<td><span class=\"mono\">{escape(name)}</span> (secondary)</td>"
                f"<td>{escape(secondary['metric'])}</td>"
                f"<td class=\"num\">{_fmt(secondary['observed'])}</td>"
                f"<td class=\"num\">{_fmt(secondary['limit'])}</td>"
                f"<td>{_badge(secondary['passed'])}</td>"
                "<td>Absolute-error budget in the near-one bucket.</td>"
                "</tr>"
            )

    comparison_rows: list[str] = []
    for name in algorithms:
        metrics = summary[name]
        timing_entry = timing.get(name, {})
        ns = timing_entry.get("ns_per_call")
        comparison_rows.append(
            "<tr>"
            f"<td><span class=\"mono\">{escape(name)}</span></td>"
            f"<td>{escape(ALGORITHMS[name].description)}</td>"
            f"<td class=\"num\">{_fmt(metrics['worst_abs_error'])}</td>"
            f"<td class=\"num\">{_fmt(metrics['worst_full_abs_error'])}</td>"
            f"<td class=\"num\">{_fmt(metrics['worst_rel_error_non_near_one'])}</td>"
            f"<td class=\"num\">{_fmt_int(metrics['worst_ulp_non_near_one'])}</td>"
            f"<td class=\"num\">{_fmt_int(metrics['near_one_count'])}</td>"
            f"<td class=\"num\">{_fmt(metrics['near_one_worst_abs_error'])}</td>"
            f"<td class=\"num\">{'n/a' if ns is None else f'{ns:,.0f}'}</td>"
            "</tr>"
        )

    histogram = _histogram_svg(errors, algorithms)
    scatter = _scatter_svg(errors, algorithms)

    hash_full = escape(document["errors_sha256"])
    monotonic_pairs = validation.get("monotonic_pairs_checked", 0)
    title = f"Log Accuracy Lab report: {suite_label}"

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<style>{_CSS}</style>
</head>
<body>
<main>
<header>
<h1>Log Accuracy Lab</h1>
<p class="lede">A deterministic offline benchmark of three log2 implementations against a
60-digit decimal reference. Error metrics are reproducible from the seed and suite;
wall-clock timings are machine-specific.</p>
<div class="meta">
<span>Suite: <strong class="mono">{suite_label}</strong></span>
<span>Samples: <strong>{_fmt_int(suite["count"])}</strong></span>
<span>Seed: <strong class="mono">{escape(seed_text)}</strong></span>
<span>Limit: <strong class="mono">{escape(limit_text)}</strong></span>
<span>Schema: <strong class="mono">{escape(document["schema"])}</strong></span>
<span>Tool: <strong class="mono">{escape(document["tool_version"])}</strong></span>
</div>
</header>

<section aria-labelledby="verdict-heading">
<h2 id="verdict-heading">Verdict</h2>
<div class="cards">{cards_html}</div>
<p>{_badge(passed)} <strong>{escape(status)}</strong>.
Finite-output check: {_badge(bool(validation.get("finite")))}.
Monotonicity check: {_badge(bool(validation.get("monotonic")))} across
{_fmt_int(monotonic_pairs)} separated sample pairs.</p>
</section>

<section aria-labelledby="thresholds-heading">
<h2 id="thresholds-heading">Declared thresholds</h2>
<p>Thresholds were fixed in source before implementation. The primary metric reflects
each algorithm's error mechanism; the report also exposes full absolute error and ULP
distance so weaknesses are not hidden by the chosen criterion.</p>
<div class="scroll">
<table class="data">
<caption>Threshold comparison and rationale</caption>
<thead><tr><th>Algorithm</th><th>Metric</th><th class="num">Observed</th><th class="num">Limit</th><th>Result</th><th>Why</th></tr></thead>
<tbody>{''.join(threshold_rows)}</tbody>
</table>
</div>
</section>

<section aria-labelledby="comparison-heading">
<h2 id="comparison-heading">Algorithm comparison</h2>
<div class="scroll">
<table class="data">
<caption>Error and speed metrics. Reduced absolute error excludes exact power-of-two exponent contribution.</caption>
<thead><tr><th>Algorithm</th><th>Method</th><th class="num">Worst reduced abs</th><th class="num">Worst full abs</th><th class="num">Worst relative (non-near-one)</th><th class="num">Worst ULP (non-near-one)</th><th class="num">Near-one samples</th><th class="num">Near-one worst abs</th><th class="num">ns/call</th></tr></thead>
<tbody>{''.join(comparison_rows)}</tbody>
</table>
</div>
</section>

<section aria-labelledby="histogram-heading">
<h2 id="histogram-heading">ULP distance distribution</h2>
<figure class="figure">
{histogram}
<figcaption>Counts exclude the near-one bucket, where log2(x) approaches zero and ULP
distance is dominated by cancellation. Exact counts are also present in the JSON samples
and in the summary below.</figcaption>
</figure>
<details>
<summary>Exact ULP histogram counts</summary>
<div class="scroll">
<table class="data">
<caption>ULP distance counts for non-near-one samples</caption>
<thead><tr><th>Algorithm</th>{''.join(f'<th class="num">{escape(label)}</th>' for label in ULP_BUCKETS)}</tr></thead>
<tbody>{''.join('<tr><td class="mono">' + escape(name) + '</td>' + ''.join(f'<td class="num">{_fmt_int(summary[name]["ulp_histogram"][label])}</td>' for label in ULP_BUCKETS) + '</tr>' for name in algorithms)}</tbody>
</table>
</div>
</details>
</section>

<section aria-labelledby="scatter-heading">
<h2 id="scatter-heading">Error versus magnitude</h2>
<figure class="figure">
{scatter}
<figcaption>A deterministic sample (at most about 300 points per algorithm) of reduced
absolute error against the magnitude of log2(x), both on logarithmic axes. Values below
1e-18 or above 1e-4 are clamped to the plot bounds.</figcaption>
</figure>
</section>

<section aria-labelledby="nearone-heading">
<h2 id="nearone-heading">Near-one bucket</h2>
<p>A sample is in the near-one bucket when <code>abs(x - 1) &lt;= {NEAR_ONE_ABS:g}</code>.
There, full absolute error is the primary budget; ULP distance is reported for completeness
but can be enormous because log2(x) itself is tiny.</p>
<div class="scroll">
<table class="data">
<caption>Near-one absolute-error results</caption>
<thead><tr><th>Algorithm</th><th class="num">Samples</th><th class="num">Worst full abs error</th><th>At x</th><th class="num">Worst ULP (all samples)</th><th>At x</th></tr></thead>
<tbody>{''.join(
    '<tr>'
    f'<td class="mono">{escape(name)}</td>'
    f'<td class="num">{_fmt_int(summary[name]["near_one_count"])}</td>'
    f'<td class="num">{_fmt(summary[name]["near_one_worst_abs_error"])}</td>'
    f'<td class="mono">{_fmt(summary[name]["near_one_worst_abs_error_x"], 6)}</td>'
    f'<td class="num">{_fmt_int(summary[name]["worst_ulp"])}</td>'
    f'<td class="mono">{_fmt(summary[name]["worst_ulp_x"], 6)}</td>'
    '</tr>'
    for name in algorithms
)}</tbody>
</table>
</div>
</section>

<section aria-labelledby="repro-heading">
<h2 id="repro-heading">Reproducibility</h2>
<p>Errors are deterministic for the same suite, seed, limit, and implementation. The
canonical errors section is serialized with sorted keys and compact separators, then hashed:</p>
<p><code>{hash_full}</code></p>
<p>Timing is sampled separately and is not part of this hash. Compare hashes when archiving
results or checking for numerical regressions.</p>
</section>

<section aria-labelledby="definitions-heading">
<h2 id="definitions-heading">Metric definitions</h2>
<ul>
<li><strong>Reduced absolute error:</strong> absolute error of the fractional log2
contribution after the algorithm's exact power-of-two exponent split. This is the primary
absolute metric for CORDIC and the table, because the final addition of an integer exponent
can be rounded to a double without any algorithmic defect.</li>
<li><strong>Full absolute error:</strong> absolute error of the final double result against
the 60-digit decimal reference. It includes final representation rounding.</li>
<li><strong>Relative error:</strong> full absolute error divided by the magnitude of
the reference log2. It is summarized outside the near-one bucket because
<code>log2(x)</code> approaches zero there and relative error becomes
ill-conditioned. At <code>x = 1</code> the reference is zero and the convention is
<code>0</code> for an exact result.</li>
<li><strong>ULP distance:</strong> number of representable doubles between the result and
the correctly rounded reference, computed from ordered IEEE-754 bit patterns.</li>
<li><strong>Near-one bucket:</strong> <code>abs(x - 1) &lt;= {NEAR_ONE_ABS:g}</code>.
Absolute error is used there because log2(x) approaches zero and relative or ULP error
becomes ill-conditioned.</li>
<li><strong>Platform baseline:</strong> <code>math.log2</code> is not used as truth and is
not benchmarked here.</li>
</ul>
</section>

<footer>
<p>Generated locally by Log Accuracy Lab {escape(document["tool_version"])}. This document
is self-contained: no scripts, external fonts, stylesheets, images, or trackers. It can be
opened from a local file and read offline.</p>
</footer>
</main>
</body>
</html>
"""
