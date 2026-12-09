# Log Accuracy Lab：对数算法精度与速度基准台 · 项目报告

> 一个只依赖 Python 标准库的离线基准台，用高精度 Decimal 参考值衡量三种 log2 实现（atanh 级数、乘法型 CORDIC、256 项查表插值）的绝对误差、ULP 误差与耗时，输出可哈希比对的 JSON 和自包含 HTML 报告。它面向手写或移植数学函数的开发者，几十秒内即可得到可复现的误差证据，而不是靠几个好看的输入猜测精度。

- 项目 ID：`p-mxfwtvjp-14dbae`
- 状态：**已发布**
- 生成时间：2026-12-09 10:53:39 UTC
- 模型：`opencode-go/deepseek-v4.1-flash`（全程锁定，无其他模型）
- 项目类型：cli / Python
- 本地目录：`projects/2026-12-09-log-accuracy-lab`

## 为什么做这个项目

Hacker News 上 Intel 8087 对数算法一文进入榜单第 1 位并保持 24 小时内更新，说明“一行 log 背后有多少归约、查表与舍入陷阱”重新成为开发者关注点；把它抽象成一个可离线运行的精度基准工具，比复述文章更有长期价值。候选 1（Anneal/Lean 4 验证 Rust）因近期项目已包含同名项目而排除，避免重复建设。

**问题**：开发者手写或移植 log2 时缺少统一、可复现的误差证据：少量手选输入无法说明最坏情况，相对误差在 x 接近 1 时失真，不同算法之间也没有同一套输入与指标可比较，误差与速度往往被分开评估。

**目标用户**：实现或移植嵌入式数学库、系统数学函数、教学示例与定点/浮点内核原型的开发者，以及需要可复现浮点实验材料的教师和学生。

### 热点证据

| 来源 | 标题 | 链接 |
| --- | --- | --- |
| newsnow/hackernews | The Intel 8087 chip: logarithm algorithms | [打开](https://news.ycombinator.com/item?id=50819142) |
| hackernews/hackernews | The Intel 8087 chip: logarithm algorithms | [打开](http://www.righto.com/2026/12/intel-8087-logarithm-microcode.html) |

**趋势聚合**：该主题聚合了 2 条条目，来源为 hackernews；综合评分 **0.7563**。评分拆解：来源 0.938、榜单 1、时效 1、跨来源 0、可工程化 0、娱乐化降权 0。

选择理由：
- 高权重来源
- 榜单第 1 位
- 24 小时内更新

## 价值的依据

- **趋势依据**：上述证据链接来自抓取时的公开榜单，报告不补写未抓取到的事实。
- **需求依据**：项目把一次性新闻话题转化为可重复使用的工具，目标用户和成功标准在计划中预先定义。
- **工程依据**：构建测试通过；已完成 3 个审查视角，结论为全部通过；审查结论、阻塞问题和修复记录保存在 `reviews/`。
- **可验证性**：所有核心功能都有可执行入口和测试；发布仓库包含 README、许可证、CI 和变更记录。
- **局限**：趋势热度不等于市场需求；本报告不声称收入、用户量或性能优势。

## 项目价值

- **目标用户**：实现或移植嵌入式数学库、系统数学函数、教学示例与定点/浮点内核原型的开发者，以及需要可复现浮点实验材料的教师和学生。
- **核心价值**：用同一套确定性输入、同一个高精度参考和同一份报告，给出三种算法的最坏绝对误差、分桶 ULP 误差与同机耗时；成功信号是使用者能在几十秒内判断某个实现是否满足自己的精度预算，并把 JSON 报告存档用于回归比对。
- **使用场景**：
  - 三种可独立调用的 log2 算法实现，共享 frexp 指数归约
  - Decimal 高精度参考值生成与正确舍入对照
  - 绝对误差、ULP 误差与 near_one 分桶统计，含边界与次正规数用例
  - 按算法误差机制选择主判据，并在报告中给出理由与阈值对照
  - 确定性输入套件与可哈希比对的 JSON 结果
  - 单文件离线 HTML 报告，内联 SVG 直方图与算法对比表，附带同机 ns/call 耗时
- **成功标准**：
  - python -m pytest 全绿，覆盖参考实现已知值、ULP 工具构造样例、三种算法的有限性与单调性。
  - python -m loglab run --suite edge 退出码为 0，JSON 含每个算法的 count、worst_abs_error、worst_ulp、near_one_worst_abs_error；series 在非 near_one 桶 worst_ulp ≤ 8 且 near_one_worst_abs_error ≤ 1e-15，cordic 的 worst_abs_error ≤ 1e-15，table 的 worst_abs_error ≤ 4e-6。
  - 同一 random 种子与 --limit 连续运行两次，误差部分 JSON 完全一致。
  - 生成的 report.html 不含 http:// 或 https:// 资源引用，断网打开可见直方图、分桶表与阈值对照。
  - 干净检出后按 README 三条命令可完成一次完整报告生成，无需密钥或网络。

## 项目介绍

一个只依赖 Python 标准库的离线基准台，用高精度 Decimal 参考值衡量三种 log2 实现（atanh 级数、乘法型 CORDIC、256 项查表插值）的绝对误差、ULP 误差与耗时，输出可哈希比对的 JSON 和自包含 HTML 报告。它面向手写或移植数学函数的开发者，几十秒内即可得到可复现的误差证据，而不是靠几个好看的输入猜测精度。

**核心功能**

- 三种可独立调用的 log2 算法实现，共享 frexp 指数归约
- Decimal 高精度参考值生成与正确舍入对照
- 绝对误差、ULP 误差与 near_one 分桶统计，含边界与次正规数用例
- 按算法误差机制选择主判据，并在报告中给出理由与阈值对照
- 确定性输入套件与可哈希比对的 JSON 结果
- 单文件离线 HTML 报告，内联 SVG 直方图与算法对比表，附带同机 ns/call 耗时

**技术栈**：Python 3.11+, 标准库 decimal（高精度参考值）, 标准库 argparse / json / statistics, 内联 SVG 静态报告（无前端框架）, pytest, GitHub Actions

**范围外**：不复刻 8087 微码，不声称与 Intel 硬件或任何 libm 位级一致；不实现 exp、三角函数或完整数学库，不作为 libm 替代品；不做 SIMD、JIT、GPU 优化；不提供 Web 服务、账号、数据库或在线 API；不把平台自带 math.log2 当作正确值，仅作平台相关基线

**快速开始**

```bash
python -m pip install -e .
```

**项目结构**：源码、测试、文档和 CI 均位于仓库根目录；详细说明见 `README.md`。

## 审查记录

| 轮次 | 视角 | 结论 | 阻塞问题 | 摘要 |
| ---: | --- | --- | ---: | --- |
| 1 | `correctness` | 通过 | 0 | 通读了 loglab 全部源码、9 个测试文件、CI、site 与全部文档，并在项目根目录和全新 venv（pip install -e ".[dev]"）中复跑：pytest 85 passed；edge、per-exponent、random(2000) 与 random(10000) 均退出 0，digest 9719cc37…、d351d75d…、5c48de3d…、902c014a… 与 BUILD.md 完全一致；两次 random(2000) 的 errors 与 errors_sha256 相同而 timing 不同；Python 3.11 compile + edge 运行 digest 与 3.14 一致；干净 venv 三条 README 命令可完成报告生成。用 150 位 Decimal 独立复核 2,829 个参考值，正确舍入 double 0 处不一致；5,528 点扫描中 series 最坏非 near-one ULP=4、cordic 缩减绝对误差 2.07e-16、table 2.74e-6，均低于声明阈值且无非单调。报告无 http/https/script/url()/外部资源，2 个 SVG 均可作为 XML 解析，分桶计数与 JSON 一致，site 样例报告 digest 与重新生成结果一致。未发现阻塞缺陷；非阻塞问题集中在 ULP 跨零文档定义、少量不可达分支、PLAN.md 与实现漂移和报告显示精度。 |
| 2 | `security-product` | 通过 | 0 | 独立只读复核了全部源码、9 个测试文件、CI、site 与文档，并在 CPython 3.14.7 下执行：pytest 85 passed；edge、per-exponent、random(2000) 均退出 0，errors_sha256 9719cc37…、d351d75d…、5c48de3d… 与 BUILD.md 完全一致，生成的 169,436 字节报告无 http/https、script、link、url() 或 @import；random(300) 的 8f566a8e… 与 site/sample-report.html 完全一致；两次同参数运行 errors 与 digest 相同而 timing 不同。用 150 位 Decimal 独立复核 48 个参考值，正确舍入 0 处不符；对 suite、seed、limit、schema、tool_version 的注入探针均被 HTML 转义；grep 未发现密钥、私钥、绝对路径、邮箱/IP、网络请求、eval/exec/pickle/命令注入或 unsafe deserialization；运行时依赖为空，开发依赖 pytest 9.1.1 可用且为 MIT，项目为 MIT；site 的语义结构、viewBox、键盘原生控件、相对资源与无 tracker 均正常。发现的问题均为非阻塞：暗色主按钮与 skip-link 对比度 3.68:1、站点把含 timing 的整个 JSON 描述为确定、报告 SVG 在 320px 下刻度约 4px、PLAN.md 仍保留旧设计细节、CI action 使用可变 tag、hardlink 可绕过同路径保护；未运行真实移动浏览器，响应式与键盘结论来自静态 HTML/CSS 检查及对比度计算。 |
| 3 | `release-gate` | 通过 | 0 | 独立只读复核通过：在 CPython 3.14.7 与临时干净副本的 3.11.16/3.14.7 venv 中 python -m pytest 均为 85 passed；edge、per-exponent、random(2000)、random(10000) 均 exit 0，errors_sha256 分别为 9719cc37…、d351d75d…、5c48de3d…、902c014a…，与 BUILD.md 完全一致；同参数 random 两次 errors 与 digest 相同而 timing 不同；用 140/150 位 Decimal 复核 172 个参考值 0 处舍入不符，5,834 点独立扫描得到 series 非 near-one 最坏 ULP=3、CORDIC 缩减绝对误差=2.10e-16、table=2.74e-6，均低于声明阈值且无单调性违规；wheel 构建、干净安装、console script、CLI 退出码、169,436 字节报告及 site/sample-report.html 的 8f566a8e… digest 均验证，报告与站点无 http(s)、script、外部资源，SVG/HTML 可解析，GitHub Pages 相对路径可用；前两轮 blocking 均为空，本轮未发现新的阻塞缺陷。项目原创、离线、无密钥或个人数据，版本 1.0.0 在 pyproject/__init__/CHANGELOG/BUILD/site 一致，README/LICENSE/CONTRIBUTING/SECURITY/CHANGELOG/CI/tests/.gitignore 与包元数据齐全，适合发布；仍存在若干非阻塞的文档、展示、测试质量和供应链问题，已列在 non_blocking。 |

**测试与验证**

- 构建阶段自动化测试：`python -m pytest -q -p no:cacheprovider` → **pass**
- 审查 R1 `correctness`：`python -m pytest -q` → **pass**
- 审查 R1 `correctness`：`python -m loglab run --suite edge --bench-repeats 0` → **pass**
- 审查 R1 `correctness`：`python -m loglab run --suite per-exponent --bench-repeats 0` → **pass**
- 审查 R1 `correctness`：`python -m loglab run --suite random --limit 2000 --json .reviewtmp/results.json --html .reviewtmp/report.html` → **pass**
- 审查 R1 `correctness`：`python -m loglab run --suite random --limit 2000 --json .reviewtmp/results_b.json --quiet (second run, comparisons)` → **pass**
- 审查 R1 `correctness`：`python -m loglab run --suite random --limit 10000 --seed 20261209 --bench-repeats 0` → **pass**
- 审查 R1 `correctness`：`python3.11 -m compileall -q loglab && python3.11 -m loglab run --suite edge --bench-repeats 0` → **pass**
- 审查 R1 `correctness`：`python -m venv .reviewtmp/venv2 && .reviewtmp/venv2/Scripts/python -m pip install -e ".[dev]"` → **pass**
- 审查 R1 `correctness`：`.reviewtmp/venv2/Scripts/python -m pytest -q` → **pass**
- 审查 R1 `correctness`：`.reviewtmp/venv2/Scripts/python -m loglab run --suite random --limit 2000 --json .reviewtmp/results_fresh.json --html .reviewtmp/report_fresh.html` → **pass**
- 审查 R1 `correctness`：`python -m loglab run --suite nope; python -m loglab run --suite edge --algorithm bogus; python -m loglab run --suite edge --bench-repeats -1; python -m loglab run --suite edge --json .reviewtmp/nodir/x.json` → **pass**
- 审查 R1 `correctness`：`python -m loglab run --suite edge --bench-repeats 0 --json .reviewtmp/same.out --html ./.reviewtmp/same.out` → **pass**
- 审查 R2 `security-product`：`python -m pytest -q` → **pass**
- 审查 R2 `security-product`：`python -m loglab run --suite edge --bench-repeats 0 --quiet --json "$TEMP/edge-check.json"` → **pass**
- 审查 R2 `security-product`：`python -m loglab run --suite per-exponent --bench-repeats 0 --quiet --json "$TEMP/per-check.json"` → **pass**
- 审查 R2 `security-product`：`python -m loglab run --suite random --limit 2000 --json "$TEMP/r2000.json" --html "$TEMP/r2000.html"` → **pass**
- 审查 R2 `security-product`：`python -m loglab run --suite random --limit 300 --seed 20261209 --bench-repeats 0 --quiet --json "$TEMP/sec-results.json" --html "$TEMP/sec-report.html"` → **pass**
- 审查 R3 `release-gate`：`python -m pytest -q` → **pass**
- 审查 R3 `release-gate`：`python -m loglab run --suite edge --bench-repeats 0 --json $TMPD/edge.json --html $TMPD/edge.html` → **pass**
- 审查 R3 `release-gate`：`python -m loglab run --suite per-exponent --bench-repeats 0 --json $TMPD/per.json --quiet` → **pass**
- 审查 R3 `release-gate`：`python -m loglab run --suite random --limit 2000 --json $TMPD/r1.json --html $TMPD/r1.html --quiet && python -m loglab run --suite random --limit 2000 --json $TMPD/r2.json --quiet` → **pass**
- 审查 R3 `release-gate`：`python -m loglab run --suite random --limit 10000 --seed 20261209 --bench-repeats 0 --json $TMPD/r10k.json --quiet` → **pass**
- 审查 R3 `release-gate`：`cd $TMPD/repo && python -m venv .venv && ./.venv/Scripts/python -m pip install -e '.[dev]' && ./.venv/Scripts/python -m pytest -q` → **pass**
- 审查 R3 `release-gate`：`cd $TMPD/repo && python3.11 -m venv .venv && ./.venv/Scripts/python -m pip install -e '.[dev]' && ./.venv/Scripts/python -m pytest -q` → **pass**
- 审查 R3 `release-gate`：`python $TMPD/refcheck.py` → **pass**
- 审查 R3 `release-gate`：`python $TMPD/scan.py` → **pass**
- 审查 R3 `release-gate`：`python -m pip wheel . --no-deps --no-build-isolation -w $TMPD` → **pass**
- 审查 R3 `release-gate`：`python $TMPD/htmlcheck.py $TMPD/r.html` → **pass**
- 审查 R3 `release-gate`：`python -m loglab run --suite random --limit 300 --seed 20261209 --bench-repeats 0 --json $TMPD/r300.json --quiet` → **pass**
- 审查 R3 `release-gate`：`python -m loglab --version && python3.11 -m compileall -q loglab` → **pass**

**计划阶段验收标准**

- [x] python -m pytest 全绿，覆盖参考实现已知值、ULP 工具构造样例、三种算法的有限性与单调性。
- [x] python -m loglab run --suite edge 退出码为 0，JSON 含每个算法的 count、worst_abs_error、worst_ulp、near_one_worst_abs_error；series 在非 near_one 桶 worst_ulp ≤ 8 且 near_one_worst_abs_error ≤ 1e-15，cordic 的 worst_abs_error ≤ 1e-15，table 的 worst_abs_error ≤ 4e-6。
- [x] 同一 random 种子与 --limit 连续运行两次，误差部分 JSON 完全一致。
- [x] 生成的 report.html 不含 http:// 或 https:// 资源引用，断网打开可见直方图、分桶表与阈值对照。
- [x] 干净检出后按 README 三条命令可完成一次完整报告生成，无需密钥或网络。

审查采用独立上下文：构建者、修复者和审查者分离；审查者禁止修改项目文件，文件指纹变化会使审查失效。未通过审查的项目不会发布。

## 发布信息

- GitHub 仓库：https://github.com/kylemarvin884/littletree-log-accuracy-lab
- Release：https://github.com/kylemarvin884/littletree-log-accuracy-lab/releases/tag/v1.0.0
- GitHub Pages：https://kylemarvin884.github.io/littletree-log-accuracy-lab/
- Cloudflare Pages：—
- 版本：`v1.0.0`
- 可见性：`public`
- 许可证：`MIT`

- 发布说明：`RELEASE_NOTES.md`
- 变更记录：`CHANGELOG.md`
- 报告文件：`REPORT.md`（本文件）


## 数据来源与局限

**来源状态**

| 来源 | 状态 | 条目 | 最近检查 | 说明 |
| --- | --- | ---: | --- | --- |
| hackernews | 正常 | 25 | 2026-12-09 09:12:21 UTC | — |
| newsnow | 正常 | 444 | 2026-12-09 09:12:23 UTC | — |
| worldmonitor | 降级 | 0 | 2026-12-09 09:12:41 UTC | fetch failed |

- 主要来源：[NewsNow](https://newsnow.busiyi.world/)、[World Monitor](https://www.worldmonitor.app/dashboard)。
- World Monitor 在不同网络环境下可能被阻断或只返回未水合页面；此时状态标记为“降级”，不会用编造内容补齐。
- 热点标题和链接是抓取时的快照，可能随后被修改或删除。
- 项目由 AI agent 生成并审查，可能存在未被发现的缺陷；发布前已执行仓库内测试和三轮独立审查，但不构成任何明示或暗示的担保。
- 本项目不针对任何私人个体，不包含付费数据、抓取绕过或隐私侵犯逻辑。

## 风险与后续

- **已知风险**：Decimal.ln() 在高精度下较慢，大样本会拖长时间：参考值缓存、默认样本数千级、--limit 可调，误差与耗时分离测量。；x 接近 1 时 log2 趋近 0，绝对误差会放大成巨大 ULP：单独 near_one 桶并以绝对误差评估，README 与测试写明约定。；常量和型方法（CORDIC/查表）在小值处天然丢掉 ULP 精度，统一阈值不可达：阈值按算法机制预先声明，报告并列展示绝对误差与 ULP。；极端指数与次正规数可能暴露归约错误：edge 套件固定覆盖，运行时断言结果有限且随输入单调。；平台 libm 存在微小差异：自研算法只用四则运算与 math.frexp，基线标注平台相关且不参与阈值。；报告体积随样本增长：SVG 只画分桶统计与抽样散点，逐点数据仅进 JSON 并可限制样本量。
- **后续维护**：按 `CONTRIBUTING.md` 提交问题；安全报告遵循 `SECURITY.md`。
- **数据更新**：热点只用于立项，项目本身不依赖新闻接口即可运行。
