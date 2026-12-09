# Review round 1, attempt 0: Correctness and engineering quality

- Verdict: **PASS**
- Lens: `correctness`
- Model: `opencode-go/deepseek-v4.1-flash`
- Date: 2026-12-09T10:15:59.025Z
- Policy OK: yes

## Summary

通读了 loglab 全部源码、9 个测试文件、CI、site 与全部文档，并在项目根目录和全新 venv（pip install -e ".[dev]"）中复跑：pytest 85 passed；edge、per-exponent、random(2000) 与 random(10000) 均退出 0，digest 9719cc37…、d351d75d…、5c48de3d…、902c014a… 与 BUILD.md 完全一致；两次 random(2000) 的 errors 与 errors_sha256 相同而 timing 不同；Python 3.11 compile + edge 运行 digest 与 3.14 一致；干净 venv 三条 README 命令可完成报告生成。用 150 位 Decimal 独立复核 2,829 个参考值，正确舍入 double 0 处不一致；5,528 点扫描中 series 最坏非 near-one ULP=4、cordic 缩减绝对误差 2.07e-16、table 2.74e-6，均低于声明阈值且无非单调。报告无 http/https/script/url()/外部资源，2 个 SVG 均可作为 XML 解析，分桶计数与 JSON 一致，site 样例报告 digest 与重新生成结果一致。未发现阻塞缺陷；非阻塞问题集中在 ULP 跨零文档定义、少量不可达分支、PLAN.md 与实现漂移和报告显示精度。

## Tests

- `python -m pytest -q` — **pass**
  
  ```
  85 passed in 2.02s
  ```
- `python -m loglab run --suite edge --bench-repeats 0` — **pass**
  
  ```
  exit 0; passed=true; errors_sha256=9719cc3732af0a18...
  ```
- `python -m loglab run --suite per-exponent --bench-repeats 0` — **pass**
  
  ```
  exit 0; passed=true; suite count 2098; digest d351d75d94e81452...
  ```
- `python -m loglab run --suite random --limit 2000 --json .reviewtmp/results.json --html .reviewtmp/report.html` — **pass**
  
  ```
  exit 0; loglab: suite=random samples=2000 status=pass sha256=5c48de3da634f348 series=pass cordic=pass table=pass
  ```
- `python -m loglab run --suite random --limit 2000 --json .reviewtmp/results_b.json --quiet (second run, comparisons)` — **pass**
  
  ```
  errors equal: True; errors_sha256 equal: True; timing differs: True
  ```
- `python -m loglab run --suite random --limit 10000 --seed 20261209 --bench-repeats 0` — **pass**
  
  ```
  exit 0 in 2.25s; digest 902c014a7b6abcc1; observed errors match BUILD.md
  ```
- `python3.11 -m compileall -q loglab && python3.11 -m loglab run --suite edge --bench-repeats 0` — **pass**
  
  ```
  compile ok; exit 0; digest 9719cc37... identical to Python 3.14
  ```
- `python -m venv .reviewtmp/venv2 && .reviewtmp/venv2/Scripts/python -m pip install -e ".[dev]"` — **pass**
  
  ```
  Successfully installed ... loglab-1.0.0 ... pytest-9.1.1
  ```
- `.reviewtmp/venv2/Scripts/python -m pytest -q` — **pass**
  
  ```
  85 passed in 2.53s
  ```
- `.reviewtmp/venv2/Scripts/python -m loglab run --suite random --limit 2000 --json .reviewtmp/results_fresh.json --html .reviewtmp/report_fresh.html` — **pass**
  
  ```
  exit 0; status=pass; sha256=5c48de3da634f348; report self-contained, 2 SVGs, 4 tables
  ```
- `python -m loglab run --suite nope; python -m loglab run --suite edge --algorithm bogus; python -m loglab run --suite edge --bench-repeats -1; python -m loglab run --suite edge --json .reviewtmp/nodir/x.json` — **pass**
  
  ```
  each exit 2 with a clear argparse/ValueError/OSError message
  ```
- `python -m loglab run --suite edge --bench-repeats 0 --json .reviewtmp/same.out --html ./.reviewtmp/same.out` — **pass**
  
  ```
  exit 2; '--json and --html must point to different files'; no file created
  ```

## Blocking findings

- none

## Non-blocking findings

- loglab/metrics.py: float_to_ordered() 将 -0.0 归一化为 0.0 后，负的最小次正规数与 0.0 的 ordered 值相差 2；实测 ulp_distance(-5e-324, 0.0) == 2，而 ulp_distance(0.0, 5e-324) == 1，与 docstring 中“相邻 double 映射为相邻整数（含跨零）”不完全一致。当前 near_one 桶按 |x-1|<=1e-6 定义，且非 near-one ULP 判据不会比较零附近结果，因此不影响任何阈值结论；但定义应修正。
- loglab/algorithms.py: _reduce_series 中 `elif m < _INV_SQRT2` 分支不可达：_reduce_binary 返回 m ∈ [1,2)，m 永远大于 0.707…；_table_mantissa 中 index<0 与 index>255 的钳位同样不可达。与 CONTRIBUTING 的“no dead branches”不符，但对数值结果无影响。
- PLAN.md: PLAN.md 与最终实现对不上：计划写默认 80 位 Decimal、near_one 用 |log2(x)| < 2^-10、CLI 用 `--algorithms`、报告含按指数箱线图；实现/README 是 60 位、|x-1|<=1e-6、可重复 `--algorithm`、误差-量级散点图。README/BUILD 内部一致，但阅读 PLAN.md 的人会被误导。
- loglab/report.py: near-one 表的“At x”用 _fmt(value, 6)（6 位小数）格式化，0.9999999999999999 会显示成 1.000000e+00，使“Worst ULP (all samples)”看起来发生在 x=1（实际 x=1 时结果精确为 0）。这是证据报告中最关键的输入之一，显示精度不足。
- loglab/report.py: 精确 ULP 分桶表放在默认折叠的 `<details>` 中；验收标准写的是断网打开可见“分桶表与阈值对照”。直方图与阈值表是可见的，精确计数表需点击一次才出现。
- tests/test_reference.py; tests/test_report.py: 少量冗余/弱断言：test_rounded_matches_float_of_decimal 只是重复 reference_rounded 的实现定义（reference_rounded 本身就是 float(reference_log2(x))），test_report_parses_as_html 依赖宽松的 HTMLParser，基本不会失败；其余 80+ 个测试均有真实数值/行为断言，因此这不构成门禁失败。

## Checked

- Read all loglab modules (algorithms, cli, metrics, reference, report, runner, suites, thresholds, validation, __main__), all 9 test files, README, PLAN, BUILD, CHANGELOG, CONTRIBUTING, SECURITY, pyproject.toml, CI workflow, and site assets.
- Ran python -m pytest -q in the project root and in a fresh venv; 85 passed both times.
- Ran edge, per-exponent, random(2000), random(10000), single-algorithm, and bench-repeats 0/1/2/3 variants; all exit 0, digests match BUILD.md.
- Verified errors and errors_sha256 are identical across two random(2000) runs while timing differs (timing excluded from digest).
- Cross-checked reference_log2/reference_rounded against 150-digit Decimal on 2,829 values (edge, per-exponent, random, near-one): max relative diff ~6.9e-60, zero float-rounding mismatches.
- Swept 5,528 values including table interval boundaries, nextafter around 1/2/sqrt2, powers of two, subnormals, and max finite: series max non-near-one ULP 4, cordic reduced abs 2.07e-16, table 2.74e-6, zero monotonic violations; table knots and powers of two exact.
- Brute-forced ULP distances with math.nextafter; confirmed adjacency except the signed-zero gap at -5e-324/0.0.
- Parsed generated report: no http/https, <script>, url(), link, img, or @import; both SVGs parse as XML; histogram counts match JSON; a forced-failing document renders FAIL badges; site/sample-report.html digest matches a fresh 300-sample run.
- Exercised CLI error paths (bad suite/algorithm, --limit 0, negative --bench-repeats, unwritable output path, identical --json/--html path); each returns 2 with a clear message.
- Verified console entry point, module entry point, Python 3.11 compile/run digest parity, and the README three-command quickstart from a clean venv.
- Grepped for secrets, absolute local filesystem paths, TODO/placeholder/stub text: none found; LICENSE, CI YAML, site links, and documented paths all valid.

## Raw review output

```text
<<<LITTLETREE_REVIEW>>>
{
  "verdict": "pass",
  "summary": "通读了 loglab 全部源码、9 个测试文件、CI、site 与全部文档，并在项目根目录和全新 venv（pip install -e \".[dev]\"）中复跑：pytest 85 passed；edge、per-exponent、random(2000) 与 random(10000) 均退出 0，digest 9719cc37…、d351d75d…、5c48de3d…、902c014a… 与 BUILD.md 完全一致；两次 random(2000) 的 errors 与 errors_sha256 相同而 timing 不同；Python 3.11 compile + edge 运行 digest 与 3.14 一致；干净 venv 三条 README 命令可完成报告生成。用 150 位 Decimal 独立复核 2,829 个参考值，正确舍入 double 0 处不一致；5,528 点扫描中 series 最坏非 near-one ULP=4、cordic 缩减绝对误差 2.07e-16、table 2.74e-6，均低于声明阈值且无非单调。报告无 http/https/script/url()/外部资源，2 个 SVG 均可作为 XML 解析，分桶计数与 JSON 一致，site 样例报告 digest 与重新生成结果一致。未发现阻塞缺陷；非阻塞问题集中在 ULP 跨零文档定义、少量不可达分支、PLAN.md 与实现漂移和报告显示精度。",
  "tests": [
    {
      "command": "python -m pytest -q",
      "status": "pass",
      "output": "85 passed in 2.02s"
    },
    {
      "command": "python -m loglab run --suite edge --bench-repeats 0",
      "status": "pass",
      "output": "exit 0; passed=true; errors_sha256=9719cc3732af0a18..."
    },
    {
      "command": "python -m loglab run --suite per-exponent --bench-repeats 0",
      "status": "pass",
      "output": "exit 0; passed=true; suite count 2098; digest d351d75d94e81452..."
    },
    {
      "command": "python -m loglab run --suite random --limit 2000 --json .reviewtmp/results.json --html .reviewtmp/report.html",
      "status": "pass",
      "output": "exit 0; loglab: suite=random samples=2000 status=pass sha256=5c48de3da634f348 series=pass cordic=pass table=pass"
    },
    {
      "command": "python -m loglab run --suite random --limit 2000 --json .reviewtmp/results_b.json --quiet (second run, comparisons)",
      "status": "pass",
      "output": "errors equal: True; errors_sha256 equal: True; timing differs: True"
    },
    {
      "command": "python -m loglab run --suite random --limit 10000 --seed 20261209 --bench-repeats 0",
      "status": "pass",
      "output": "exit 0 in 2.25s; digest 902c014a7b6abcc1; observed errors match BUILD.md"
    },
    {
      "command": "python3.11 -m compileall -q loglab && python3.11 -m loglab run --suite edge --bench-repeats 0",
      "status": "pass",
      "output": "compile ok; exit 0; digest 9719cc37... identical to Python 3.14"
    },
    {
      "command": "python -m venv .reviewtmp/venv2 && .reviewtmp/venv2/Scripts/python -m pip install -e \".[dev]\"",
      "status": "pass",
      "output": "Successfully installed ... loglab-1.0.0 ... pytest-9.1.1"
    },
    {
      "command": ".reviewtmp/venv2/Scripts/python -m pytest -q",
      "status": "pass",
      "output": "85 passed in 2.53s"
    },
    {
      "command": ".reviewtmp/venv2/Scripts/python -m loglab run --suite random --limit 2000 --json .reviewtmp/results_fresh.json --html .reviewtmp/report_fresh.html",
      "status": "pass",
      "output": "exit 0; status=pass; sha256=5c48de3da634f348; report self-contained, 2 SVGs, 4 tables"
    },
    {
      "command": "python -m loglab run --suite nope; python -m loglab run --suite edge --algorithm bogus; python -m loglab run --suite edge --bench-repeats -1; python -m loglab run --suite edge --json .reviewtmp/nodir/x.json",
      "status": "pass",
      "output": "each exit 2 with a clear argparse/ValueError/OSError message"
    },
    {
      "command": "python -m loglab run --suite edge --bench-repeats 0 --json .reviewtmp/same.out --html ./.reviewtmp/same.out",
      "status": "pass",
      "output": "exit 2; '--json and --html must point to different files'; no file created"
    }
  ],
  "blocking": [],
  "non_blocking": [
    {
      "file": "loglab/metrics.py",
      "issue": "float_to_ordered() 将 -0.0 归一化为 0.0 后，负的最小次正规数与 0.0 的 ordered 值相差 2；实测 ulp_distance(-5e-324, 0.0) == 2，而 ulp_distance(0.0, 5e-324) == 1，与 docstring 中“相邻 double 映射为相邻整数（含跨零）”不完全一致。当前 near_one 桶按 |x-1|<=1e-6 定义，且非 near-one ULP 判据不会比较零附近结果，因此不影响任何阈值结论；但定义应修正。",
      "fix": "直接在文档中说明 signed-zero 归一化会留下 1 步间隙，或把负值映射整体 +1（((~bits) & MASK64) + 1）以恢复跨零相邻，并补一个针对 -5e-324/0.0 的确定性测试。"
    },
    {
      "file": "loglab/algorithms.py",
      "issue": "_reduce_series 中 `elif m < _INV_SQRT2` 分支不可达：_reduce_binary 返回 m ∈ [1,2)，m 永远大于 0.707…；_table_mantissa 中 index<0 与 index>255 的钳位同样不可达。与 CONTRIBUTING 的“no dead branches”不符，但对数值结果无影响。",
      "fix": "删除不可达分支（保留 m > _SQRT2 的上界重定心即可），或把条件改成对调用者前置条件的断言并说明。"
    },
    {
      "file": "PLAN.md",
      "issue": "PLAN.md 与最终实现对不上：计划写默认 80 位 Decimal、near_one 用 |log2(x)| < 2^-10、CLI 用 `--algorithms`、报告含按指数箱线图；实现/README 是 60 位、|x-1|<=1e-6、可重复 `--algorithm`、误差-量级散点图。README/BUILD 内部一致，但阅读 PLAN.md 的人会被误导。",
      "fix": "更新 PLAN.md 中的这些参数，或在开头明确标注它是历史设计稿、以实现和 README 为准。"
    },
    {
      "file": "loglab/report.py",
      "issue": "near-one 表的“At x”用 _fmt(value, 6)（6 位小数）格式化，0.9999999999999999 会显示成 1.000000e+00，使“Worst ULP (all samples)”看起来发生在 x=1（实际 x=1 时结果精确为 0）。这是证据报告中最关键的输入之一，显示精度不足。",
      "fix": "对 x 使用 repr() 或 17 位有效数字（如 f'{x:.17g}'）输出，near-one 表的 At x 列同样处理。"
    },
    {
      "file": "loglab/report.py",
      "issue": "精确 ULP 分桶表放在默认折叠的 `<details>` 中；验收标准写的是断网打开可见“分桶表与阈值对照”。直方图与阈值表是可见的，精确计数表需点击一次才出现。",
      "fix": "给该 `<details>` 加 `open` 属性，或将分桶表直接展开渲染。"
    },
    {
      "file": "tests/test_reference.py; tests/test_report.py",
      "issue": "少量冗余/弱断言：test_rounded_matches_float_of_decimal 只是重复 reference_rounded 的实现定义（reference_rounded 本身就是 float(reference_log2(x))），test_report_parses_as_html 依赖宽松的 HTMLParser，基本不会失败；其余 80+ 个测试均有真实数值/行为断言，因此这不构成门禁失败。",
      "fix": "可删除这两个重复测试，或改为断言独立参考值、或对渲染结果的结构/数值做具体断言。"
    }
  ],
  "checked": [
    "Read all loglab modules (algorithms, cli, metrics, reference, report, runner, suites, thresholds, validation, __main__), all 9 test files, README, PLAN, BUILD, CHANGELOG, CONTRIBUTING, SECURITY, pyproject.toml, CI workflow, and site assets.",
    "Ran python -m pytest -q in the project root and in a fresh venv; 85 passed both times.",
    "Ran edge, per-exponent, random(2000), random(10000), single-algorithm, and bench-repeats 0/1/2/3 variants; all exit 0, digests match BUILD.md.",
    "Verified errors and errors_sha256 are identical across two random(2000) runs while timing differs (timing excluded from digest).",
    "Cross-checked reference_log2/reference_rounded against 150-digit Decimal on 2,829 values (edge, per-exponent, random, near-one): max relative diff ~6.9e-60, zero float-rounding mismatches.",
    "Swept 5,528 values including table interval boundaries, nextafter around 1/2/sqrt2, powers of two, subnormals, and max finite: series max non-near-one ULP 4, cordic reduced abs 2.07e-16, table 2.74e-6, zero monotonic violations; table knots and powers of two exact.",
    "Brute-forced ULP distances with math.nextafter; confirmed adjacency except the signed-zero gap at -5e-324/0.0.",
    "Parsed generated report: no http/https, <script>, url(), link, img, or @import; both SVGs parse as XML; histogram counts match JSON; a forced-failing document renders FAIL badges; site/sample-report.html digest matches a fresh 300-sample run.",
    "Exercised CLI error paths (bad suite/algorithm, --limit 0, negative --bench-repeats, unwritable output path, identical --json/--html path); each returns 2 with a clear message.",
    "Verified console entry point, module entry point, Python 3.11 compile/run digest parity, and the README three-command quickstart from a clean venv.",
    "Grepped for secrets, absolute local filesystem paths, TODO/placeholder/stub text: none found; LICENSE, CI YAML, site links, and documented paths all valid."
  ],
  "policy_ok": true
}
<<<END_LITTLETREE_REVIEW>>>

```
