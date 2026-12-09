# Security Policy

## Supported versions

Security fixes are applied to the current 1.x line.

## Threat model

Log Accuracy Lab is an offline numerical benchmark and report generator.

- It makes no network requests at runtime.
- It requires no credentials, API keys, cookies, or environment secrets.
- Its inputs are finite positive floats generated locally or supplied through
  the CLI; users cannot submit arbitrary file contents as benchmark inputs.
- The HTML report contains only numeric results, fixed labels, and static CSS.
  Dynamic text such as suite names is HTML-escaped. There are no scripts,
  external stylesheets, fonts, images, or trackers.
- JSON and HTML output paths are chosen by the invoking user. The CLI refuses
  to use the same path for both outputs and reports filesystem errors with exit
  code 2.

## Reporting a vulnerability

Report suspected vulnerabilities privately through the repository host's
security advisory feature rather than a public issue. Include the version,
operating system, a minimal reproduction, and the `errors_sha256` when
relevant.

Do not include real credentials, private keys, tokens, cookies, or personal
data in reports or issue attachments. This project never needs them.
