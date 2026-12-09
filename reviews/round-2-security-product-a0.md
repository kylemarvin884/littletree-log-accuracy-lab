# Review round 2, attempt 0: Security, privacy, and product quality

- Verdict: **PASS**
- Lens: `security-product`
- Model: `opencode-go/deepseek-v4.1-flash`
- Date: 2026-12-09T10:30:39.918Z
- Policy OK: yes

## Summary

独立只读复核了全部源码、9 个测试文件、CI、site 与文档，并在 CPython 3.14.7 下执行：pytest 85 passed；edge、per-exponent、random(2000) 均退出 0，errors_sha256 9719cc37…、d351d75d…、5c48de3d… 与 BUILD.md 完全一致，生成的 169,436 字节报告无 http/https、script、link、url() 或 @import；random(300) 的 8f566a8e… 与 site/sample-report.html 完全一致；两次同参数运行 errors 与 digest 相同而 timing 不同。用 150 位 Decimal 独立复核 48 个参考值，正确舍入 0 处不符；对 suite、seed、limit、schema、tool_version 的注入探针均被 HTML 转义；grep 未发现密钥、私钥、绝对路径、邮箱/IP、网络请求、eval/exec/pickle/命令注入或 unsafe deserialization；运行时依赖为空，开发依赖 pytest 9.1.1 可用且为 MIT，项目为 MIT；site 的语义结构、viewBox、键盘原生控件、相对资源与无 tracker 均正常。发现的问题均为非阻塞：暗色主按钮与 skip-link 对比度 3.68:1、站点把含 timing 的整个 JSON 描述为确定、报告 SVG 在 320px 下刻度约 4px、PLAN.md 仍保留旧设计细节、CI action 使用可变 tag、hardlink 可绕过同路径保护；未运行真实移动浏览器，响应式与键盘结论来自静态 HTML/CSS 检查及对比度计算。

## Tests

- `python -m pytest -q` — **pass**
  
  ```
  85 passed in 2.16s
  ```
- `python -m loglab run --suite edge --bench-repeats 0 --quiet --json "$TEMP/edge-check.json"` — **pass**
  
  ```
  exit 0; errors_sha256=9719cc3732af0a18…; count=33; passed=true
  ```
- `python -m loglab run --suite per-exponent --bench-repeats 0 --quiet --json "$TEMP/per-check.json"` — **pass**
  
  ```
  exit 0; errors_sha256 prefix d351d75d94e81452; count=2098; passed=true
  ```
- `python -m loglab run --suite random --limit 2000 --json "$TEMP/r2000.json" --html "$TEMP/r2000.html"` — **pass**
  
  ```
  exit 0; sha256=5c48de3da634f348…; passed=true; HTML 169436 bytes; no http/https/<script
  ```
- `python -m loglab run --suite random --limit 300 --seed 20261209 --bench-repeats 0 --quiet --json "$TEMP/sec-results.json" --html "$TEMP/sec-report.html"` — **pass**
  
  ```
  exit 0; errors_sha256=8f566a8efe080169… matches site/sample-report.html
  ```

## Blocking findings

- none

## Non-blocking findings

- site/styles.css: 暗色模式下 .button 与 .skip-link 使用白色文字配 #3b82f6 背景，实测对比度仅 3.68:1，低于 WCAG AA 普通文本 4.5:1；建议改用更深的 accent-strong（如 #2563eb）或增大字号/字重。
- site/index.html: Quickstart 称「JSON output is deterministic for the same suite, seed, limit, and implementation」，但默认 --bench-repeats 3 的 timing 会变化；实测同参数两次 errors 与 digest 相同而 full JSON 不同（series ns 1790.0 vs 1832.5）。应限定为 error 部分与 digest 确定，或注明 timing 除外。
- loglab/report.py: 直方图与散点图使用 860 单位 viewBox 和 11px 刻度文字，在 320px 视口下文字约缩至 4px，移动端图表标签不可读；表格数据仍可读。建议给 SVG 加 min-width 并放入横向滚动容器，或使用响应式标签字号。
- PLAN.md: 计划仍描述 80 位 Decimal 参考、ulp.py/bench.py 模块、--algorithms 参数、near_one 按 |log2(x)|<2^-10 判定、60 次 CORDIC 迭代以及失败时写 stderr；实现与 README 已是 60 位参考、metrics.py/runner.py、可重复 --algorithm、|x-1|<=1e-6、52 次迭代和 stdout 汇总。建议标注为历史计划或同步修正。
- .github/workflows/ci.yml: actions/checkout 与 actions/setup-python 使用可变的 v4/v5 大版本 tag；供应链加固建议固定到完整 commit SHA（当前 profile 仅 contents: read，风险较低）。
- loglab/cli.py: 同路径保护使用 Path.resolve() 比较路径名，无法识别 hardlink；用 os.link 让 --json 与 --html 指向同一 inode 时检查通过，HTML 会覆盖 JSON（已实测）。属于本地低风险边界情况，可在两路径都存在时用 os.path.samefile 补充检查或明确文档说明。

## Checked

- 通读 loglab 全部模块、9 个测试文件、CI、site、README/CONTRIBUTING/SECURITY/BUILD/CHANGELOG/PLAN/LICENSE/pyproject.toml
- 验证 edge/per-exponent/random(2000)/random(300) 的退出码、digest、计数与 BUILD.md/site 样例一致
- 两次 random(40) 对比：errors 与 digest 相同，timing 与 full JSON 不同
- 用 150 位 Decimal 独立复核 48 个参考值及正确舍入 double，0 个不一致
- 对 suite.name/seed/limit/schema/tool_version 注入 <script>/<img>/onerror 等载荷，render_html 输出无原始标签且转义存在
- grep 扫描密钥、私钥、绝对路径、邮箱/IP、网络库、eval/exec/pickle/marshal/subprocess/shell=True
- 扫描生成报告与 site 的 http/https、<script>、<link>、@import、url(、iframe/object/embed、form/action、javascript:、data:，均无外部或可执行资源
- 解析 site/index.html 的标题层级、唯一 h1、viewport、锚点目标、相对链接、表格 caption/th scope、script/img；解析生成报告的结构与 SVG title/desc
- 计算 site/styles.css 与报告 CSS 的主要文字/背景对比度；检查 840/520/640px 断点、pre/table 横向滚动与 focus-visible/skip-link
- 验证 --json/--html 相同路径返回 2、写入不存在目录返回 2；观察 hardlink 同 inode 绕过
- 检查 pyproject 元数据、运行时依赖为空、pytest 9.1.1 可用、MIT 许可证与 CI 权限
- 检查仓库文件清单与二进制文件，确认无 .pem/.key/.env/凭据文件，仅 __pycache__ 等被忽略的缓存
- 未运行真实移动端浏览器；响应式、键盘与语义结论来自静态 HTML/CSS 分析

## Raw review output

```text
<<<LITTLETREE_REVIEW>>>
{
  "verdict": "pass",
  "summary": "独立只读复核了全部源码、9 个测试文件、CI、site 与文档，并在 CPython 3.14.7 下执行：pytest 85 passed；edge、per-exponent、random(2000) 均退出 0，errors_sha256 9719cc37…、d351d75d…、5c48de3d… 与 BUILD.md 完全一致，生成的 169,436 字节报告无 http/https、script、link、url() 或 @import；random(300) 的 8f566a8e… 与 site/sample-report.html 完全一致；两次同参数运行 errors 与 digest 相同而 timing 不同。用 150 位 Decimal 独立复核 48 个参考值，正确舍入 0 处不符；对 suite、seed、limit、schema、tool_version 的注入探针均被 HTML 转义；grep 未发现密钥、私钥、绝对路径、邮箱/IP、网络请求、eval/exec/pickle/命令注入或 unsafe deserialization；运行时依赖为空，开发依赖 pytest 9.1.1 可用且为 MIT，项目为 MIT；site 的语义结构、viewBox、键盘原生控件、相对资源与无 tracker 均正常。发现的问题均为非阻塞：暗色主按钮与 skip-link 对比度 3.68:1、站点把含 timing 的整个 JSON 描述为确定、报告 SVG 在 320px 下刻度约 4px、PLAN.md 仍保留旧设计细节、CI action 使用可变 tag、hardlink 可绕过同路径保护；未运行真实移动浏览器，响应式与键盘结论来自静态 HTML/CSS 检查及对比度计算。",
  "tests": [
    {
      "command": "python -m pytest -q",
      "status": "pass",
      "output": "85 passed in 2.16s"
    },
    {
      "command": "python -m loglab run --suite edge --bench-repeats 0 --quiet --json \"$TEMP/edge-check.json\"",
      "status": "pass",
      "output": "exit 0; errors_sha256=9719cc3732af0a18…; count=33; passed=true"
    },
    {
      "command": "python -m loglab run --suite per-exponent --bench-repeats 0 --quiet --json \"$TEMP/per-check.json\"",
      "status": "pass",
      "output": "exit 0; errors_sha256 prefix d351d75d94e81452; count=2098; passed=true"
    },
    {
      "command": "python -m loglab run --suite random --limit 2000 --json \"$TEMP/r2000.json\" --html \"$TEMP/r2000.html\"",
      "status": "pass",
      "output": "exit 0; sha256=5c48de3da634f348…; passed=true; HTML 169436 bytes; no http/https/<script"
    },
    {
      "command": "python -m loglab run --suite random --limit 300 --seed 20261209 --bench-repeats 0 --quiet --json \"$TEMP/sec-results.json\" --html \"$TEMP/sec-report.html\"",
      "status": "pass",
      "output": "exit 0; errors_sha256=8f566a8efe080169… matches site/sample-report.html"
    }
  ],
  "blocking": [],
  "non_blocking": [
    {
      "file": "site/styles.css",
      "issue": "暗色模式下 .button 与 .skip-link 使用白色文字配 #3b82f6 背景，实测对比度仅 3.68:1，低于 WCAG AA 普通文本 4.5:1；建议改用更深的 accent-strong（如 #2563eb）或增大字号/字重。"
    },
    {
      "file": "site/index.html",
      "issue": "Quickstart 称「JSON output is deterministic for the same suite, seed, limit, and implementation」，但默认 --bench-repeats 3 的 timing 会变化；实测同参数两次 errors 与 digest 相同而 full JSON 不同（series ns 1790.0 vs 1832.5）。应限定为 error 部分与 digest 确定，或注明 timing 除外。"
    },
    {
      "file": "loglab/report.py",
      "issue": "直方图与散点图使用 860 单位 viewBox 和 11px 刻度文字，在 320px 视口下文字约缩至 4px，移动端图表标签不可读；表格数据仍可读。建议给 SVG 加 min-width 并放入横向滚动容器，或使用响应式标签字号。"
    },
    {
      "file": "PLAN.md",
      "issue": "计划仍描述 80 位 Decimal 参考、ulp.py/bench.py 模块、--algorithms 参数、near_one 按 |log2(x)|<2^-10 判定、60 次 CORDIC 迭代以及失败时写 stderr；实现与 README 已是 60 位参考、metrics.py/runner.py、可重复 --algorithm、|x-1|<=1e-6、52 次迭代和 stdout 汇总。建议标注为历史计划或同步修正。"
    },
    {
      "file": ".github/workflows/ci.yml",
      "issue": "actions/checkout 与 actions/setup-python 使用可变的 v4/v5 大版本 tag；供应链加固建议固定到完整 commit SHA（当前 profile 仅 contents: read，风险较低）。"
    },
    {
      "file": "loglab/cli.py",
      "issue": "同路径保护使用 Path.resolve() 比较路径名，无法识别 hardlink；用 os.link 让 --json 与 --html 指向同一 inode 时检查通过，HTML 会覆盖 JSON（已实测）。属于本地低风险边界情况，可在两路径都存在时用 os.path.samefile 补充检查或明确文档说明。"
    }
  ],
  "checked": [
    "通读 loglab 全部模块、9 个测试文件、CI、site、README/CONTRIBUTING/SECURITY/BUILD/CHANGELOG/PLAN/LICENSE/pyproject.toml",
    "验证 edge/per-exponent/random(2000)/random(300) 的退出码、digest、计数与 BUILD.md/site 样例一致",
    "两次 random(40) 对比：errors 与 digest 相同，timing 与 full JSON 不同",
    "用 150 位 Decimal 独立复核 48 个参考值及正确舍入 double，0 个不一致",
    "对 suite.name/seed/limit/schema/tool_version 注入 <script>/<img>/onerror 等载荷，render_html 输出无原始标签且转义存在",
    "grep 扫描密钥、私钥、绝对路径、邮箱/IP、网络库、eval/exec/pickle/marshal/subprocess/shell=True",
    "扫描生成报告与 site 的 http/https、<script>、<link>、@import、url(、iframe/object/embed、form/action、javascript:、data:，均无外部或可执行资源",
    "解析 site/index.html 的标题层级、唯一 h1、viewport、锚点目标、相对链接、表格 caption/th scope、script/img；解析生成报告的结构与 SVG title/desc",
    "计算 site/styles.css 与报告 CSS 的主要文字/背景对比度；检查 840/520/640px 断点、pre/table 横向滚动与 focus-visible/skip-link",
    "验证 --json/--html 相同路径返回 2、写入不存在目录返回 2；观察 hardlink 同 inode 绕过",
    "检查 pyproject 元数据、运行时依赖为空、pytest 9.1.1 可用、MIT 许可证与 CI 权限",
    "检查仓库文件清单与二进制文件，确认无 .pem/.key/.env/凭据文件，仅 __pycache__ 等被忽略的缓存",
    "未运行真实移动端浏览器；响应式、键盘与语义结论来自静态 HTML/CSS 分析"
  ],
  "policy_ok": true
}
<<<END_LITTLETREE_REVIEW>>>

```
