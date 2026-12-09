# Log Accuracy Lab

**Offline log2 accuracy and speed benchmark: three implementations, one
high-precision reference, reproducible evidence.**  
对数算法精度与速度基准台

Log Accuracy Lab measures an atanh series, a multiplicative CORDIC, and a
256-interval table interpolation on the same deterministic inputs. It reports
absolute error, correctly-rounded-double ULP distance, near-one behavior, and
same-machine nanoseconds per call, then emits archivable JSON and a
self-contained HTML report.

## Why it exists

Hand-written or ported `log2` code is usually validated on a handful of
friendly inputs. That does not show the worst case, and relative error becomes
misleading as `x` approaches 1. Different algorithms are also rarely compared
on the same inputs with the same high-precision reference and the same report.
This tool fixes the inputs, the reference, the metrics, and the thresholds so a
regression can be detected by comparing a hash instead of eyeballing a plot.

The project is deliberately **not** a libm replacement, a reproduction of Intel
8087 microcode, or a claim of bit-identical agreement with any hardware or
platform math library.

## Implementations

| Name | Method | Notes |
|---|---|---|
| `series` | Centered atanh power series | Recentered into `[1/sqrt(2), sqrt(2)]`; 18 terms; shift folded into the exponent to avoid cancellation near 1. |
| `cordic` | Signed plus-factor multiplicative CORDIC | 52 factors; double-double running value and constant sum; short atanh residual correction. |
| `table` | 256-interval table with linear interpolation | Table built at import from the Decimal reference, not from `math.log2`. |

All three use exact `math.frexp` power-of-two reduction, accept only finite
positive doubles, and use only arithmetic plus `math.frexp` / `math.ldexp` in
their kernels. `math.log2` is never treated as truth.

## Features

- Three independent `log2` implementations with a shared exact exponent split.
- 60-significant-digit `decimal.Decimal` reference and correctly rounded double.
- Reduced absolute error, full absolute error, relative error, ordered-bit
  IEEE-754 ULP distance, and near-one bucketing.
- Primary criterion chosen from each algorithm's actual error mechanism, with
  thresholds declared in `loglab/thresholds.py` before implementation.
- Deterministic suites: `edge`, `per-exponent` (2,098 exponents), and fixed-seed
  `random` with near-one coverage.
- JSON with per-sample evidence and a canonical SHA-256 error digest.
- One-file offline HTML report with inline CSS, histogram SVG, and a sampled
  error-versus-magnitude scatter.
- Exit code reflects threshold status, making the CLI usable in CI.
- Standard-library runtime only; `pytest` is the sole development dependency.
- Static project/sample site under `site/` with relative assets.

## Requirements

- Python 3.11 or newer.
- No runtime dependencies, no network access, no secrets.

## Install

From a clean checkout:

```bash
python -m pip install -e .
```

With the test dependency:

```bash
python -m pip install -e ".[dev]"
```

## Quickstart

Three commands to install, test, and produce a complete report:

```bash
python -m pip install -e ".[dev]"
python -m pytest
python -m loglab run --suite random --limit 2000 --json results.json --html report.html
```

Open `report.html` directly from the filesystem. It contains no external
stylesheets, scripts, fonts, images, or trackers.

A fast edge-only run:

```bash
python -m loglab run --suite edge
```

This prints the full JSON document to stdout and exits `0` when all selected
criteria pass. To skip timing and compare only error evidence:

```bash
python -m loglab run --suite edge --bench-repeats 0
```

## Usage

```text
python -m loglab run [options]

--suite {edge,per-exponent,random}   input suite (default: edge)
--algorithm NAME                     series, cordic, or table; repeatable
--limit N                            random samples (default: 2000)
--seed N                             random seed (default: 20261209)
--json PATH                          write the full JSON document
--html PATH                          write the self-contained HTML report
--bench-repeats N                    timing repetitions; 0 disables timing
--quiet                              suppress the stdout summary with --json
```

Examples:

```bash
# Full exponent sweep, archived with a report
python -m loglab run --suite per-exponent --json sweep.json --html sweep.html

# Reproducible random run; errors can be compared by errors_sha256
python -m loglab run --suite random --limit 5000 --seed 20261209 \
  --json random.json --html random.html

# Only one implementation, no timing
python -m loglab run --suite edge --algorithm series --bench-repeats 0
```

Installed console script (after `pip install -e .`):

```bash
loglab run --suite edge --html report.html
```

## Configuration

There is no configuration file, environment variable, database, or account.
All configuration is command-line flags:

| Option | Default | Meaning |
|---|---|---|
| `--suite` | `edge` | `edge`, `per-exponent`, or `random` |
| `--algorithm` | all three | Repeat to select `series`, `cordic`, and/or `table` |
| `--limit` | `2000` | Random-suite sample count |
| `--seed` | `20261209` | Random-suite seed |
| `--json PATH` | stdout | Write the full result document |
| `--html PATH` | none | Write the self-contained report |
| `--bench-repeats` | `3` | Timing repetitions; `0` disables timing |
| `--quiet` | off | Suppress the stdout summary when `--json` is used |

The reference precision and declared thresholds are source constants rather
than runtime options so archived results remain comparable. See
`loglab/reference.py` and `loglab/thresholds.py`.

### Exit codes

| Code | Meaning |
|---|---|
| `0` | Every selected criterion passed and validation succeeded. |
| `1` | At least one declared criterion failed. A report/JSON is still produced. |
| `2` | Invalid arguments, invalid input, write failure, or internal validation error. |

When `--json` is supplied, stdout is a one-line summary (suppressed by
`--quiet`). Without `--json`, stdout is the full JSON document.

## Metrics

The JSON summary exposes both reduced and full errors to avoid hiding
information behind a single number.

- **`worst_abs_error`** — maximum absolute error of the *reduced* log2
  contribution after the algorithm's exact power-of-two exponent split. This is
  the declared primary metric for CORDIC and the table. Adding an exact integer
  exponent to the fractional result can round by half an ULP of the final large
  value; that representation cost is not an algorithm defect and is reported
  separately.
- **`worst_full_abs_error`** — maximum absolute error of the final double result
  against the 60-digit Decimal reference.
- **`worst_ulp_non_near_one`** — maximum number of representable doubles between
  the result and the correctly rounded reference, excluding the near-one bucket.
- **`worst_rel_error_non_near_one`** — maximum `abs(full error) / abs(log2(x))`
  over non-near-one samples. The near-one bucket is excluded because the
  denominator approaches zero; at `x = 1` an exact result is recorded as `0`.
  This metric is reported for comparison and is not a declared threshold.
- **`near_one_worst_abs_error`** — maximum full absolute error for
  `abs(x - 1) <= 1e-6`. Near one, `log2(x)` approaches zero and ULP distance is
  dominated by cancellation, so absolute error is the meaningful budget.
- **`ulp_histogram`** — counts of ULP distances for non-near-one samples, with
  fixed buckets `0`, `1`, `2`, `3-4`, `5-8`, `9-16`, `17-64`, `65+`.

### Declared thresholds

| Algorithm | Primary metric | Limit | Secondary metric | Secondary limit |
|---|---|---:|---|---:|
| `series` | `worst_ulp_non_near_one` | 8 | `near_one_worst_abs_error` | `1e-15` |
| `cordic` | `worst_abs_error` (reduced) | `1e-15` | — | — |
| `table` | `worst_abs_error` (reduced) | `4e-6` | — | — |

The table threshold follows its analytic interpolation bound,
`h^2 / (8 ln 2) ≈ 2.75e-6` for 256 intervals, with margin. The thresholds are
contractual: do not widen them merely because a run failed. Change the
algorithm or justify a numerical redesign in review. The test suite pins the
declared values.

## Input suites

- `edge` (33 values): smallest subnormal, smallest normal, next-to-one values,
  powers of two, near-one and near-two values, and the largest finite double.
- `per-exponent` (2,098 values): one exact power of two for every exponent from
  `-1074` through `1023`.
- `random`: seeded generator over the full finite exponent range. Every tenth
  sample is a near-one value and every tenth is a small offset around one; the
  rest are log-uniform. The same seed and limit always produce the same inputs.

## Reproducibility

The `errors` section contains the inputs, reference values, per-algorithm
results, error metrics, criteria, and declared thresholds. It is serialized
canonically (sorted keys, compact separators, ASCII), then hashed into
`errors_sha256`. Two runs with the same suite, seed, limit, and implementation
produce the same errors and digest even if wall-clock timing differs. Timing
lives outside the digest.

The reference uses `decimal.Decimal` at 60 significant digits and
`float(Decimal)` for the correctly rounded double. It is independent of every
implementation under test and of the platform `math.log2`.

## Project structure

```text
loglab/
  algorithms.py   three implementations, shared reduction, CORDIC/table tables
  cli.py          argparse entry point and exit codes
  metrics.py      near-one bucket and ordered-bit ULP distance
  reference.py    Decimal reference and correctly rounded double
  report.py       self-contained HTML/CSS/SVG report
  runner.py       suites -> samples -> metrics -> JSON/digest -> timing
  suites.py       deterministic edge, per-exponent, and random inputs
  thresholds.py   declared thresholds and metric definitions
  validation.py   positive finite input validation
tests/            deterministic unit and CLI tests
site/             static project page and committed sample report
.github/workflows/ci.yml
```

## Testing

```bash
python -m pytest
```

The suite covers the reference values and rounding, ULP ordering and buckets,
every algorithm's known values, accuracy and monotonicity, invalid inputs,
suite determinism, threshold pass/fail logic, JSON reproducibility, HTML
escaping and offline constraints, site assets, and the CLI end to end. Tests
use no network and no secrets.

## Static site

`site/index.html` is a standalone project page with relative CSS and a committed
sample report at `site/sample-report.html`. Serve the folder with any static
server for GitHub Pages-compatible preview:

```bash
python -m http.server 8000 --directory site
```

The generated report is also usable directly through `file://`; the sample site
does not require a server.

## Limitations

- Not a libm, hardware, or Intel 8087 compatibility claim.
- Does not implement `exp`, trigonometry, SIMD, JIT, or GPU kernels.
- The reference is independent but is Decimal-based, not a formally verified
  arbitrary-precision library.
- CORDIC and table results are single doubles. Their reduced absolute error is
  the declared criterion; full ULP distance can be large when cancellation near
  one or final representation rounding dominates.
- Timing is same-machine and wall-clock only. It is excluded from the
  reproducibility digest and should not be compared across machines.
- Near-one ULP distances are reported but are not treated as a primary
  criterion because they are ill-conditioned by construction.
- The table is built at import with Decimal; import cost is not part of the
  per-call timing.

## License

MIT. See [LICENSE](LICENSE).
