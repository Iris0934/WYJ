# Codex 协作记录索引

协作摘要由 Codex 生成。原始会话由用户按阶段核对和导出。`agent_logs/transcripts/` 用于本地归档，已有的 `transcripts/` 忽略规则覆盖该目录。历史批准及提交记入各阶段索引。

## 解释器阶段 01

| 卡 | 协作摘要 | 检查及测试证据 | 已核对提交 | 原始会话 |
|---|---|---|---|---|
| 01-01 | [审查摘要](interpreter/phase_01/task_01-01.md) | [输入基线](interpreter/phase_01/evidence/01-01_attempt01_inputs.txt)、[专项检查](interpreter/phase_01/evidence/01-01_attempt01_spec.txt) | `3198628` | [本地累计快照](#阶段-06-本地累计会话快照) |
| 01-02 | [初始化摘要](interpreter/phase_01/task_01-02.md) | [目录与忽略规则](interpreter/phase_01/evidence/01-02_attempt01_structure.txt)、[WSL2 导入](interpreter/phase_01/evidence/01-02_attempt01_wsl_import.txt) | `e59eee1` | [本地累计快照](#阶段-06-本地累计会话快照) |
| 01-03 | [矩阵和阶段验收摘要](interpreter/phase_01/task_01-03.md) | [专项复测](interpreter/phase_01/evidence/01-03_attempt03_matrix.txt)、[WSL2 回归](interpreter/phase_01/evidence/01-03_attempt04_wsl_regression.txt)、[阶段验收](interpreter/phase_01/evidence/01-03_attempt05_acceptance.txt) | `b75ee1b` | [本地累计快照](#阶段-06-本地累计会话快照) |

阶段 01 覆盖 01-01 至 01-03，用户已确认初步人工验收通过。阶段一收尾当时核对了当前 Codex 原始会话的本地路径与会话 ID，相关开发过程现包含于[本地累计快照](#阶段-06-本地累计会话快照)。

## 解释器阶段 02

| 卡 | 协作摘要 | 测试证据 | 已核对提交 | 原始会话 |
|---|---|---|---|---|
| 02-01 | [协作摘要](interpreter/phase_02/task_02-01.md) | [专项](interpreter/phase_02/evidence/02-01_attempt01_unit.txt)、[回归](interpreter/phase_02/evidence/02-01_attempt01_regression.txt) | `c4448d5` | [独立副本缺失，见累计快照](#阶段-06-本地累计会话快照) |
| 02-02 | [协作摘要](interpreter/phase_02/task_02-02.md) | [专项](interpreter/phase_02/evidence/02-02_attempt01_unit.txt)、[回归](interpreter/phase_02/evidence/02-02_attempt01_regression.txt) | `b68586a` | [独立副本缺失，见累计快照](#阶段-06-本地累计会话快照) |
| 02-03 | [协作摘要](interpreter/phase_02/task_02-03.md) | [专项](interpreter/phase_02/evidence/02-03_attempt01_unit.txt)、[回归](interpreter/phase_02/evidence/02-03_attempt01_regression.txt) | `a75707a` | [独立副本缺失，见累计快照](#阶段-06-本地累计会话快照) |
| 02-04 | [协作摘要](interpreter/phase_02/task_02-04.md) | [专项](interpreter/phase_02/evidence/02-04_attempt01_unit.txt)、[回归](interpreter/phase_02/evidence/02-04_attempt01_regression.txt) | `e6451a6` | [独立副本缺失，见累计快照](#阶段-06-本地累计会话快照) |
| 02-05 | [协作摘要](interpreter/phase_02/task_02-05.md) | [专项](interpreter/phase_02/evidence/02-05_attempt01_unit.txt)、[回归](interpreter/phase_02/evidence/02-05_attempt01_regression.txt) | `9a4b5e5` | [独立副本缺失，见累计快照](#阶段-06-本地累计会话快照) |
| 02-06 | [协作摘要](interpreter/phase_02/task_02-06.md) | [专项](interpreter/phase_02/evidence/02-06_attempt03_unit.txt)、[回归](interpreter/phase_02/evidence/02-06_attempt03_regression.txt) | `dcaeff6` | [独立副本缺失，见累计快照](#阶段-06-本地累计会话快照) |

2026-12-07 用户确认阶段 02 初步人工验收通过。[Lexer 验收报告](../docs/LEXER_ACCEPTANCE.md)汇总覆盖、测试及阶段边界。

### 阶段 02 会话归档

- 单个会话 `01a24f25-6fc5-7e02-af7d-59456c0cd1e4` 覆盖 Task 02-01 至 Task 02-06。按六张卡逐一核对了成功回归和实际 Git 提交事件。原件位于 CodexHome 的 `sessions/2026/12/07/rollout-2026-12-07T14-16-23-01a24f25-6fc5-7e02-af7d-59456c0cd1e4.jsonl`，以只读方式核对。
- 当时的阶段会话副本 `phase_02.jsonl` 来自该会话的第 588–1061 行及首行的基本会话标识。副本为 UTF-8 JSONL，159 条记录，共 291,988 字节，SHA-256 为 `b2f5978ecdcf60649a8971ed00867168268f11c6d033d5132d6b663d7983ab7d`，逐行解析和回读核验通过。
- **删减范围**。仅保留本阶段开发轮次的用户指令、可见回复、工具调用和结果，以及会话和轮次所需标识。移除账户及客户端内部元数据、内部推理记录、执行事件和用量记录。原有阶段一和收尾归档轮次留在原件中。
- **敏感信息审查**。对保留内容及内嵌结构化文本扫描密码、API Key、访问令牌、私钥、授权头、含凭据 URL、Cookie、邮箱和个人目录等常见形式，未发现需替换的凭据或个人信息。工作区路径和已核验的会话 ID 为溯源所需，保留在副本中。
- **状态**。2026-12-07 用户确认可以提交上述归档副本。历史收尾提交 `5b248fc` 包含该副本及归档索引、开发日志和任务状态。阶段四提交 `fc301ac` 取消跟踪。当前工作区缺失该独立副本，阶段二实际开发过程见[本地累计快照](#阶段-06-本地累计会话快照)。

## 解释器阶段 03

| 卡 | 协作摘要 | 测试证据 | 已核对提交 | 原始会话 |
|---|---|---|---|---|
| 03-01 | [协作摘要](interpreter/phase_03/task_03-01.md) | [专项](interpreter/phase_03/evidence/03-01_attempt01_unit.txt)、[回归](interpreter/phase_03/evidence/03-01_attempt01_regression.txt) | `79b0b9e` | [累计快照待确认](transcripts/phase_03.jsonl) |
| 03-02 | [协作摘要](interpreter/phase_03/task_03-02.md) | [专项](interpreter/phase_03/evidence/03-02_attempt01_unit.txt)、[回归](interpreter/phase_03/evidence/03-02_attempt01_regression.txt) | `ef3d5e7` | [累计快照待确认](transcripts/phase_03.jsonl) |
| 03-03 | [协作摘要](interpreter/phase_03/task_03-03.md) | [专项](interpreter/phase_03/evidence/03-03_attempt01_unit.txt)、[回归](interpreter/phase_03/evidence/03-03_attempt01_regression.txt) | `15e6e05` | [累计快照待确认](transcripts/phase_03.jsonl) |
| 03-04 | [协作摘要](interpreter/phase_03/task_03-04.md) | [专项](interpreter/phase_03/evidence/03-04_attempt01_unit.txt)、[回归](interpreter/phase_03/evidence/03-04_attempt01_regression.txt) | `58a3b81` | [累计快照待确认](transcripts/phase_03.jsonl) |
| 03-05 | [协作摘要](interpreter/phase_03/task_03-05.md) | [专项](interpreter/phase_03/evidence/03-05_attempt01_unit.txt)、[回归](interpreter/phase_03/evidence/03-05_attempt01_regression.txt) | `72702c0` | [累计快照待确认](transcripts/phase_03.jsonl) |
| 03-06 | [协作摘要](interpreter/phase_03/task_03-06.md) | [专项](interpreter/phase_03/evidence/03-06_attempt01_unit.txt)、[回归](interpreter/phase_03/evidence/03-06_attempt01_regression.txt) | `03daf4a` | [累计快照待确认](transcripts/phase_03.jsonl) |
| 03-07 | [协作摘要](interpreter/phase_03/task_03-07.md) | [专项](interpreter/phase_03/evidence/03-07_attempt02_unit.txt)、[回归](interpreter/phase_03/evidence/03-07_attempt03_regression.txt) | `9e7198f` | [累计快照待确认](transcripts/phase_03.jsonl) |

2026-12-07 用户确认阶段 03 初步人工验收通过。[验收报告](../docs/PARSER_ACCEPTANCE.md)对应真实 AST、回归和运行时延期项。

### 阶段 03 累计会话快照

- [累计快照](transcripts/phase_03.jsonl)来自会话 `01a24f25-6fc5-7e02-af7d-59456c0cd1e4`，覆盖阶段 01 的 01-01 至 01-03、阶段 02 的 02-01 至 02-06、阶段 03 的 03-01 至 03-07。已在实际工具输出中核对共 16 张任务卡的提交事件。阶段一规则检查、前期收尾及阶段二归档交互也在范围内。
- 时间边界为会话开始至阶段三开发轮次结束，附本次归档请求的用户消息。快照从原件第 1–1738 行及第 1742 行提取保留记录，源文件为 CodexHome 的 `sessions/2026/12/07/rollout-2026-12-07T14-16-23-01a24f25-6fc5-7e02-af7d-59456c0cd1e4.jsonl`。当时与[阶段二独立归档](#阶段-02-会话归档)重叠的 159 条记录逐条一致，原件与此前归档均保持原样。
- 副本为 UTF-8 JSONL，573 条记录，共 1,192,184 字节，SHA-256 为 `fae8f6d4a3df01d436925a66131c3fc84a4e476ed854a6b3e19c26cd4ab76d1e`。保留用户消息、可见回复、工具调用和结果，以及基本会话和轮次标识。删去账户和客户端内部元数据、内部推理、重复执行事件及用量记录。
- **敏感信息审查**。遮蔽一处早期工具输出中的个人目录名。对保留内容及内嵌结构化文本复查，常见密码、API Key、访问令牌、授权头、私钥、含凭据 URL、邮箱及个人目录模式均未命中。会话 ID、项目路径和工具版本等溯源信息保留。逐行回读并比对了原件快照范围。
- **状态**。阶段三生成的累计副本保存在本地，当前阶段四分支由 `.gitignore` 忽略该文件。

## 解释器阶段 04

| 卡 | 协作摘要 | 测试证据 | 已核对提交 | 原始会话 |
|---|---|---|---|---|
| 04-01 | [协作摘要](interpreter/phase_04/task_04-01.md) | [专项](interpreter/phase_04/evidence/04-01_attempt03_unit.txt)、[回归](interpreter/phase_04/evidence/04-01_attempt03_regression.txt) | `e63f756` | 仅本地归档 |
| 04-02 | [协作摘要](interpreter/phase_04/task_04-02.md) | [专项](interpreter/phase_04/evidence/04-02_attempt01_unit.txt)、[回归](interpreter/phase_04/evidence/04-02_attempt01_regression.txt) | `3a4e2f6` | 仅本地归档 |
| 04-03 | [协作摘要](interpreter/phase_04/task_04-03.md) | [专项](interpreter/phase_04/evidence/04-03_attempt01_unit.txt)、[回归](interpreter/phase_04/evidence/04-03_attempt01_regression.txt) | `57346cf` | 仅本地归档 |
| 04-04 | [协作摘要](interpreter/phase_04/task_04-04.md) | [专项](interpreter/phase_04/evidence/04-04_attempt01_unit.txt)、[回归](interpreter/phase_04/evidence/04-04_attempt01_regression.txt) | `3997c58` | 仅本地归档 |
| 04-05 | [协作摘要](interpreter/phase_04/task_04-05.md) | [专项](interpreter/phase_04/evidence/04-05_attempt01_unit.txt)、[回归](interpreter/phase_04/evidence/04-05_attempt01_regression.txt) | `ae28893` | 仅本地归档 |
| 04-06 | [协作摘要](interpreter/phase_04/task_04-06.md) | [专项](interpreter/phase_04/evidence/04-06_attempt01_unit.txt)、[回归](interpreter/phase_04/evidence/04-06_attempt01_regression.txt) | `1cb945e` | 仅本地归档 |
| 04-07 | [协作摘要](interpreter/phase_04/task_04-07.md) | [专项](interpreter/phase_04/evidence/04-07_attempt02_unit.txt)、[回归](interpreter/phase_04/evidence/04-07_attempt02_regression.txt) | `5e42f2b` | 仅本地归档 |

[基础运行时验收](../docs/RUNTIME_ACCEPTANCE.md) · [阶段四完整回归](interpreter/phase_04/evidence/04-07_attempt02_regression.txt)

### 阶段 04 本地累计会话快照

- 用户确认阶段四初步人工验收通过。会话 ID 为 `01a24f25-6fc5-7e02-af7d-59456c0cd1e4`。原件位于 CodexHome 下的 `sessions/2026/12/07/rollout-2026-12-07T14-16-23-01a24f25-6fc5-7e02-af7d-59456c0cd1e4.jsonl`。
- 快照覆盖自会话开始至 2026-12-07 23:21:43（UTC+08:00），包括阶段一 01-01 至 01-03、阶段二 02-01 至 02-06、阶段三 03-01 至 03-07、阶段四 04-01 至 04-07，以及各阶段之间的交流和本次收尾请求。已核对 23 张任务卡的提交事件，阶段四的七次提交、最终 168 项回归和收尾请求均在快照内。
- 本地文件为 `agent_logs/transcripts/phase_04.jsonl`，2,312 条 JSONL 记录，7,182,615 字节，SHA-256 为 `2f8f42d7012dfd2098547471842160aa0209f14acf34372924459976512b047b`。已逐行校验 JSON 并逐字节回读核对。该快照仅在本地归档，未经敏感信息审查及脱敏。
- 已核对当前分支 Git 索引和提交树，`agent_logs/transcripts/` 无跟踪文件，本地归档由 `.gitignore` 的 `transcripts/` 规则忽略。收尾提交范围为索引、开发日志和任务状态。

## 解释器阶段 05

| 卡 | 协作摘要 | 测试证据 | 已核对提交 | 原始会话 |
|---|---|---|---|---|---|
| 05-01 | [协作摘要](interpreter/phase_05/task_05-01.md) | [专项](../agent_logs/interpreter/phase_05/evidence/05-01_attempt01_unit.txt), [回归](../agent_logs/interpreter/phase_05/evidence/05-01_attempt01_regression.txt) | `4489961` | [仅本地归档](#阶段-05-本地累计会话快照) |
| 05-02 | [协作摘要](interpreter/phase_05/task_05-02.md) | [专项](../agent_logs/interpreter/phase_05/evidence/05-02_attempt01_unit.txt), [回归](../agent_logs/interpreter/phase_05/evidence/05-02_attempt01_regression.txt) | `7918609` | [仅本地归档](#阶段-05-本地累计会话快照) |
| 05-03 | [协作摘要](interpreter/phase_05/task_05-03.md) | [专项](../agent_logs/interpreter/phase_05/evidence/05-03_attempt01_unit.txt), [回归](../agent_logs/interpreter/phase_05/evidence/05-03_attempt01_regression.txt) | `b8260d8` | [仅本地归档](#阶段-05-本地累计会话快照) |
| 05-04 | [协作摘要](interpreter/phase_05/task_05-04.md) | [专项](../agent_logs/interpreter/phase_05/evidence/05-04_attempt01_unit.txt), [回归](../agent_logs/interpreter/phase_05/evidence/05-04_attempt01_regression.txt) | `8a5ba55` | [仅本地归档](#阶段-05-本地累计会话快照) |
| 05-05 | [协作摘要](interpreter/phase_05/task_05-05.md) | [专项](../agent_logs/interpreter/phase_05/evidence/05-05_attempt02_unit.txt), [回归](../agent_logs/interpreter/phase_05/evidence/05-05_attempt02_regression.txt) | `e9d8ae7` | [仅本地归档](#阶段-05-本地累计会话快照) |
| 05-06 | [协作摘要](interpreter/phase_05/task_05-06.md) | [专项](../agent_logs/interpreter/phase_05/evidence/05-06_attempt01_unit.txt), [回归](../agent_logs/interpreter/phase_05/evidence/05-06_attempt01_regression.txt) | `c31fd69` | [仅本地归档](#阶段-05-本地累计会话快照) |
| 05-07 | [协作摘要](interpreter/phase_05/task_05-07.md) | [专项](../agent_logs/interpreter/phase_05/evidence/05-07_attempt01_unit.txt), [回归](../agent_logs/interpreter/phase_05/evidence/05-07_attempt01_regression.txt) | `e9f818a` | [仅本地归档](#阶段-05-本地累计会话快照) |

[阶段五验收报告](../docs/FUNCTIONS_ACCEPTANCE.md) · [完整回归](interpreter/phase_05/evidence/05-07_attempt01_regression.txt) · [交付核对](interpreter/phase_05/evidence/05-07_attempt01_delivery.txt)

### 阶段 05 本地累计会话快照

- 用户确认阶段五初步人工验收通过。会话 ID 为 `01a24f25-6fc5-7e02-af7d-59456c0cd1e4`，原件位于 CodexHome 下的 `sessions/2026/12/07/rollout-2026-12-07T14-16-23-01a24f25-6fc5-7e02-af7d-59456c0cd1e4.jsonl`。
- 快照覆盖自会话开始至 2026-12-07 23:59:18（UTC+08:00），包含阶段一至五。快照前 7,182,615 字节与阶段四本地累计快照一致。已核对阶段五授权、Task 05-01 至 Task 05-07 的七次提交、204 项最终回归及本次初步人工验收与收尾请求。
- [本地快照](transcripts/phase_05.jsonl)共 2,945 条完整 JSONL 记录、9,501,230 字节，SHA-256 为 `1b447580ac2e5729ffc9fa32ed77340fa33c2e25db6a415c3864cd3f707490f6`。归档回读与原件对应字节范围一致。按用户要求仅在本地保存，未经敏感信息审查及脱敏。
- `transcripts/` 由 `.gitignore` 忽略。已核对 Git 索引及提交树，归档目录无跟踪文件。

## 解释器阶段 06

| 卡 | 协作摘要 | 测试证据 | 已核对提交 | 原始会话 |
|---|---|---|---|---|
| 06-01 | [协作摘要](interpreter/phase_06/task_06-01.md) | [专项](interpreter/phase_06/evidence/06-01_attempt01_matrix.txt)、[回归](interpreter/phase_06/evidence/06-01_attempt01_regression.txt) | `8a22f53` | [本地累计快照](#阶段-06-本地累计会话快照) |
| 06-02 | [协作摘要](interpreter/phase_06/task_06-02.md) | [专项](interpreter/phase_06/evidence/06-02_attempt01_cli.txt)、[回归](interpreter/phase_06/evidence/06-02_attempt01_regression.txt) | `b338222` | [本地累计快照](#阶段-06-本地累计会话快照) |
| 06-03 | [协作摘要](interpreter/phase_06/task_06-03.md) | [专项](interpreter/phase_06/evidence/06-03_attempt01_cli.txt)、[回归](interpreter/phase_06/evidence/06-03_attempt01_regression.txt) | `3d1ddbd` | [本地累计快照](#阶段-06-本地累计会话快照) |
| 06-04 | [协作摘要](interpreter/phase_06/task_06-04.md) | [专项](interpreter/phase_06/evidence/06-04_attempt02_cli.txt)、[回归](interpreter/phase_06/evidence/06-04_attempt02_regression.txt) | `0cdf122` | [本地累计快照](#阶段-06-本地累计会话快照) |
| 06-05 | [协作摘要](interpreter/phase_06/task_06-05.md) | [专项](interpreter/phase_06/evidence/06-05_attempt01_review.txt)、[回归](interpreter/phase_06/evidence/06-05_attempt01_regression.txt) | `5930ca5` | [本地累计快照](#阶段-06-本地累计会话快照) |
| 06-06 | [协作摘要](interpreter/phase_06/task_06-06.md) | [专项](interpreter/phase_06/evidence/06-06_attempt01_clean_checkout.txt)、[回归](interpreter/phase_06/evidence/06-06_attempt01_regression.txt) | `fbb7866` | [本地累计快照](#阶段-06-本地累计会话快照) |

### 阶段 06 本地累计会话快照

- 2026-12-08 用户确认“WYJ 解释器六个开发阶段已通过初步人工验收”，授权最终收尾。收尾基线为 `dev/phase-06-integration` 的 `fbb7866`。[最终工程验收](../docs/CONFORMANCE.md#最终验收) · [阶段六测试证据](interpreter/phase_06/evidence/)
- 会话 ID 为 `01a24f25-6fc5-7e02-af7d-59456c0cd1e4`。CodexHome 原件路径为 `sessions/2026/12/07/rollout-2026-12-07T14-16-23-01a24f25-6fc5-7e02-af7d-59456c0cd1e4.jsonl`。以只读方式获取截至 2026-12-08 00:35:38（UTC+08:00）的快照。原件与此前归档未改动。
- [本地累计快照](transcripts/phase_06.jsonl)含 3,708 条完整 JSONL 记录、12,287,961 字节，SHA-256 为 `bd94060f74ec0e5964b0e997d95832144182bea33f9343c17fbed41d029972d2`。逐行解析并回读与原件逐字节核对，前 9,501,230 字节与阶段五累计快照一致。快照包含第 3675 行的本次初步人工验收及收尾授权。
- 逐卡将 Git 中引入协作摘要和检查或测试证据的实际提交，与会话中的工具输出和提交事件核对。覆盖阶段一至六的全部 36 张任务卡。下表是归档中的提交事件行号，各卡的协作摘要及证据见上方分阶段索引。
- 本机缺失阶段二单独副本 `phase_02.jsonl`，累计快照保留阶段二六张卡的实际开发过程。当前快照仅本地保存，按用户要求未作敏感信息审查及脱敏。使用 `git check-ignore -v`、`git ls-files` 及 `git ls-tree` 核对，`transcripts/` 由 `.gitignore` 忽略，当前 Git 索引与提交树均无归档文件。

| 阶段 | 任务卡 | 已核对数 | JSONL 提交事件行号 |
|---|---|---:|---|
| 01 | 01-01 至 01-03 | 3 | 230、311、484 |
| 02 | 02-01 至 02-06 | 6 | 690、744、798、852、913、1046 |
| 03 | 03-01 至 03-07 | 7 | 1324、1383、1434、1489、1536、1585、1722 |
| 04 | 04-01 至 04-07 | 7 | 1991、2021、2047、2073、2099、2128、2277 |
| 05 | 05-01 至 05-07 | 7 | 2496、2550、2617、2665、2750、2815、2912 |
| 06 | 06-01 至 06-06 | 6 | 3169、3247、3314、3412、3504、3656 |

## 课程任务二 · 独立黑盒自动测试

WSL2 实测 144 个用例全部通过，覆盖规范 70 个编号与 12 个内置函数。交付提交为 `052b10743bb38391f8bdf0c9685d8ccd8453d130`。2026-12-08 用户确认初步人工验收通过。[协作摘要](blackbox_tests/DEVELOPMENT.md) · [测试证据](blackbox_tests/evidence/attempt01_suite.txt)

### 独立黑盒测试本地累计会话快照

- 会话 ID 为 `01a24f25-6fc5-7e02-af7d-59456c0cd1e4`，与阶段六归档来自同一 CodexHome 原件。快照覆盖解释器六个开发阶段的 36 张任务卡及独立黑盒测试开发过程。按 JSONL 从 1 开始计数，黑盒任务授权在第 3770 条，交付提交核对在第 3956 条，初步人工验收及收尾授权在第 3984 条。
- [本地累计快照](transcripts/blackbox_tests.jsonl)截至 2026-12-08 01:15:18（UTC+08:00），包含 4,012 条完整记录，共 14,083,070 字节，SHA-256 为 `add4deb6d26957d7a48c6d94c1106cef9ddbe855127fdf12739816ffe6da75f3`。已回读并逐字节核对，前 12,287,961 字节与阶段六快照一致。CodexHome 原件以只读方式打开。
- 快照仅在本地保存，未经脱敏。`transcripts/` 由 Git 忽略，当前索引及提交树中均无归档文件。

## 课程任务四 · 人类编程指南与 Agent Skill

指南和 Skill 已完成工程验收，待人工确认。WSL2 三个示例的 5 项 CLI 检查全部通过。[协作摘要](developer_guide/DEVELOPMENT.md) · [测试证据](developer_guide/evidence/attempt01_examples.txt)

[本地累计会话快照](transcripts/developer_guide.jsonl)的会话 ID 为 `01a24f25-6fc5-7e02-af7d-59456c0cd1e4`，来自与独立黑盒测试快照相同的 CodexHome 原件。前 14,083,070 字节与黑盒归档一致，第 4065 条记录为本次验收授权。快照截至 2026-12-08 01:27:52（UTC+08:00），共 4,131 条完整记录、14,838,120 字节，SHA-256 为 `d65656885a70ecb2344cb61b2132d86c0a33727723d96f5cbb92022c402cc967`。已回读核对，原件保持只读。快照仅在本地保存，未经脱敏，由 Git 忽略。

## 课程任务五 · WYJ Campus Navigator

应用已完成工程测试，等待人工验收。WSL2 中 15 项交互测试通过，包含同会话五步演示。[协作摘要](application/DEVELOPMENT.md) · [实测证据](application/evidence/attempt01_suite.txt) · [测试报告](../app/TEST_REPORT.md)

[原始会话本地快照](transcripts/application.jsonl)来自当前会话 `01a2519a-8dd7-7da1-aa43-e1e5fa566e7b`，保存在 Git 忽略目录，未经脱敏。快照覆盖截至复制时已经落盘的内容。

已核对应用交付提交 `24eb19ccd066a6d7075abafb2c0a2fb873f37223`。2026-12-08 02:03（UTC+08:00）的快照包含 220 条可解析记录，共 782,028 字节，覆盖主提交的工具结果。[记录与校验信息](application/DEVELOPMENT.md#git-与原始会话)

## WYJ 与 Python 性能比较实验

在 WSL2 Ubuntu 24.04.1 LTS、Python 3.12.3 完成六组基准。完整实验 360 次正式运行和 36 次预热全部校验通过，待人工验收。实测源码提交为 `98194494e462c939121067ebe8df804797f2e255`。[协作摘要](benchmark/DEVELOPMENT.md) · [执行证据](benchmark/evidence/full.txt) · [实验报告](../benchmark/PERFORMANCE_REPORT.md)

实测及报告提交为 `d2fcb83a9ba04bb1708684b57c0eaf972f405f6b`。[本地原始会话快照](transcripts/benchmark.jsonl)已回读校验，共 714 条 JSONL 记录，包含实测提交结果，由 Git 忽略。 [校验信息](benchmark/DEVELOPMENT.md#提交与本地归档核对)
