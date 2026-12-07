# 阶段 04 基础解释执行与数据模型验收

阶段三经用户确认验收并合并，`dev/phase-04-runtime` 的起始 HEAD 和 `main` 均为 `6c4f74e`。正式测试在 WSL2 Ubuntu 24.04.1 LTS、Python 3.12.3、Git 2.43.0 执行，开始修改前复跑 106 项全部通过。[环境](../agent_logs/interpreter/phase_04/evidence/04-01_attempt02_environment.txt)

## 运行接口与覆盖

| 任务卡 | 交付及规范覆盖 | 专项 / 完整回归 |
|---|---|---:|
| 04-01 | §4、§6.2、§13.2。七类值、Boolean 与 Integer 独立、有限 Float、复合对象引用和诊断分类。 | 6 / 112 |
| 04-02 | §5.1–5.3。当前及全局的绑定定位、局部遮蔽、Null、未绑定名称与动态类型。 | 6 / 118 |
| 04-03 | §4.2、§6。整数精度、算术优先级及结合性、混合数值、整除取模、除零、浮点范围、允许下溢与负零。 | 10 / 128 |
| 04-04 | §6。大整数与浮点精确比较、Boolean 与数值分离、标量及身份比较、严格布尔和短路。 | 8 / 136 |
| 04-05 | §7–8。每次创建新数组和记录、源顺序求值、链式访问、引用共享、严格下标和已有字段。 | 6 / 142 |
| 04-06 | §5.2、§5.4。先初始化再绑定、赋值捕获、写入前复查原数组、失败时保留已发生的副作用。 | 6 / 148 |
| 04-07 | §2.3、§10.1、§11、§13。CLI、调用顺序、基础内置、输出与阶段边界。 | 20 / 168 |

[实现矩阵](IMPLEMENTATION_PLAN.md#阶段-04-的实测证据与后续边界)逐卡关联测试与 §16.2 的规则编号。[模块接口](MODULE_INTERFACES.md#运行时与-cli)记录运行层和 CLI 契约。

- `values.py` 以精确宿主类型区分 Integer、Float、String、Boolean、Null、Array、Record。数组和记录保存原对象，按身份比较且允许循环引用。Python 十进制文本转换上限仍然适用，输出转换超限为 `E_RESOURCE`。
- `Environment.resolve` 按当前环境、全局父环境的次序查找键。每次运行建立新全局环境。声明初始化时可读原绑定。普通赋值在 RHS 前调用 `Interpreter._capture_target` 定位绑定或容器位置，数组写回前重新检查原下标。
- `Interpreter._evaluate_infix` 按 §6 决定右侧何时求值，普通二元在左右两侧求值成功后才检查类型。混合比较保留原整数精度。运行诊断附源码位置，已知资源或输出异常转换到对应代码。
- `Interpreter._call` 从共享表查名称和参数数量，从左到右求实参。基础内置包括 `print`、`str`、`len`、`append` 和 `remove_at`。CLI 先完成整份程序的静态检查，再运行脚本。按阶段一用户决定，`.wyj` 和 `.txt` 后缀的同内容文件均可执行。

## 实际示例与回归

`python3 -B main.py examples/phase_04_basics.wyj` 退出 0，stderr 为空。示例同时执行变量、运算、记录成员读取、数组修改、共享别名、混合除法及输出。CLI 专项按字节断言以下 stdout。[命令与实际输出](../agent_logs/interpreter/phase_04/evidence/04-07_attempt01_example.txt)

```text
7
小王 的平均分：90.0
90
false
```

最终专项 20 项、完整回归 168 项全部通过，含此前 106 项，0 失败、0 跳过。测试以规范区分 L04 和独立 `.5`、`5.` 的语法错误、`5.foo` 的运行时类型错误、后文静态失败无 stdout、运行期错误保留此前 stdout。另验证了空文件、末尾无 LF、CRLF、路径含空格、参数/文件/编码错误、运行隔离、Unicode 长度、内置类型和元数、循环引用，以及实际 `remove_at` 副作用导致原数组写回下标失效。[CLI 专项](../agent_logs/interpreter/phase_04/evidence/04-07_attempt02_unit.txt) · [完整回归](../agent_logs/interpreter/phase_04/evidence/04-07_attempt02_regression.txt)

## 工程前置条件与后续责任

- 05-01 及 05-02 接入条件分支、循环和跳转。05-03 及 05-04 接入顶层函数注册、局部作用域、返回、递归，以及用真实用户函数验证赋值捕获、初始化、短路和实参副作用。
- 05-05 负责剩余字符串函数 `contains` 及复合内置复验。05-06 负责 `input`、`int`、`float`、`is_int`、`is_float`、`round`，05-07 完成全语言 CLI 回归并核对阶段边界诊断的移除。
- 阶段 04 对用户函数定义、执行到的合法控制流以及调用的未接通内置报告 `E_UNSUPPORTED`。实际语言错误仍按语法、静态或运行类别分流。未发现阻塞基础子集的规范冲突。阶段五的工程接口和回归基线已具备，阶段人工验收由用户确认。

任务卡、Git 与归档状态见[协作记录索引](../agent_logs/README.md#解释器阶段-04)。阶段原始会话与 Codex 协作摘要分别保存，原件待用户核对及归档。

阶段交付复核验证了前序源码、规范摘要、70 个矩阵编号、逐卡状态、证据和链接。首轮 WSL Git 差异检查把 Windows 工作树的 CRLF 识别为修改，复测命令为该次调用单独使用与 Windows 端一致的换行配置，工作树中的规范文件 SHA-256 也与阶段开始时一致。[首轮核对](../agent_logs/interpreter/phase_04/evidence/04-07_attempt01_acceptance.txt) · [复测](../agent_logs/interpreter/phase_04/evidence/04-07_attempt02_acceptance.txt)
