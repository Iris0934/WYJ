# 阶段 02 Lexer 验收报告

范围为 WYJ v1.0 修订版 1.2 的 §2、§3、§12 词法产生式、§13 诊断和 §16.2 的 L01–L10。源语言规范文件及阶段一接口签名保持一致。

## 交付接口

- [源码读取与规范化](../interpreter/source.py)提供 `read_source(path)` 和 `normalize_source(data, filename)`。对来源字节严格 UTF-8 解码，忽略首个 BOM，统一 CRLF，拒绝孤立 CR 和 NUL。词法器接收已规范化的 `SourceText`。
- [Lexer](../interpreter/lexer.py)通过 `Lexer(source).tokenize()` 返回包含唯一末尾 EOF 的 Token 列表。每次调用从源文本起点重新扫描，遇到非法输入立即报告诊断。扫描循环的各分支消费字符、返回 Token 或抛出错误。
- [Token](../interpreter/tokens.py)保存 kind、词素和值。[源码位置](../interpreter/source_positions.py)采用 Unicode 码点和半开区间，行列从 1 起算。合成 NEWLINE 与 EOF 共用源末尾的空区间。
- [错误定义](../interpreter/errors.py)以 `WyjError` 和 `format_diagnostic` 暴露诊断。读取及编码问题为 `E_SOURCE`，非法词法为 `E_LEX`，括号配对为 `E_SYNTAX`，宿主数字转换安全限制和转换内存失败为 `E_RESOURCE`。

## 规范覆盖

| 编号 | 阶段 02 已验证 | 证据模块 |
|---|---|---|
| L01 | 空文件、纯注释及缺末尾 LF，EOF 与合成换行的区间 | [逻辑行测试](../tests/development/test_lexer_lines.py) |
| L02 | LF 与 CRLF 有相同 Token 和规范化位置，缩进只改变位置 | [逻辑行测试](../tests/development/test_lexer_lines.py) |
| L03 | 三种括号可嵌套，括号内换行被抑制，正确处理错配、漏闭合 | [逻辑行测试](../tests/development/test_lexer_lines.py) |
| L04 | 括号外 `+` 之后有 NEWLINE，语法拒绝由 03-04 验证 | [逻辑行测试](../tests/development/test_lexer_lines.py) |
| L05 | `letter`、`_x1`、大小写、所有保留字、内置名称及非法 Unicode 名称 | [名称和符号测试](../tests/development/test_lexer_names.py) |
| L06 | 前导零、有限浮点与指数、值和边界，负号独立，点号保留 | [数字测试](../tests/development/test_lexer_numbers.py) |
| L07 | 无数字的指数、非法后缀、非有限值、任意精度整数的宿主转换边界 | [数字测试](../tests/development/test_lexer_numbers.py) |
| L08 | 字符串内井号、括号和符号保持字面内容，五种转义正确 | [字符串测试](../tests/development/test_lexer_strings.py) |
| L09 | 未闭合、物理换行、未知转义、单引号和非法分隔符 | [字符串测试](../tests/development/test_lexer_strings.py)、[名称和符号测试](../tests/development/test_lexer_names.py) |
| L10 | `//`、`/`、`:=`、`:` 及比较符按最长匹配 | [名称和符号测试](../tests/development/test_lexer_names.py) |

补充验证包括真实路径读取、严格 UTF-8、单 BOM、第二个 BOM 不被吞掉、孤立 CR、NUL、多行错误、Unicode 与 Tab 列号、2,048 层括号和长注释。[源码基础测试](../tests/development/test_lexer_foundation.py) · [完整词法测试](../tests/development/test_lexer_conformance.py)

## 实测与问题处理

在 WSL2 Ubuntu 24.04.1 LTS、Python 3.12.3、Git 2.43.0 下，跑完全部 6 张卡的专项和已有回归。

| 任务卡 | 专项通过 | 完整回归通过 | 实测 |
|---|---:|---:|---|
| 02-01 | 8 | 10 | [源码基础](../agent_logs/interpreter/phase_02/evidence/02-01_attempt01_unit.txt) |
| 02-02 | 5 | 15 | [名称与符号](../agent_logs/interpreter/phase_02/evidence/02-02_attempt01_unit.txt) |
| 02-03 | 6 | 21 | [数值字面量](../agent_logs/interpreter/phase_02/evidence/02-03_attempt01_unit.txt) |
| 02-04 | 7 | 28 | [字符串](../agent_logs/interpreter/phase_02/evidence/02-04_attempt01_unit.txt) |
| 02-05 | 8 | 36 | [逻辑行与 EOF](../agent_logs/interpreter/phase_02/evidence/02-05_attempt01_unit.txt) |
| 02-06 | 6 | 42 | [专项复测](../agent_logs/interpreter/phase_02/evidence/02-06_attempt03_unit.txt)、[阶段完整回归](../agent_logs/interpreter/phase_02/evidence/02-06_attempt03_regression.txt) |

最终运行 `python3 -B -m unittest discover -s tests/development -p 'test_*.py' -v`，42 项通过（40 项源码与词法测试、2 项工程矩阵测试），0 项失败，0 项跳过，退出 0。Lexer 实际扫描 `let total := 1 + 2.5 # comment`，生成 `LET IDENT ASSIGN INTEGER PLUS FLOAT NEWLINE EOF`，末尾两个 Token 均位于第 1 行第 31 列。[完整 Token 输出](../agent_logs/interpreter/phase_02/evidence/02-06_attempt03_tokens.txt)

02-06 用故障注入复现整数与浮点转换的 `MemoryError`。第一次测试同时触发子用例断言组织问题，调整后重新保留两个真实转换失败。转换边界修复后两者均产生带区间的 `E_RESOURCE`。宿主整数转换阈值也有独立测试，生产代码保留 Python 的默认阈值。[首次失败](../agent_logs/interpreter/phase_02/evidence/02-06_attempt01_unit.txt) · [定位复测](../agent_logs/interpreter/phase_02/evidence/02-06_attempt02_unit.txt)

## 后续验收边界与协作记录

阶段 03 负责 L04 的语法拒绝、独立 `.5` 和 `5.` 的表达式拒绝，以及顶层项、语句结构和跳转上下文。Task 04-07 接入 CLI 后验证文件与诊断流。词法器在 `.5` 和 `5.` 的测试中依规范分离点号和整数。当前没有影响 Lexer 交付的未决规范冲突。

阶段 02 的 6 份协作摘要、按尝试保存的输出和提交索引见 [Codex 协作记录](../agent_logs/README.md)。WSL2 已核对任务状态、证据链接、规范摘要及实现范围。[阶段交付核对](../agent_logs/interpreter/phase_02/evidence/02-06_attempt03_acceptance.txt)

原始会话待用户核对归档，阶段人工验收由用户确认。
