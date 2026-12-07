# 阶段 03 Parser、AST 与静态检查验收

依据 WYJ v1.0 修订版 1.2 的 §2.2、§5.3–5.4、§6–10、§12、§13 及 §16。阶段二已合并到 `main` 的 `28dc922`，目标 WSL2 基线的 42 项测试全部通过。

## 交付接口及设计

- [AST 节点](../interpreter/ast_nodes.py)以 Program、Block、Expr、Stmt 和独立的 AssignmentTarget 表达语法。位置沿用 Token 的半开区间，调用、字段、参数及分支保留源码顺序。Group 保存括号范围，Access 保存基础值与有序后缀，避免将可调用目标或计算结果混入赋值目标。
- [Parser](../interpreter/parser.py)通过 `Parser(tokens).parse()` 完整消费程序和唯一 EOF。递归下降将结合顺序交给表达式层次，同层二元运算左折叠，比较只允许一次。每种块只在其拥有的停止符处结束。开发检查可用 `parse_expression()` 消费一个逻辑行及 EOF。非法 token 序列报告 `E_SYNTAX`，宿主递归栈超限报告带位置的 `E_RESOURCE`。
- [StaticChecker](../interpreter/static_checker.py)通过 `check(program)` 遍历完整 AST。显式工作栈携带函数和循环上下文，进入函数时循环深度归零。检查重复函数、形参、记录字段以及非法绑定和跳转。对未知变量、函数、参数数量、类型、索引、字段存在性或除零不求值也不提前拒绝。
- [内置签名](../interpreter/builtin_signatures.py)集中维护 §11 的 12 个名称和固定参数数量。静态检查只读取名称保留规则，后续运行层可复用同一份元数据。记录字段允许使用内置名称。

## 规范必测项目

| 规则与范围 | 阶段 03 实测 | 证据 |
|---|---|---|
| §2.2、§12 的空程序、空块、逻辑行及 EOF | 完整消费合法输入，拒绝同一行多语句、末尾非法项、缺失或提前出现的 EOF | [游标专项](../agent_logs/interpreter/phase_03/evidence/03-01_attempt01_unit.txt) · [基础语句专项](../agent_logs/interpreter/phase_03/evidence/03-04_attempt01_unit.txt) |
| §6、§12 的标量、优先级及结合性 | 断言乘法、括号、左结合、连续一元负号、not 和逻辑优先级，拒绝链式比较、一元加号及缺操作数 | [表达式专项](../agent_logs/interpreter/phase_03/evidence/03-02_attempt01_unit.txt) |
| §7–8、§10 的复合字面量与调用 | 空容器、多行与嵌套、记录和数组尾逗号、调用后访问、有序重复字段，拒绝空项、非法字段、实参尾逗号和方法或二次调用 | [复合表达式专项](../agent_logs/interpreter/phase_03/evidence/03-03_attempt01_unit.txt) |
| §5.4、§12 的声明、赋值及调用语句 | 目标从名称起始，保留有序后缀；只允许直接调用独立成句；拒绝非法目标、独立表达式、链式赋值 | [基础语句专项](../agent_logs/interpreter/phase_03/evidence/03-04_attempt01_unit.txt) |
| L04 和阶段二数字语法延期 | 实测括号外运算符后换行拒绝，括号内允许。独立 `.5` 和 `5.` 及其初始化写法均报 E_SYNTAX，`5.foo` 保留成员访问结构 | [基础语句专项](../agent_logs/interpreter/phase_03/evidence/03-04_attempt01_unit.txt) |
| §9、§12 的控制结构 | 多分支、独立 otherwise、空块、嵌套 while/repeat；拒绝缺 do/times/end、多余 end、错误 otherwise 和逻辑行错误 | [控制结构专项](../agent_logs/interpreter/phase_03/evidence/03-05_attempt01_unit.txt) |
| §9.4、§10、§12 的函数和控制转移 | 先调用后定义、递归调用形状、空形参、裸 return 与表达式返回，拒绝嵌套定义、形参尾逗号和带参数的 break/continue | [函数与跳转专项](../agent_logs/interpreter/phase_03/evidence/03-06_attempt01_unit.txt) |
| §13.1 的静态检查 | 死分支、零次循环和未调用函数全量遍历；重复字段/参数/函数、保留名绑定与非法跳转报告 E_STATIC；合法 `r.print := 2` 及动态错误示例通过静态检查 | [静态专项](../agent_logs/interpreter/phase_03/evidence/03-07_attempt02_unit.txt) |
| §13.2 的诊断边界 | 区分 E_SOURCE、E_LEX、E_SYNTAX、E_STATIC、E_RESOURCE，核对位置；2,048 层括号复测，静态检查可遍历 4,096 项左结合表达式 | [Parser 诊断复测](../agent_logs/interpreter/phase_03/evidence/03-07_attempt02_parser.txt) · [静态专项](../agent_logs/interpreter/phase_03/evidence/03-07_attempt02_unit.txt) |

## 实测记录

| 任务卡 | 专项通过 | 完整回归通过 |
|---|---:|---:|
| 03-01 | 7 | 49 |
| 03-02 | 9 | 58 |
| 03-03 | 8 | 66 |
| 03-04 | 8 | 74 |
| 03-05 | 8 | 82 |
| 03-06 | 8 | 90 |
| 03-07 | 16（13 静态、3 Parser 边界） | 106 |

正式测试环境为 WSL2 Ubuntu 24.04.1 LTS、Python 3.12.3。最终 `python3 -B -m unittest discover -s tests/development -p 'test_*.py' -v` 退出 0，**106 项通过，0 项失败，0 项跳过**，其中包含全部 42 项阶段二基线。[环境实测](../agent_logs/interpreter/phase_03/evidence/03-01_attempt01_environment.txt) · [完整回归](../agent_logs/interpreter/phase_03/evidence/03-07_attempt03_regression.txt)

03-07 首轮诊断专项在过深的括号输入上复现两个入口泄露宿主 `RecursionError`，运行 3 项、2 个子用例报错、退出 1。修复在两个公开入口共用的边界映射为 `E_RESOURCE`，复测两个入口均可报告相关源码位置。宿主递归资源上限仍适用。[失败输出](../agent_logs/interpreter/phase_03/evidence/03-07_attempt01_parser.txt) · [复测输出](../agent_logs/interpreter/phase_03/evidence/03-07_attempt02_parser.txt)

实际样例解析后顶层结构为 Declaration、FunctionDef、CallStatement。声明中的 `1 + 2 * 3` 输出树为 `('Binary', '+', 1, ('*', 2, 3))`。独立死分支示例输出第 2 行第 5 列 `StaticError [E_STATIC]: break outside a loop`。[实际 AST 与诊断](../agent_logs/interpreter/phase_03/evidence/03-07_attempt02_ast.txt)

## 阶段边界和归档

[实现矩阵](IMPLEMENTATION_PLAN.md)记录本阶段结构检查的实际依据和运行时延期项。执行前拒绝整个非法 AST 的证据已具备，CLI 的 stdout、stderr 和退出码仍由 04-07、05-07、06-03 验证。未知名称、元数、类型、数组索引、字段访问和其他运行结果留相应运行时卡。阶段 04 可接收已通过静态检查的 Program，待用户确认本阶段验收及授权。

六张前置卡和最终静态检查卡的逐卡摘要、专项、回归、失败与提交索引见[协作记录](../agent_logs/README.md)。本阶段原始会话已按 ID 与阶段授权消息核对位置，审查和归档待用户确认。

WSL2 已核对任务状态、证据链接、70 个矩阵编号、规范摘要及开发范围。[阶段交付核对](../agent_logs/interpreter/phase_03/evidence/03-07_attempt03_acceptance.txt)
