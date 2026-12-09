# Build and verification

Build date: 2026-12-09

## Environment

- Windows 10.0.26300, x64.
- Primary interpreter: CPython 3.14.7.
- Compatibility smoke interpreter: CPython 3.11.16.
- Runtime dependencies: none (standard library only).
- Development dependency: `pytest==9.1.1`.
- No secrets, network calls, or paid services are used by the benchmark or
  tests.

## Exact commands and results

### Install

```bash
python -m pip install -e ".[dev]"
```

Result: `Successfully installed loglab-1.0.0`. The console entry point worked:

```bash
loglab --version
# loglab 1.0.0
```

### Test suite

```bash
python -m pytest -q
```

Result: `85 passed` (typically about 2 seconds; after the final metric and
threshold changes).

### Edge acceptance run

```bash
python -m loglab run --suite edge --bench-repeats 0 --json edge314.json --quiet
```

Result: exit code `0`. `passed=true`, all three criteria passed.

Digest:
`9719cc3732af0a180c29c401cddc70b456accba390989f6a6683919fbb469c1c`

| Algorithm | `worst_abs_error` (reduced) | `worst_rel_error_non_near_one` | `worst_ulp_non_near_one` | `near_one_count` | `near_one_worst_abs_error` |
|---|---:|---:|---:|---:|---:|
| series | 1.4678454414354876e-16 | 2.468494648325687e-16 | 2 | 9 | 3.3367201142904875e-23 |
| cordic | 1.2455070057656556e-16 | 2.327867630140599e-16 | 2 | 9 | 9.245970510799914e-17 |
| table | 2.01478663176789e-06 | 4.643493942028888e-06 | 22002762381 | 9 | 2.8103751230618267e-10 |

The same command without `--json` printed a complete JSON document to stdout
and exited `0`; its top-level keys were `algorithms`, `errors`,
`errors_sha256`, `passed`, `schema`, `suite`, `timing`, `tool_version`, and
`validation`.

### Full documented quickstart report

```bash
python -m loglab run --suite random --limit 2000 --json results.json --html report.html
```

Result: exit code `0`; stdout:

```text
loglab: suite=random samples=2000 status=pass sha256=5c48de3da634f348 series=pass cordic=pass table=pass
```

Error digest:
`5c48de3da634f348244fc0d069507a03c225759ed3b26f55a4482acc1d0cc705`

Run again with the same seed and limit:

```bash
python -m loglab run --suite random --limit 2000 --json results2.json --quiet
```

Result: `errors` sections were identical and both digests were
`5c48de3da634f348...`, confirming error reproducibility.

Generated `report.html` checks:

- No `http://` substring.
- No `https://` substring.
- No `<script` element.
- Contains inline `<svg`.
- Size: 169,436 bytes.

### Per-exponent sweep

```bash
python -m loglab run --suite per-exponent --bench-repeats 0 --json per-exponent.json --quiet
```

Result: exit code `0`; suite count `2098`; `passed=true`; digest prefix
`d351d75d94e81452`.

### Larger random run

```bash
python -m loglab run --suite random --limit 10000 --seed 20261209 --bench-repeats 0 --json random10k.json --quiet
```

Result: exit code `0`; `passed=true`; digest prefix `902c014a7b6abcc1`.
Observed reduced errors: series `3.1266043964973477e-16`, CORDIC
`2.134688244385754e-16`, table `2.740821174328375e-06`. Worst non-near-one
relative errors were series `2.880002718315154e-16`, CORDIC
`1.0230896508694204e-10`, table `0.0019475202898713256`.

### Python 3.11 compatibility smoke check

```bash
python3.11 -m compileall -q loglab
python3.11 -m loglab run --suite edge --bench-repeats 0 --json edge311.json --quiet
```

Result: compile exit `0`; edge run exit `0`; the errors digest matched the
Python 3.14 edge digest exactly:
`9719cc3732af0a180c29c401cddc70b456accba390989f6a6683919fbb469c1c`.

The full pytest suite was not run under 3.11 locally because that interpreter is
an externally managed uv installation without pytest and with system
modification blocked. CI is configured to run pytest on Python 3.11 and 3.13.
The 3.11 compile and end-to-end CLI smoke check passed.

### Static site

```bash
python -m loglab run --suite random --limit 300 --seed 20261209 \
  --bench-repeats 3 --json sample-tmp.json --html site/sample-report.html --quiet
```

Result: exit code `0`; `site/sample-report.html` generated (154,309 bytes) with
no `http://`, no `https://`, and no `<script`. Site tests verify relative asset
paths and offline constraints.

## Known limitations

- Timing is wall-clock and machine-specific; it is deliberately excluded from
  `errors_sha256`. The sample report's nanoseconds are from this build machine.
- Absolute thresholds apply to the reduced log2 fraction. Full absolute error
  and ULP distance are reported separately; full error at extreme exponents is
  dominated by double representation.
- Near-one ULP distance is ill-conditioned and is not a primary criterion.
- Cross-version digest equality was observed for the edge suite on CPython
  3.11.16 and 3.14.7. A different `decimal` implementation could change the
  60-digit reference in its last digits; treat digests as reproducible for the
  same Python/Decimal build.
- The static site is a project page plus a committed sample report, not a web
  service.
