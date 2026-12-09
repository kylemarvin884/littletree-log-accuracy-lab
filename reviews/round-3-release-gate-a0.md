# Review round 3, attempt 0: Independent release gate

- Verdict: **PASS**
- Lens: `release-gate`
- Model: `opencode-go/deepseek-v4.1-flash`
- Date: 2026-12-09T10:53:18.517Z
- Policy OK: yes

## Summary

独立只读复核通过：在 CPython 3.14.7 与临时干净副本的 3.11.16/3.14.7 venv 中 python -m pytest 均为 85 passed；edge、per-exponent、random(2000)、random(10000) 均 exit 0，errors_sha256 分别为 9719cc37…、d351d75d…、5c48de3d…、902c014a…，与 BUILD.md 完全一致；同参数 random 两次 errors 与 digest 相同而 timing 不同；用 140/150 位 Decimal 复核 172 个参考值 0 处舍入不符，5,834 点独立扫描得到 series 非 near-one 最坏 ULP=3、CORDIC 缩减绝对误差=2.10e-16、table=2.74e-6，均低于声明阈值且无单调性违规；wheel 构建、干净安装、console script、CLI 退出码、169,436 字节报告及 site/sample-report.html 的 8f566a8e… digest 均验证，报告与站点无 http(s)、script、外部资源，SVG/HTML 可解析，GitHub Pages 相对路径可用；前两轮 blocking 均为空，本轮未发现新的阻塞缺陷。项目原创、离线、无密钥或个人数据，版本 1.0.0 在 pyproject/__init__/CHANGELOG/BUILD/site 一致，README/LICENSE/CONTRIBUTING/SECURITY/CHANGELOG/CI/tests/.gitignore 与包元数据齐全，适合发布；仍存在若干非阻塞的文档、展示、测试质量和供应链问题，已列在 non_blocking。

## Tests

- `python -m pytest -q` — **pass**
  
  ```
  85 passed in 1.96s (CPython 3.14.7)
  ```
- `python -m loglab run --suite edge --bench-repeats 0 --json $TMPD/edge.json --html $TMPD/edge.html` — **pass**
  
  ```
  exit 0; 9719cc3732af0a18…; count=33; passed=true; 35,239-byte HTML, no http/https/<script
  ```
- `python -m loglab run --suite per-exponent --bench-repeats 0 --json $TMPD/per.json --quiet` — **pass**
  
  ```
  exit 0; d351d75d94e81452…; count=2098; passed=true
  ```
- `python -m loglab run --suite random --limit 2000 --json $TMPD/r1.json --html $TMPD/r1.html --quiet && python -m loglab run --suite random --limit 2000 --json $TMPD/r2.json --quiet` — **pass**
  
  ```
  both 5c48de3da634f348…; errors identical, timing differs; HTML 169,436 bytes
  ```
- `python -m loglab run --suite random --limit 10000 --seed 20261209 --bench-repeats 0 --json $TMPD/r10k.json --quiet` — **pass**
  
  ```
  exit 0; 902c014a7b6abcc1…; reduced errors match BUILD.md
  ```
- `cd $TMPD/repo && python -m venv .venv && ./.venv/Scripts/python -m pip install -e '.[dev]' && ./.venv/Scripts/python -m pytest -q` — **pass**
  
  ```
  85 passed; edge digest 9719cc37…; generated 35,239-byte report
  ```
- `cd $TMPD/repo && python3.11 -m venv .venv && ./.venv/Scripts/python -m pip install -e '.[dev]' && ./.venv/Scripts/python -m pytest -q` — **pass**
  
  ```
  85 passed in 3.60s (CPython 3.11.16); edge digest 9719cc37…
  ```
- `python $TMPD/refcheck.py` — **pass**
  
  ```
  172 values; 0 rounding mismatches; max |60-digit - 140-digit| 4.35e-57
  ```
- `python $TMPD/scan.py` — **pass**
  
  ```
  5,834 values; series max non-near-one ULP 3; CORDIC reduced 2.10e-16; table 2.74e-6; 0 monotonic violations
  ```
- `python -m pip wheel . --no-deps --no-build-isolation -w $TMPD` — **pass**
  
  ```
  loglab-1.0.0-py3-none-any.whl built; README/LICENSE metadata included
  ```
- `python $TMPD/htmlcheck.py $TMPD/r.html` — **pass**
  
  ```
  2 SVGs XML-valid; HTML parse ok; missing aria IDs []; external False
  ```
- `python -m loglab run --suite random --limit 300 --seed 20261209 --bench-repeats 0 --json $TMPD/r300.json --quiet` — **pass**
  
  ```
  8f566a8efe080169…; matches site/sample-report.html
  ```
- `python -m loglab --version && python3.11 -m compileall -q loglab` — **pass**
  
  ```
  loglab 1.0.0; compile exit 0
  ```

## Blocking findings

- none

## Non-blocking findings

- site/index.html: Quickstart 称 JSON output is deterministic for the same suite, seed, limit, and implementation；但默认 --bench-repeats 3 时 timing 每次不同，整个 JSON 并不可复现。建议限定为 error section/digest 可复现，或注明 timing 除外。
- PLAN.md: 仍描述 80 位 Decimal、ulp.py/bench.py、--algorithms、|log2(x)|<2^-10 near-one、60 次 CORDIC、失败 stderr 汇总；实现是 60 位、metrics.py/runner.py、--algorithm、|x-1|<=1e-6、52 次、stdout 汇总。建议标注 historical 或同步修正。
- loglab/report.py: near-one 表用 _fmt(x,6) 显示输入，0.9999999999999999 会变成 1.000000e+00，掩盖 worst ULP 的实际位置；建议用 repr/17g 或完整 double。
- loglab/metrics.py: float_to_ordered 的 docstring 称相邻 double（含跨零）映射为相邻整数，但 ulp_distance(-5e-324, 0.0)==2；不影响当前阈值，但应修正文档或映射。
- loglab/algorithms.py: _reduce_series 的 m < _INV_SQRT2 分支与 _table_mantissa 的 index 钳位不可达，和 CONTRIBUTING 的 no dead branches 矛盾；可删除。
- loglab/report.py: 精确 ULP 分桶表放在默认折叠的 <details> 中，而验收标准要求断网打开可见分桶表；可加 open 或把关键计数放到可见区域。
- site/styles.css: 暗色模式 .button/.skip-link 的白字配 #3b82f6 对比度约 3.68:1，低于 WCAG AA 普通文本 4.5:1；建议改用更深的 accent。
- .github/workflows/ci.yml: actions/checkout@v4 与 actions/setup-python@v5 是可变 tag；供应链加固建议 pin 到完整 commit SHA（当前 contents: read，风险低）。
- .gitignore: 未忽略 .littletree/、reviews/ 及 BUILD.md 产生的 edge314.json/edge311.json/per-exponent.json/random10k.json 等；发布前应排除内部目录或补充 ignore；PROJECT.json 仍是 status=planned。
- README.md: 称 series '18 terms'，实际循环计算 19 项（首项 t 加 18 个修正项）；建议改为 '18 correction terms' 或调整计数，并同步 site/report 描述。
- loglab/cli.py: --json/--html 同路径检查只比较 resolve 后的路径名，无法识别 hardlink；本地低风险，可在两路径都存在时补 os.path.samefile。
- tests/test_reference.py: test_rounded_matches_float_of_decimal 基本重复 reference_rounded 的定义，test_report_parses_as_html 只用宽松 HTMLParser；不构成阻塞，但测试价值低。

## Checked

- 通读 loglab 全部源码（algorithms、cli、metrics、reference、report、runner、suites、thresholds、validation、__main__/__init__）、9 个测试文件、README/LICENSE/CONTRIBUTING/SECURITY/CHANGELOG/BUILD/PLAN/PROJECT/pyproject/CI/site 及两份 prior review
- 在 CPython 3.14.7 与临时干净副本的 3.11.16/3.14.7 venv 中复跑 pytest，并复跑 edge、per-exponent、random(2000)、random(10000)
- 核对 BUILD.md 与 site/sample-report.html 的 errors_sha256；确认同参数 random 两次 errors 相同而 timing 不同
- 用 140/150 位 Decimal 独立复核 172 个参考值及正确舍入；5,834 点扫描阈值与单调性
- 构建 wheel，验证干净安装、console script、CLI 退出码、JSON/HTML 输出、HTML/SVG 解析及站点相对资源
- grep 检查密钥、绝对路径、网络调用、TODO/placeholder；检查 HTML 注入转义与离线资源
- 核对版本 1.0.0 在 pyproject/__init__/CHANGELOG/BUILD/site 一致；确认 prior rounds blocking 为空
- 未运行真实移动浏览器；响应式与对比度结论来自静态 HTML/CSS 检查

## Raw review output

```text
<<<LITTLETREE_REVIEW>>>
{
  "verdict": "pass",
  "summary": "独立只读复核通过：在 CPython 3.14.7 与临时干净副本的 3.11.16/3.14.7 venv 中 python -m pytest 均为 85 passed；edge、per-exponent、random(2000)、random(10000) 均 exit 0，errors_sha256 分别为 9719cc37…、d351d75d…、5c48de3d…、902c014a…，与 BUILD.md 完全一致；同参数 random 两次 errors 与 digest 相同而 timing 不同；用 140/150 位 Decimal 复核 172 个参考值 0 处舍入不符，5,834 点独立扫描得到 series 非 near-one 最坏 ULP=3、CORDIC 缩减绝对误差=2.10e-16、table=2.74e-6，均低于声明阈值且无单调性违规；wheel 构建、干净安装、console script、CLI 退出码、169,436 字节报告及 site/sample-report.html 的 8f566a8e… digest 均验证，报告与站点无 http(s)、script、外部资源，SVG/HTML 可解析，GitHub Pages 相对路径可用；前两轮 blocking 均为空，本轮未发现新的阻塞缺陷。项目原创、离线、无密钥或个人数据，版本 1.0.0 在 pyproject/__init__/CHANGELOG/BUILD/site 一致，README/LICENSE/CONTRIBUTING/SECURITY/CHANGELOG/CI/tests/.gitignore 与包元数据齐全，适合发布；仍存在若干非阻塞的文档、展示、测试质量和供应链问题，已列在 non_blocking。",
  "tests": [
    {
      "command": "python -m pytest -q",
      "status": "pass",
      "output": "85 passed in 1.96s (CPython 3.14.7)"
    },
    {
      "command": "python -m loglab run --suite edge --bench-repeats 0 --json $TMPD/edge.json --html $TMPD/edge.html",
      "status": "pass",
      "output": "exit 0; 9719cc3732af0a18…; count=33; passed=true; 35,239-byte HTML, no http/https/<script"
    },
    {
      "command": "python -m loglab run --suite per-exponent --bench-repeats 0 --json $TMPD/per.json --quiet",
      "status": "pass",
      "output": "exit 0; d351d75d94e81452…; count=2098; passed=true"
    },
    {
      "command": "python -m loglab run --suite random --limit 2000 --json $TMPD/r1.json --html $TMPD/r1.html --quiet && python -m loglab run --suite random --limit 2000 --json $TMPD/r2.json --quiet",
      "status": "pass",
      "output": "both 5c48de3da634f348…; errors identical, timing differs; HTML 169,436 bytes"
    },
    {
      "command": "python -m loglab run --suite random --limit 10000 --seed 20261209 --bench-repeats 0 --json $TMPD/r10k.json --quiet",
      "status": "pass",
      "output": "exit 0; 902c014a7b6abcc1…; reduced errors match BUILD.md"
    },
    {
      "command": "cd $TMPD/repo && python -m venv .venv && ./.venv/Scripts/python -m pip install -e '.[dev]' && ./.venv/Scripts/python -m pytest -q",
      "status": "pass",
      "output": "85 passed; edge digest 9719cc37…; generated 35,239-byte report"
    },
    {
      "command": "cd $TMPD/repo && python3.11 -m venv .venv && ./.venv/Scripts/python -m pip install -e '.[dev]' && ./.venv/Scripts/python -m pytest -q",
      "status": "pass",
      "output": "85 passed in 3.60s (CPython 3.11.16); edge digest 9719cc37…"
    },
    {
      "command": "python $TMPD/refcheck.py",
      "status": "pass",
      "output": "172 values; 0 rounding mismatches; max |60-digit - 140-digit| 4.35e-57"
    },
    {
      "command": "python $TMPD/scan.py",
      "status": "pass",
      "output": "5,834 values; series max non-near-one ULP 3; CORDIC reduced 2.10e-16; table 2.74e-6; 0 monotonic violations"
    },
    {
      "command": "python -m pip wheel . --no-deps --no-build-isolation -w $TMPD",
      "status": "pass",
      "output": "loglab-1.0.0-py3-none-any.whl built; README/LICENSE metadata included"
    },
    {
      "command": "python $TMPD/htmlcheck.py $TMPD/r.html",
      "status": "pass",
      "output": "2 SVGs XML-valid; HTML parse ok; missing aria IDs []; external False"
    },
    {
      "command": "python -m loglab run --suite random --limit 300 --seed 20261209 --bench-repeats 0 --json $TMPD/r300.json --quiet",
      "status": "pass",
      "output": "8f566a8efe080169…; matches site/sample-report.html"
    },
    {
      "command": "python -m loglab --version && python3.11 -m compileall -q loglab",
      "status": "pass",
      "output": "loglab 1.0.0; compile exit 0"
    }
  ],
  "blocking": [],
  "non_blocking": [
    {
      "file": "site/index.html",
      "issue": "Quickstart 称 JSON output is deterministic for the same suite, seed, limit, and implementation；但默认 --bench-repeats 3 时 timing 每次不同，整个 JSON 并不可复现。建议限定为 error section/digest 可复现，或注明 timing 除外。"
    },
    {
      "file": "PLAN.md",
      "issue": "仍描述 80 位 Decimal、ulp.py/bench.py、--algorithms、|log2(x)|<2^-10 near-one、60 次 CORDIC、失败 stderr 汇总；实现是 60 位、metrics.py/runner.py、--algorithm、|x-1|<=1e-6、52 次、stdout 汇总。建议标注 historical 或同步修正。"
    },
    {
      "file": "loglab/report.py",
      "issue": "near-one 表用 _fmt(x,6) 显示输入，0.9999999999999999 会变成 1.000000e+00，掩盖 worst ULP 的实际位置；建议用 repr/17g 或完整 double。"
    },
    {
      "file": "loglab/metrics.py",
      "issue": "float_to_ordered 的 docstring 称相邻 double（含跨零）映射为相邻整数，但 ulp_distance(-5e-324, 0.0)==2；不影响当前阈值，但应修正文档或映射。"
    },
    {
      "file": "loglab/algorithms.py",
      "issue": "_reduce_series 的 m < _INV_SQRT2 分支与 _table_mantissa 的 index 钳位不可达，和 CONTRIBUTING 的 no dead branches 矛盾；可删除。"
    },
    {
      "file": "loglab/report.py",
      "issue": "精确 ULP 分桶表放在默认折叠的 <details> 中，而验收标准要求断网打开可见分桶表；可加 open 或把关键计数放到可见区域。"
    },
    {
      "file": "site/styles.css",
      "issue": "暗色模式 .button/.skip-link 的白字配 #3b82f6 对比度约 3.68:1，低于 WCAG AA 普通文本 4.5:1；建议改用更深的 accent。"
    },
    {
      "file": ".github/workflows/ci.yml",
      "issue": "actions/checkout@v4 与 actions/setup-python@v5 是可变 tag；供应链加固建议 pin 到完整 commit SHA（当前 contents: read，风险低）。"
    },
    {
      "file": ".gitignore",
      "issue": "未忽略 .littletree/、reviews/ 及 BUILD.md 产生的 edge314.json/edge311.json/per-exponent.json/random10k.json 等；发布前应排除内部目录或补充 ignore；PROJECT.json 仍是 status=planned。"
    },
    {
      "file": "README.md",
      "issue": "称 series '18 terms'，实际循环计算 19 项（首项 t 加 18 个修正项）；建议改为 '18 correction terms' 或调整计数，并同步 site/report 描述。"
    },
    {
      "file": "loglab/cli.py",
      "issue": "--json/--html 同路径检查只比较 resolve 后的路径名，无法识别 hardlink；本地低风险，可在两路径都存在时补 os.path.samefile。"
    },
    {
      "file": "tests/test_reference.py",
      "issue": "test_rounded_matches_float_of_decimal 基本重复 reference_rounded 的定义，test_report_parses_as_html 只用宽松 HTMLParser；不构成阻塞，但测试价值低。"
    }
  ],
  "checked": [
    "通读 loglab 全部源码（algorithms、cli、metrics、reference、report、runner、suites、thresholds、validation、__main__/__init__）、9 个测试文件、README/LICENSE/CONTRIBUTING/SECURITY/CHANGELOG/BUILD/PLAN/PROJECT/pyproject/CI/site 及两份 prior review",
    "在 CPython 3.14.7 与临时干净副本的 3.11.16/3.14.7 venv 中复跑 pytest，并复跑 edge、per-exponent、random(2000)、random(10000)",
    "核对 BUILD.md 与 site/sample-report.html 的 errors_sha256；确认同参数 random 两次 errors 相同而 timing 不同",
    "用 140/150 位 Decimal 独立复核 172 个参考值及正确舍入；5,834 点扫描阈值与单调性",
    "构建 wheel，验证干净安装、console script、CLI 退出码、JSON/HTML 输出、HTML/SVG 解析及站点相对资源",
    "grep 检查密钥、绝对路径、网络调用、TODO/placeholder；检查 HTML 注入转义与离线资源",
    "核对版本 1.0.0 在 pyproject/__init__/CHANGELOG/BUILD/site 一致；确认 prior rounds blocking 为空",
    "未运行真实移动浏览器；响应式与对比度结论来自静态 HTML/CSS 检查"
  ],
  "policy_ok": true
}
<<<END_LITTLETREE_REVIEW>>>

```
