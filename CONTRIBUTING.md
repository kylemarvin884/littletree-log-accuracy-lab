# Contributing

Thanks for improving Log Accuracy Lab. The project is intentionally small,
stdlib-only, and reproducible.

## Setup

```bash
python -m pip install -e ".[dev]"
python -m pytest
```

Run the main report smoke check too:

```bash
python -m loglab run --suite edge --bench-repeats 0 --json results.json --html report.html
```

Both output paths are repository-relative and ignored by git.

## Numerical changes

Accuracy thresholds are part of the project contract. They are declared in
`loglab/thresholds.py` and pinned by tests.

- Do **not** widen a threshold because a run failed. Fix the algorithm or
  propose a justified numerical redesign.
- State the error mechanism of any new algorithm and choose its primary metric
  before optimizing.
- Re-run `edge`, `per-exponent`, and several random seeds. Check reduced
  absolute error, full absolute error, non-near-one ULP distance, near-one
  absolute error, and monotonicity.
- Add a deterministic case to `loglab/suites.py` when fixing a boundary bug.
- Keep the reference independent of the implementations. Never use
  `math.log2` as ground truth.
- Keep tests offline. No network, credentials, or secrets.

## Code expectations

- Python 3.11+ and standard library only at runtime.
- Type hints on public interfaces and short docstrings explaining invariants.
- No placeholder implementations, fake tests, dead branches, or silent
  fallbacks.
- Keep the JSON error section deterministic; timing must stay outside the
  digest.
- Generated reports must remain self-contained and free of external asset
  references.

## Pull request checklist

```bash
python -m pytest
python -m loglab run --suite edge --bench-repeats 0
```

Include the `errors_sha256` from affected runs and explain any intentional
change to the digest. Update `CHANGELOG.md` for user-visible changes and
`BUILD.md` only when reproducing a release build.
