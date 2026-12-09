# Changelog

All notable changes to this project are documented here. The format follows
Keep a Changelog, and the project follows semantic versioning.

## [1.0.0] - 2026-12-09

### Added

- Three log2 implementations: centered atanh series, signed plus-factor
  multiplicative CORDIC with double-double state, and 256-interval table
  interpolation.
- Independent 60-digit `decimal.Decimal` reference and correctly rounded double
  comparison.
- Reduced absolute error, full absolute error, relative error, ordered-bit
  IEEE-754 ULP distance, near-one bucket, and ULP histogram.
- Declared per-algorithm primary criteria and thresholds in
  `loglab/thresholds.py`.
- Deterministic `edge`, `per-exponent`, and fixed-seed `random` input suites.
- JSON result documents with per-sample evidence and a canonical
  `errors_sha256` reproducibility digest.
- Exit codes for threshold pass, threshold failure, and usage errors.
- Self-contained HTML report with inline CSS, ULP histogram SVG, sampled
  error-versus-magnitude scatter, threshold table, and reproducibility hash.
- Static project page and committed sample report under `site/`.
- Pytest suite, GitHub Actions CI, README, CONTRIBUTING, SECURITY, BUILD, and
  MIT license.
