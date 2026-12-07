# 课程任务五 · WYJ Campus Navigator

记录类型为 Codex 生成的协作过程摘要。会话原件另行归档。2026-12-08 01:48（UTC+08:00）在 `D:\GitHub\WYJ` 核对 `dev/application`，起始工作区干净，基线为 `32e8245`。当前会话未提供可核验的会话 ID。

用户授权一次性开发、测试、编写说明并提交本应用。需求摘要为以给定的 12 个地点和 20 条道路为模拟校园，使用 WYJ 实现命令行查询、Dijkstra、分段行程、动态封路、对比及统计，在指定 WSL2 环境验证 T01–T12 和现场演示。变更范围为应用与其交付记录。

实际学习从用户附带的 `wyj-programming` Skill 开始，同时以 PowerShell `Get-Content -Encoding UTF8 .agents/skills/wyj-programming/SKILL.md` 完整核对仓库文件。Skill 为 WYJ v1.0，参考规范修订版 1.2。随后阅读编程指南、README 和三个教学脚本，按规范核对引用、运算、控制流和内置函数。借鉴 `array_tasks.wyj` 的记录引用修改，以及 `student_summary.wyj` 的固定次数读取和显式校验。使用 `:=`、严格布尔条件、点号字段、单参数 `print` 和正索引；使用数组逐项追加，避免假设 WYJ 有字符串切片或数组构造器。依据这些材料编写应用，开发过程未读取解释器内部源码。

计划先实现数据和菜单共用的路径算法，再用独立手算期望验证真实 CLI，最后完成设计、验收与 Git 记录。

## 实现与实测

Skill 文件 SHA-256 为 `7749dc369a87095af23495a692411b67eeae9d2eace1d2c26c674dce49131799`。以记录数组作为图数据，采用邻接表和编号升序的线性选择。道路与两端邻接项共享记录，比较通过布尔参数读取全开放视图。依照规范处理短路、零基下标和整数文本转换。读取多站输入时要求 1～12 个目的地，有失败段时省略行程汇总。

主程序总计 420 物理行，有效代码 389 行。统计命令在 PowerShell 中使用 `(Get-Content -Encoding UTF8 app/campus_navigator.wyj | Where-Object { $_ -match '^\s*[^\s#]' }).Count`，排除空行和纯注释，保留结构行及多行字面量的数据行。

| 命令或操作 | 实际结果与证据 |
|---|---|
| `wsl --list --verbose` | 默认沙箱拒绝，授权后枚举确认 Ubuntu、WSL 版本 2 |
| WSL 宿主启动尝试 1 和 2 | 单次退出码各为 1，分别遇到 Windows 参数引用和 CRLF 问题。[故障摘录](evidence/launch_failures.txt) |
| `python3 main.py app/campus_navigator.wyj`，输入 0 | WSL2 目标环境中退出码 0。[启动输出](evidence/attempt03_smoke.txt) |
| `python3 app/run_tests.py --show-io` | 15 项通过，退出 0，包含同进程五步演示。[各用例 I/O](evidence/attempt01_suite.txt) |
| `python3 app/run_tests.py` | 15 项通过，退出 0。[默认命令输出](evidence/attempt02_suite.txt) |

以工作区临时 LF Bash 脚本修复宿主传参问题并捕获上述三次应用执行，脚本随后移除。应用首轮成功进入解释器后的套件无断言失败。本次无需修改解释器，沿用应用专项和应用复测证据。未收到任务授权之后的修改意见。工程验证完成，等待人工验收。

## Git 与原始会话

预提交基线为 `32e8245d86fb6c81d033f1049bd27af63f4040f6`。拟提交应用、说明、独立测试、实测证据及任务索引。提交后使用 `git rev-parse HEAD`、`git log -1 --oneline` 与工作区状态核对。

从当前进程的 `CODEX_THREAD_ID` 定位到会话 `01a2519a-8dd7-7da1-aa43-e1e5fa566e7b`。同一会话的真实 JSONL 快照已保存到本地 `agent_logs/transcripts/application.jsonl`，未经脱敏。回读尾部记录成功，归档目录由 Git 忽略。快照只覆盖复制前已经落盘的事件。

主提交完成后，`git rev-parse HEAD` 核对应用交付提交为 `24eb19ccd066a6d7075abafb2c0a2fb873f37223`（`feat: build WYJ campus navigator`），当时分支为 `dev/application`，工作区干净。默认沙箱拒绝创建 Git 索引锁，获授权后完成暂存和提交。暂存审查中，原样保留了合并输出里 `unittest` 进度行携带的行尾空格。其余文件通过默认空白检查，测试证据文件通过单独的空白检查（排除行尾空格规则）。

02:03（UTC+08:00）更新本地快照，覆盖应用落地、实测和主提交的工具结果。回读全部 220 条 JSONL 记录均可解析。快照大小为 782,028 字节，SHA-256 为 `04f86f1ba077eebb5a160999e367a2bc4b6f70274e5d08c5ff848d2bc2a30360`。Git 提交树中无该快照。归档和提交记录通过独立文档提交收尾。
