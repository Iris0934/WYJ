# WYJ 与 Python 性能比较

本文件是 Codex 生成的协作过程摘要。2026-12-08 10:23（UTC+08:00）在 `D:\GitHub\WYJ` 开始，分支 `dev/benchmark`，基线 `1b64aa615b23462cefe7482dc59c3c03a5a51d41`。用户提供的 16 个 `benchmark/` 文件起初都未跟踪。会话 ID 为 `01a2519a-8dd7-7da1-aa43-e1e5fa566e7b`。

用户一次性授权审查六对现有基准、在目标 WSL2 环境验证 quick／standard／full、分析真实数据并交付报告、答辩材料、Git 提交和本地会话。初始套件来自 ChatGPT，原说明记录过 Python 验证，Codex 本次自行执行目标环境的双语言验证。

已阅读仓库指令、协作规范、语言规范、基准文档、执行器和全部 12 个待测脚本，并重新读取 `wyj-programming` Skill，结合规范核对 WYJ 赋值、布尔短路、数组下标、字符串内置调用、函数和记录字段语义。逐对核对相同的输入生成、循环结束条件、算术顺序、递归调用及输出范围。两种语言的待测算法和规模保留原样。变更限于基准执行器、实验数据、报告和协作记录。

原执行器的高精度计时包含输出校验。本次把计时结束点移到进程输出收集后、校验前，保留纳秒整数并独立检查 GNU time 字段。增加默认十轮、`--repeats`、CV、失败原因和进程退出状态、负载快照及解释器版本证据。

## 已执行命令及证据

| 尝试 | 命令及结果 |
|---|---|
| 目标环境检查 | WSL2 为 Ubuntu 24.04.1 LTS，Python 3.12.3，GNU time 可用。 |
| 首次 quick | `python3 benchmark/run_benchmarks.py --quick`，12 次预热和 12 次正式试测全部通过。宿主启动命令的退出码打印行为留下空的 `exit=`，保留原日志，随后使用独立 LF 包装脚本复核退出码。[首次输出](evidence/quick.txt) |
| 超时专项 | `python3 benchmark/run_benchmarks.py --quick --timeout 0.001 --output-dir benchmark/results/timeout_check`。有意触发超时，子进程退出 −9，执行器退出 1，保存失败记录且未计算比值。[实际日志](evidence/timeout_check.txt) |
| quick 复核 | `python3 benchmark/run_benchmarks.py --quick --output-dir benchmark/results/quick_confirmed`，预热 12、正式 12，全部通过，退出 0。[实际日志](evidence/quick_confirmed.txt) |
| standard | `python3 benchmark/run_benchmarks.py --standard`，预热 12、正式 120，全部通过，退出 0。[实际日志](evidence/standard.txt) |

首次 quick 的 WSL Git 将 Windows checkout 的 CRLF 文件列为修改。之后用仅对子进程生效的 `GIT_CONFIG_COUNT` 临时传入 `core.autocrlf=true`，使 WSL 的 Git 证据与 Windows 的归一化规则一致。源版本、状态和逐文件散列见各次 `environment.txt`。

小规模验证后核对并创建基准源码提交 `98194494e462c939121067ebe8df804797f2e255`。之后仅用该版本的解释器与基准程序执行性能测量。standard 估计运行时间可接受，full 仍按原规模独立测量，standard 单独保留。

## 完整实验与分析

`python3 benchmark/run_benchmarks.py --full` 在 WSL2 完成 360 次正式运行和 36 次预热，396 次均通过独立输出检查，退出 0。标准与完整实验的样本分别保存。全部运行串行，未更改解释器或负载规模。完整实验的一分钟负载快照在 0.42–1.23 之间，未见明显 WSL 竞争任务。快照未覆盖 Windows 宿主和采样间隙。 [执行日志](evidence/full.txt) · [原始数据](../../benchmark/results/full_20261208T022918_807518Z/raw_results.csv)

另用临时统计复核脚本从 CSV 重算汇总并检查交替、预热、样本计数、退出码、超时记录。使用 Windows 已安装的 Matplotlib 3.9.2 在正式测试结束后绘制四张图，首次出图发现标题与子图重叠，修复布局后复核并重新出图，退出 0。该环境仅用于数据复核和绘图。临时命令包装及分析脚本已移除。 [数据核对](evidence/verify_and_plot.txt) · [出图复核](evidence/plot_layout_check.txt)

standard 的 B05 中规模出现 23.76% CV，full 同规模为 7.24%。full 最高 19.72%，未追加测量。所有有效样本保留。五条 GNU real 较单调时钟高约 0.64–0.71 秒，后查本机 GNU time 使用 `gettimeofday`，CPython `perf_counter` 使用不可调整的 `CLOCK_MONOTONIC`。时钟调整仅是可能原因。另记录了 B03 大规模持续偏高的 sys 时间。R 的全量范围为 6.46–86.19，始终使用单调墙钟中位数。 [时钟诊断](evidence/clock_sources.txt) · [异常说明](../../benchmark/results/full_20261208T022918_807518Z/ANOMALIES.md)

实验报告和 14 道现场问答已整理，尚待人工验收。未收到当前任务授权后的进一步修改意见。拟提交本次实测、图表、说明和索引。原始会话将按授权复制到 Git 忽略的 `agent_logs/transcripts/benchmark.jsonl`，提交后核对 SHA 及工作区。

## 提交与本地归档核对

实测及报告提交 `d2fcb83a9ba04bb1708684b57c0eaf972f405f6b` 已核对，提交后分支为 `dev/benchmark`，工作区干净。standard 与 full 的 28 个源文件散列一致，未修改解释器和被测脚本。文档本地链接通过检查，暂存区保留 `load.txt` 原始的快照分隔空行。

2026-12-08 10:38:40（UTC+08:00）从当前会话原件复制至本地 `agent_logs/transcripts/benchmark.jsonl`，包含同一会话内此前的仓库协作内容以及本实验截至实测提交的工具记录。回读 714 条 JSONL 均可解析，共 2,090,708 字节，SHA-256 为 `155849c65693e354f0c900ac8507ac163087fdfba2c4a3057e4df4986c473dc5`。快照未经脱敏，Git 忽略该路径，实测提交树中无快照。

归档收尾时，旧版 Windows PowerShell 不支持用 `&&` 连接检查与提交，首次组合命令退出 1，未执行 Git。随后分开检查和提交。
