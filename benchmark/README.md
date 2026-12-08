# WYJ 与 Python 性能比较套件

本套件提供六组功能等价的 WYJ/Python 程序、独立正确性检查、GNU time 计时、重复实验、原始记录与统计汇总。无需第三方 Python 库，也不修改解释器。

## 使用方法（WSL2 Ubuntu）

在包含 `main.py` 的 WYJ 仓库根目录运行。在同一 WSL 环境使用同一 Python 可执行文件和仓库位置，尽量减少背景负载。

```bash
cd /mnt/d/GitHub/WYJ
python3 --version
/usr/bin/time --version
python3 benchmark/run_benchmarks.py --quick
python3 benchmark/run_benchmarks.py --standard
python3 benchmark/run_benchmarks.py --full
```

若 `/usr/bin/time` 不存在，先执行 `sudo apt install time`（不要为了本实验升级整个系统）。

| 模式 | 输入规模 | 每组每语言正式次数 | 正式运行总数 | 预热运行总数 |
|---|---|---:|---:|---:|
| `--quick` | 小 | 1 | 12 | 12 |
| `--standard`（默认） | 中 | 10 | 120 | 12 |
| `--full` | 小、中、大 | 10 | 360 | 36 |

先执行 quick 做正确性试测，再执行 standard 验证十轮测量与持久化。full 覆盖所有规模。可用 `--repeats 10` 显式指定每组每语言的正式次数，用 `--timeout 180` 覆盖默认的 120 秒子进程超时。改变规模或次数时对两种语言同时生效。

## 单独验证与现场演示

```bash
printf '100000\n' | /usr/bin/time -p python3 -B main.py benchmark/wyj/b01_integer.wyj
printf '100000\n' | /usr/bin/time -p python3 -B benchmark/python/b01_integer.py
```

两者规范预期输出均为 `333328333350000`；计时结果以本地实测为准。

## 结果目录

每次执行创建独立 `benchmark/results/<mode>_<UTC时间>/`，不覆盖之前的结果。也可以用 `--output-dir` 指定一个尚不存在的目录。

- `environment.txt`：系统、CPU、内存、Python、GNU time、Git HEAD、工作区状态及基准脚本 SHA256。
- `load.txt`：各组开始前和实验结束时的 WSL 负载及进程 CPU 快照。
- `raw_results.csv`：预热和正式的全部原始样本，输入规模、执行命令、精确耗时、GNU time real/user/sys、stdout、stderr、退出状态及正确性结论。
- `summary.csv`：正式样本数、高精度耗时中位数、均值、最值、样本标准差、CV、real/user/sys 中位数及 WYJ/Python 耗时比。单样本的标准差和 CV 留空。
- `SUMMARY.md`：便于阅读的实际测量汇总。

任何输出错误、非零退出、非空 stderr、计时记录缺失或超时都会停止本次实验并保留已完成记录，退出码非零。部分组的数据不应作为完整比较；未完成组不计算性能比值。修复后重新运行，不删除原失败证据。

## 交付注意

- 正式测量前宜提交已经验证的基准源码，使环境记录中的 Git HEAD 能标识实际基准版本。正式结果与最终报告另行提交。
- `PERFORMANCE_REPORT.md` 报告目标 WSL2 环境的实际实验。quick 和 standard 的结果单独保留。
- 初始素材来自 ChatGPT 提供的套件，原说明仅报告 Python 端验证。目标机的双语言验证见本仓库的结果目录。

[实测报告](PERFORMANCE_REPORT.md) · [现场验收指南](DEFENSE_GUIDE.md) · [完整实验数据](results/full_20261208T022918_807518Z/SUMMARY.md)
