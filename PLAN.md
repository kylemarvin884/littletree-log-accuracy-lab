# Log Accuracy Lab：对数算法精度与速度基准台

- 趋势 Key：`c-13a51a2875`
- 类型：开发者工具（CLI + 离线静态报告）
- 主语言：Python 3.11+（仅标准库，无付费 API、无网络依赖）

## 1. 背景与趋势证据

Hacker News 上关于 **The Intel 8087 chip: logarithm algorithms** 的讨论（榜单第 1 位，24 小时内更新）把注意力重新拉回一个老问题：一个看起来只有一行的 `log`，在硬件和数学库内部是由参数归约、查表、多项式近似和定点舍入等一串极易出错的步骤拼出来的。讨论帖与原始技术文章：

- <https://news.ycombinator.com/item?id=50819142>
- <http://www.righto.com/2026/12/intel-8087-logarithm-microcode.html>

> 说明：本计划只使用上述来源的标题、榜单位置与主题作为“现在值得做”的依据，不引用文章中未核对的技术细节。计划中的算法与误差界均来自公开的经典数值方法，并会在实现时通过高精度参考值自行验证。

**为什么不选候选 1（Anneal – Formal verification for Rust programs in Lean 4）：** 该趋势对应的项目已出现在近期项目列表中（同名项目），继续做会重复。候选 5 同样具备高权重、可工程化、可离线验证的特点，且能支撑一个与近期项目不重叠的小型工具。

## 2. 问题

开发者手写或移植对数实现（嵌入式数学库、教学代码、跨平台兼容层、定点内核原型）时，常见困难是：

1. **不知道误差到底多大**：只测几个“好看”的输入，无法说明最坏情况；用相对误差衡量时，`x` 接近 1 的情况下又会失真。
2. **缺乏可复现的对照**：不同算法（级数、CORDIC、查表插值）之间没有同一套输入、同一套指标、同一份报告。
3. **误差与速度脱节**：为了“更快”换算法，却不知道牺牲了多少精度，也没有可重复的耗时测量方式。

现有工具多为完整数学库或研究代码，缺少一个**几十秒内跑完、结果可存档、报告可离线打开**的最小基准台。

## 3. 目标用户

- 正在实现或移植 `log2/ln` 的嵌入式/系统方向开发者；
- 讲授浮点与数值方法、需要可复现实验材料的教师与学生；
- 需要为自研数学内核给出误差证据、但不想引入大型依赖的工程师。

## 4. 范围

### 做（In scope）

- 三个可独立调用的 `log2` 实现：
  1. `series`：参数归约 + `atanh` 级数（相对误差型方法）；
  2. `cordic`：乘法型 CORDIC，用 `1 + 2^-i` 因子把尾数驱向 1，累加预计算对数（常量和型方法）；
  3. `table`：256 项尾数表 + 线性插值（常量和型方法）。
- 高精度参考值：`decimal.Decimal`（可配置精度，默认 80 位）计算 `ln(x)/ln(2)`，再得到正确舍入的 double。
- 误差度量：绝对误差（以 log2 值为单位）、相对误差、按 IEEE-754 位模式计算的 ULP 距离；对次正规数、2 的幂、`1±ε`、最大有限值等边界单独分桶。
- 按算法误差机制选择主判据：`series` 用小值处仍成立的相对指标（ULP），`cordic`/`table` 用绝对误差；判定理由写进报告，阈值在实现前集中声明于 `loglab/thresholds.py`，不为结果事后放宽。
- 确定性输入套件：`edge`、`per-exponent`、`random`（固定种子），同一套件在任意机器上生成同一批输入。
- CLI：`python -m loglab run ...` 输出 JSON，并可生成自包含 HTML 报告（内联 SVG，无外部资源、无网络请求）。
- 耗时测量：`time.perf_counter` 的 ns/call，仅用于同机对比，报告中明确标注为“平台相关”。
- 测试、CI、README、LICENSE 与最小示例。

### 不做（Out of scope）

- 不复刻 8087 微码，不声称与 Intel 硬件或任何 libm 位级一致；
- 不实现 `exp`、三角函数或完整数学库，不做 libm 替代品；
- 不做 SIMD/JIT/GPU 优化；
- 不提供 Web 服务、账号、数据库或在线 API；
- 不把平台自带的 `math.log2` 结果当作“正确值”，它只作为对照基线并标记为平台相关。

## 5. 技术方案

### 5.1 模块划分

```
loglab/
  reference.py   # Decimal 高精度 log2 + 正确舍入 double
  ulp.py         # IEEE-754 位模式距离、分桶
  algorithms.py  # series / cordic / table 三个实现
  suites.py      # edge / per-exponent / random 输入生成
  bench.py       # 误差统计与耗时测量
  report.py      # JSON 与自包含 HTML（内联 SVG）
  thresholds.py  # 预先声明的判定阈值
  cli.py         # argparse 入口
tests/
```

### 5.2 关键实现要点

- **归约**：任意有限正数写成 `x = m * 2^e`，用 `math.frexp` 得到 `m ∈ [0.5, 1)`；若 `m < 1` 则令 `m *= 2, e -= 1`，得到 `m ∈ [1, 2)`。只用 IEEE-754 语义，次正规数由 `frexp` 自然处理。
- **`series`**：`ln(m) = 2 * atanh(t)`，`t = (m-1)/(m+1) ∈ [0, 1/3]`，级数各项同号、无抵消；`ln 2` 由 Decimal 常量提供；迭代到增量小于 `2^-60` 即停。当 `e = 0` 时结果只由级数比例得到，因此小值处仍保持相对精度。
- **`cordic`**：对 `m ∈ [1,2)` 依次尝试乘以 `1 + 2^-i`（`i = 1..60`），若结果仍 `< 2` 则接受并累加 `log2(1 + 2^-i)`；因子表由 Decimal 在模块加载时生成一次。该方法是常量和型，误差以绝对值约 `2^-53` 为主，`x` 接近 1 时 ULP 指标没有意义，因此只按绝对误差判定。
- **`table`**：把 `[1,2)` 均分为 256 段，表项为高精度 `log2(1 + k/256)`；查询时线性插值。误差上界按 `h²·max|f''|/8` 估算（`h = 1/256`，约 `2.8e-6`），只作为预期值，实际以测得为准。
- **ULP**：将参考值与实现结果都转成 double，取位模式的有序整数差；对 `±0`、次正规数、`inf` 单独处理。由于 `log2(x)` 在 `x→1` 时趋近 0，任何绝对误差都会被放大成巨大的 ULP 值，因此报告把 `|log2(x)| < 2^-10` 单独列为 `near_one` 桶，并同时给出绝对误差；这一约定写进 README 和测试。
- **确定性**：输入套件只依赖固定常量与 `random.Random(seed)`；误差部分不含时间戳与耗时，便于对 JSON 做哈希比对。
- **HTML 报告**：Python 端拼装字符串，内联 CSS 与 SVG（误差直方图、按指数段的箱线图、算法对比表）；不引用 CDN、不执行 JS，`file://` 直接打开即可。

### 5.3 CLI 草案

```
python -m loglab run --suite edge --algorithms series,cordic,table \
    --json results.json --html report.html
python -m loglab run --suite random --seed 20261209 --limit 20000
```

退出码：所有启用算法满足各自声明的阈值 → `0`；任一越界 → `1`，并在 stderr 汇总越界项；参数错误 → `2`。报告中同时打印实际值与阈值。

## 6. 里程碑（单 agent，约 80 分钟）

| 阶段 | 内容 | 预计 |
| --- | --- | --- |
| M1 | 仓库骨架、LICENSE、README 提纲、`reference.py` 与已知值测试 | 15 min |
| M2 | 三个算法 + 归约/因子表，单独的数值正确性测试 | 25 min |
| M3 | `ulp.py`、`suites.py`、`bench.py`，跑通 `edge` 套件 | 15 min |
| M4 | CLI、JSON 输出、HTML/SVG 报告 | 15 min |
| M5 | pytest 全量、CI 工作流、README 收尾与一次干净检出复跑 | 10 min |

## 7. 风险与缓解

| 风险 | 缓解 |
| --- | --- |
| `Decimal.ln()` 在 80 位精度下较慢，随机大样本会拖时间 | 参考值按输入缓存；默认样本量控制在数千级，`--limit` 可调；耗时测量与误差测量分开 |
| ULP 在 `x≈1` 附近定义失真，容易被误读为“算法坏了” | 单独 `near_one` 桶 + 绝对误差指标；按算法误差机制选择判据并在报告中说明 |
| 常量和型方法（CORDIC/查表）在小值处天然丢掉 ULP 精度，阈值若统一会不可达 | 阈值按算法机制预先声明，报告中并列展示绝对误差与 ULP，明确“精度预算”而非“谁更好” |
| 级数/CORDIC 在极端指数或次正规数上出错 | 归约只用 `frexp`；边界输入固定进 `edge` 套件；每次运行都断言有限且单调（同底数下 `x` 增大结果不减） |
| 不同平台 `math.log2` 有微小差异 | 自研算法只用四则运算与 `math.frexp`；基线单独标注“平台相关”，不参与阈值判定 |
| 报告体积随样本线性增长 | SVG 只画分桶统计与抽样散点，原始逐点数据只进 JSON 且可 `--limit` 限制 |
| 误把趋势当作技术依据 | 所有数值结论由本仓库的参考实现与测试产生；计划与 README 不引用未核对的文章细节 |

## 8. 验收标准

1. `python -m pytest` 全绿；测试覆盖：参考实现已知值（`log2(2)=1`、`log2(10)≈3.321928094887362` 等）、ULP 工具在构造样例上的精确值、三个算法在 `edge` 套件上的有限性与单调性。
2. `python -m loglab run --suite edge` 退出码为 `0`，JSON 中每个算法都含 `count / worst_abs_error / worst_ulp / near_one_worst_abs_error`，且满足预先声明的阈值：`series` 在非 `near_one` 桶 `worst_ulp ≤ 8`、`near_one_worst_abs_error ≤ 1e-15`；`cordic` 的 `worst_abs_error ≤ 1e-15`；`table` 的 `worst_abs_error ≤ 4e-6`。
3. `python -m loglab run --suite random --seed 20261209 --limit 2000 --json a.json` 连续运行两次，除耗时字段外内容完全一致（测试中对误差部分做哈希比对）。
4. `report.html` 为单文件，无 `http://`/`https://` 资源引用；在断网环境用浏览器打开可见直方图、分桶表与阈值对照。
5. 在干净目录按 README 的三条命令（创建虚拟环境、安装、运行）可完成一次完整报告生成，不需要任何密钥或网络。

## 9. 证据链接（原文照录）

- [newsnow/hackernews] The Intel 8087 chip: logarithm algorithms — <https://news.ycombinator.com/item?id=50819142>
- [hackernews/hackernews] The Intel 8087 chip: logarithm algorithms — <http://www.righto.com/2026/12/intel-8087-logarithm-microcode.html>
