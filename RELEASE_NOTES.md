# Log Accuracy Lab：对数算法精度与速度基准台 v1.0.0

一个只依赖 Python 标准库的离线基准台，用高精度 Decimal 参考值衡量三种 log2 实现（atanh 级数、乘法型 CORDIC、256 项查表插值）的绝对误差、ULP 误差与耗时，输出可哈希比对的 JSON 和自包含 HTML 报告。它面向手写或移植数学函数的开发者，几十秒内即可得到可复现的误差证据，而不是靠几个好看的输入猜测精度。

## Highlights

- 三种可独立调用的 log2 算法实现，共享 frexp 指数归约
- Decimal 高精度参考值生成与正确舍入对照
- 绝对误差、ULP 误差与 near_one 分桶统计，含边界与次正规数用例
- 按算法误差机制选择主判据，并在报告中给出理由与阈值对照
- 确定性输入套件与可哈希比对的 JSON 结果
- 单文件离线 HTML 报告，内联 SVG 直方图与算法对比表，附带同机 ns/call 耗时

## Quality gates

- `python -m pytest -q -p no:cacheprovider`: **pass**
- Round 1 `correctness`: **pass**
- Round 2 `security-product`: **pass**
- Round 3 `release-gate`: **pass**

- Full report: [REPORT.md](REPORT.md)
- Live site: https://kylemarvin884.github.io/littletree-log-accuracy-lab/

## Notes

This release was planned, built, and reviewed by LittleTree using a single locked model. The project is provided as-is under the repository license. See REPORT.md for sources, limitations, and the review trail.
