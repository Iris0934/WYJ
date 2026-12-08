# 实际性能测量汇总

高精度端到端时间以秒计。GNU time -p 的 real/user/sys 中位数另见 summary.csv。比值为 WYJ 中位数除以 Python 中位数，仅针对完整且正确的正式样本组。

| 项目 | N | WYJ 中位数 | Python 中位数 | 耗时比 | WYJ CV % | Python CV % | 完整 |
|---|---:|---:|---:|---:|---:|---:|---|
| b01_integer | 10000 | — | — | — | — | — | 否 |
| b02_integral | 10000 | — | — | — | — | — | 否 |
| b03_fibonacci | 16 | — | — | — | — | — | 否 |
| b04_sort | 100 | — | — | — | — | — | 否 |
| b05_string | 5000 | — | — | — | — | — | 否 |
| b06_records | 1000 | — | — | — | — | — | 否 |

所有记录：1；失败或超时：1。
预热/正确性验证不纳入正式统计。详见 raw_results.csv、summary.csv、environment.txt。
