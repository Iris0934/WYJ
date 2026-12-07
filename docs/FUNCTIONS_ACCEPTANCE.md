# 阶段 05 控制流程、函数与内置函数验收

阶段四经用户确认验收并合并。阶段五从 `0d05276` 的 `dev/phase-05-functions` 开始，WSL2 Ubuntu 24.04.1 LTS、Python 3.12.3、Git 2.43.0 的原有 168 项开发测试通过。[环境与基线](../agent_logs/interpreter/phase_05/evidence/05-01_attempt01_baseline.txt)

| 任务 | 实际交付 | 专项 / 完整回归 |
|---|---|---:|
| 05-01 | Boolean 分支、首个匹配、空块和块内绑定 | 3 / 171 |
| 05-02 | while、repeat、break、continue 和最近循环 | 4 / 175 |
| 05-03 | 顶层注册、名称及元数、局部环境、隐式 Null | 5 / 180 |
| 05-04 | return、递归、共享参数及真实函数副作用 | 7 / 186 |
| 05-05 | contains 和阶段四数组、字符串内置复验 | 4 / 190 |
| 05-06 | 输入、转换、舍入与十二个固定签名 | 9 / 198 |
| 05-07 | 完整 CLI 生命周期、示例、错误流及覆盖验收 | 6 / 204 |

05-05 首次专项因内置字典类型注解闭合符写错而未能加载五个测试模块。修复后专项与回归均通过。[失败和复测](../agent_logs/interpreter/phase_05/task_05-05.md)

## 执行机制

- `Interpreter._execute_block` 在原环境依序执行语句。条件分支按顺序检查 Boolean，只执行首个成立分支。while 每轮复查条件，repeat 进入时固定非负 Integer 次数。循环迭代只处理本轮的 break、continue。
- `Interpreter.run` 在全局语句执行前注册所有顶层函数。调用先检查名称和参数数量，再按源码顺序求实参。每次调用建立以全局为父的局部环境，直接传给函数体。参数重绑定留在局部，对共享数组和记录的成员修改即时可见。
- return 携带返回值穿过普通块和循环，由当前函数边界接收。裸 return 和自然结束均为 Null。实测直接及相互递归，宿主递归超限报告带位置的 `E_RESOURCE`。
- 05-04 关闭阶段一及阶段四的延期验证。用真实函数观察名称及元数错误跳过实参、实参与普通二元的左到右求值、数组与记录的初始化顺序、逻辑短路、下标只求一次、RHS 重绑定后写入原容器、缩短原数组后重查失败并保留已发生的输出。[函数副作用证据](../agent_logs/interpreter/phase_05/evidence/05-04_attempt01_unit.txt)

## 内置函数与诊断

十二个名称与固定元数由 `BUILTIN_ARITIES` 提供，运行处理表包含完全相同的名称。合法调用、类型错误及元数不匹配均经开发测试核对。

| 函数 | 验证重点 |
|---|---|
| print、str | 标量共享格式、精确 LF、复合值拒绝、输出错误 |
| len、contains | Unicode 码点计数，精确连续子串，大小写和空串 |
| append、remove_at | 别名与自引用、返回值、合法下标、删除后左移 |
| int、float | 有符号 ASCII 文本、Unicode 去空白、向零截断、非有限结果与转换错误 |
| is_int、is_float | 文本识别、超长整数独立判定、有限浮点判断 |
| round | 中点取偶、保留类型、精确 Integer 位数、拒绝负数 |
| input | 提示原样输出并先刷新，保留空格及空行，无末尾 LF 的最后一行，真 EOF 与流异常 |

CLI 在任何脚本输入输出前完成源读取、Lexer、Parser 和 StaticChecker。动态错误通过 stderr 给出类别、位置和原因并以状态 1 退出，保留已有 stdout。每次运行创建独立全局环境与函数表。阶段四用于未接通控制流、用户函数和内置函数的 `E_UNSUPPORTED` 已移除。[CLI 专项](../agent_logs/interpreter/phase_05/evidence/05-07_attempt01_unit.txt)

## 实际运行

`printf 'Alice\n' | python3 -B main.py examples/phase_05_students.wyj` 退出 0，stderr 为空，重定向输入时捕获的 stdout 如下。[学生示例实测](../agent_logs/interpreter/phase_05/evidence/05-07_attempt01_students.txt)

```text
请输入学生姓名：学生姓名：Alice
平均成绩：90.0
成绩评价：优秀
----------------
----------------
----------------
```

`python3 -B main.py examples/phase_05_functions.wyj` 退出 0，stderr 为空，依次输出 `WYJ runtime`、`2`、`0`、`7`、`120`、`false`、`2.0`。阶段四基础示例也复跑通过。[递归复合示例实测](../agent_logs/interpreter/phase_05/evidence/05-07_attempt01_functions.txt) · [基础示例复跑](../agent_logs/interpreter/phase_05/evidence/05-07_attempt01_basics.txt)

## 阶段结论

- 完整回归 204 项通过，0 失败、0 跳过。阶段四有效回归用例保留，原先只断言阶段占位的测试随各任务替换为实际支持行为验证。[完整回归](../agent_logs/interpreter/phase_05/evidence/05-07_attempt01_regression.txt)
- LANGUAGE.md §16.2 的 70 个编号均有对应实现和开发测试证据。没有已知未实现的规范内功能。阶段六仍承担逐项系统复验、交叉错误诊断及最终交付审查。[规范实现矩阵](IMPLEMENTATION_PLAN.md#阶段-05-的实测证据) · [编号及责任卡实查](../agent_logs/interpreter/phase_05/evidence/05-07_attempt01_matrix.txt)
- 宿主 Python 的递归深度和十进制整数转换上限仍适用，已验证超限诊断。CLI 保留用户确认的任意文件扩展名读取行为。
- 阶段六的工程前置条件具备，待用户人工验收和另行授权。原始会话由用户核对后仅在本地归档。[任务卡、提交与证据索引](../agent_logs/README.md#解释器阶段-05)
