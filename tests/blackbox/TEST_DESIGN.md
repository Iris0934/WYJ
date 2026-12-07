# 测试设计与现场验收

## 总体设计

每个用例是一份实际 WYJ 源程序。执行器只调用公开 CLI，观察 stdout、stderr 和退出状态。预期由语言规范推导。已有开发测试还会检查 Token、AST、作用域等模块接口，黑盒套件从文件读取到退出逐进程验证可见行为。

正常用例合并可在一次执行中独立观察的断言。边界用例固定输入字节、数值类型及截断点。异常用例每个进程仅验证一个预期失败并核对源码位置。组合用例通过确定性输出观察短路、调用、赋值目标、跳转之间的执行顺序。完整规范映射及内置函数签名检查见[覆盖表](COVERAGE.md)。

## 完整用例清单

输出以 JSON 字符串显示换行、空格与控制字符。异常用例的诊断含错误编号、文件名与表中行列。未指定固定列的资源用例要求存在有效列号。结果来自本次 WSL2 执行日志。[真实证据](../../agent_logs/blackbox_tests/evidence/attempt01_suite.txt)

### 源文件与词法

| 用例编号 | 文件路径 | 测试内容 | 类型 | 设计目的 | 预期结果 | 对应规范编号 | 实际结果 |
|---|---|---|---|---|---|---|---|
| empty | [cases/lexical/empty.wyj](cases/lexical/empty.wyj) | 空文件 | 边界 | 验证空输入也能进入并完成脚本生命周期。 | `stdout ""，stderr 为空，退出 0` | L01 | 通过 |
| comment_only | [cases/lexical/comment_only.wyj](cases/lexical/comment_only.wyj) | 纯注释 | 边界 | 验证无末尾换行的注释无需执行任何语句。 | `stdout ""，stderr 为空，退出 0` | L01 | 通过 |
| logical_lf | [cases/lexical/logical_lf.wyj](cases/lexical/logical_lf.wyj) | 逻辑行与词法组合 | 组合 | 比较 LF 与带 BOM、缩进不同的 CRLF 版本，验证括号内换行、大小写、前导零、科学计数法与最长符号。 | `stdout "7\n7\n1000.0\n0.00025\n2\n3.5\n"，stderr 为空，退出 0` | L01、L02、L03、L05、L06、L10、A01、R01 | 通过 |
| logical_crlf | [cases/lexical/logical_crlf.wyj](cases/lexical/logical_crlf.wyj) | 逻辑行与词法组合 | 组合 | 比较 LF 与带 BOM、缩进不同的 CRLF 版本，验证括号内换行、大小写、前导零、科学计数法与最长符号。 | `stdout "7\n7\n1000.0\n0.00025\n2\n3.5\n"，stderr 为空，退出 0` | L01、L02、L03、L05、L06、L10、A01、R01 | 通过 |
| string_escapes | [cases/lexical/string_escapes.wyj](cases/lexical/string_escapes.wyj) | 井号及五种转义 | 正常 | 验证字符串中的井号保持字面值，转义按码点输出。 | `stdout "甲#乙\n行\r列\t\"\\\n"，stderr 为空，退出 0` | L08、B01 | 通过 |
| exponent_missing | [cases/lexical/exponent_missing.wyj](cases/lexical/exponent_missing.wyj) | 指数缺数字 | 异常 | 独立触发 指数缺数字，核对诊断位置与脚本输出。 | `stdout ""，退出非零，E_LEX，1:7` | L07 | 通过 |
| exponent_sign | [cases/lexical/exponent_sign.wyj](cases/lexical/exponent_sign.wyj) | 指数符号后缺数字 | 异常 | 独立触发 指数符号后缺数字，核对诊断位置与脚本输出。 | `stdout ""，退出非零，E_LEX，1:7` | L07 | 通过 |
| literal_infinite | [cases/lexical/literal_infinite.wyj](cases/lexical/literal_infinite.wyj) | 非有限浮点字面量 | 异常 | 独立触发 非有限浮点字面量，核对诊断位置与脚本输出。 | `stdout ""，退出非零，E_LEX，1:7` | L07 | 通过 |
| number_suffix | [cases/lexical/number_suffix.wyj](cases/lexical/number_suffix.wyj) | 数字后缀非法 | 异常 | 独立触发 数字后缀非法，核对诊断位置与脚本输出。 | `stdout ""，退出非零，E_LEX，1:1` | L07 | 通过 |
| number_separator | [cases/lexical/number_separator.wyj](cases/lexical/number_separator.wyj) | 数字分隔符非法 | 异常 | 独立触发 数字分隔符非法，核对诊断位置与脚本输出。 | `stdout ""，退出非零，E_LEX，1:1` | L07 | 通过 |
| unfinished_string | [cases/lexical/unfinished_string.wyj](cases/lexical/unfinished_string.wyj) | 字符串缺少结束引号 | 异常 | 独立触发 字符串缺少结束引号，核对诊断位置与脚本输出。 | `stdout ""，退出非零，E_LEX，1:7` | L09 | 通过 |
| bad_escape | [cases/lexical/bad_escape.wyj](cases/lexical/bad_escape.wyj) | 不支持的字符串转义 | 异常 | 独立触发 不支持的字符串转义，核对诊断位置与脚本输出。 | `stdout ""，退出非零，E_LEX，1:9` | L09 | 通过 |
| semicolon | [cases/lexical/semicolon.wyj](cases/lexical/semicolon.wyj) | 分号触发执行前词法错误 | 异常 | 独立触发 分号触发执行前词法错误，核对诊断位置与脚本输出。 | `stdout ""，退出非零，E_LEX，2:9` | L09、E01 | 通过 |
| invalid_utf8 | [cases/lexical/invalid_utf8.wyj](cases/lexical/invalid_utf8.wyj) | 非法 UTF-8 在执行前拒绝 | 异常 | 保留独立字节夹具，验证无 stdout 且诊断指向第二行的非法字节。 | `stdout ""，退出非零，E_SOURCE，2:3` | §2.1 或 §13.2 附加检查 | 通过 |
| source_nul | [cases/lexical/source_nul.wyj](cases/lexical/source_nul.wyj) | NUL 在注释内也被拒绝 | 异常 | 保留独立字节夹具，验证无 stdout 且诊断指向第二行的非法字节。 | `stdout ""，退出非零，E_SOURCE，2:3` | §2.1 或 §13.2 附加检查 | 通过 |
| isolated_cr | [cases/lexical/isolated_cr.wyj](cases/lexical/isolated_cr.wyj) | 孤立 CR 在注释内也被拒绝 | 异常 | 保留独立字节夹具，验证无 stdout 且诊断指向第二行的非法字节。 | `stdout ""，退出非零，E_SOURCE，2:3` | §2.1 或 §13.2 附加检查 | 通过 |

### 语法

| 用例编号 | 文件路径 | 测试内容 | 类型 | 设计目的 | 预期结果 | 对应规范编号 | 实际结果 |
|---|---|---|---|---|---|---|---|
| outside_newline | [cases/syntax/outside_newline.wyj](cases/syntax/outside_newline.wyj) | 括号外的换行截断算式 | 异常 | 独立触发 括号外的换行截断算式，核对诊断位置与脚本输出。 | `stdout ""，退出非零，E_SYNTAX，2:13` | L04、E01 | 通过 |
| leading_dot | [cases/syntax/leading_dot.wyj](cases/syntax/leading_dot.wyj) | 禁止省略小数点前数字 | 异常 | 独立触发 禁止省略小数点前数字，核对诊断位置与脚本输出。 | `stdout ""，退出非零，E_SYNTAX，1:7` | O12 | 通过 |
| trailing_dot | [cases/syntax/trailing_dot.wyj](cases/syntax/trailing_dot.wyj) | 禁止省略小数点后数字 | 异常 | 独立触发 禁止省略小数点后数字，核对诊断位置与脚本输出。 | `stdout ""，退出非零，E_SYNTAX，1:9` | O12 | 通过 |
| bad_brackets | [cases/syntax/bad_brackets.wyj](cases/syntax/bad_brackets.wyj) | 括号配对失败 | 异常 | 独立触发 括号配对失败，核对诊断位置与脚本输出。 | `stdout ""，退出非零，E_SYNTAX，1:8` | L03、E01 | 通过 |
| missing_end | [cases/syntax/missing_end.wyj](cases/syntax/missing_end.wyj) | 缺少 end 的 EOF | 异常 | 独立触发 缺少 end 的 EOF，核对诊断位置与脚本输出。 | `stdout ""，退出非零，E_SYNTAX，3:1` | E01 | 通过 |
| chain_comparison | [cases/syntax/chain_comparison.wyj](cases/syntax/chain_comparison.wyj) | 拒绝链式比较 | 异常 | 独立触发 拒绝链式比较，核对诊断位置与脚本输出。 | `stdout ""，退出非零，E_SYNTAX，2:13` | O12、E01 | 通过 |
| call_target | [cases/syntax/call_target.wyj](cases/syntax/call_target.wyj) | 调用不能作为赋值目标 | 异常 | 独立触发 调用不能作为赋值目标，核对诊断位置与脚本输出。 | `stdout ""，退出非零，E_SYNTAX，1:7` | O12 | 通过 |
| group_target | [cases/syntax/group_target.wyj](cases/syntax/group_target.wyj) | 括号不能作为赋值起点 | 异常 | 独立触发 括号不能作为赋值起点，核对诊断位置与脚本输出。 | `stdout ""，退出非零，E_SYNTAX，1:1` | O12 | 通过 |
| literal_target | [cases/syntax/literal_target.wyj](cases/syntax/literal_target.wyj) | 字面量不能作为赋值起点 | 异常 | 独立触发 字面量不能作为赋值起点，核对诊断位置与脚本输出。 | `stdout ""，退出非零，E_SYNTAX，1:1` | O12 | 通过 |
| arithmetic_target | [cases/syntax/arithmetic_target.wyj](cases/syntax/arithmetic_target.wyj) | 算式不能作为赋值目标 | 异常 | 独立触发 算式不能作为赋值目标，核对诊断位置与脚本输出。 | `stdout ""，退出非零，E_SYNTAX，1:3` | O12 | 通过 |
| chained_assignment | [cases/syntax/chained_assignment.wyj](cases/syntax/chained_assignment.wyj) | 赋值不是表达式 | 异常 | 独立触发 赋值不是表达式，核对诊断位置与脚本输出。 | `stdout ""，退出非零，E_SYNTAX，1:8` | O12 | 通过 |
| argument_comma | [cases/syntax/argument_comma.wyj](cases/syntax/argument_comma.wyj) | 实参不允许尾逗号 | 异常 | 独立触发 实参不允许尾逗号，核对诊断位置与脚本输出。 | `stdout ""，退出非零，E_SYNTAX，1:9` | F06 | 通过 |
| parameter_comma | [cases/syntax/parameter_comma.wyj](cases/syntax/parameter_comma.wyj) | 形参不允许尾逗号 | 异常 | 独立触发 形参不允许尾逗号，核对诊断位置与脚本输出。 | `stdout ""，退出非零，E_SYNTAX，1:8` | F05 | 通过 |
| empty_array_element | [cases/syntax/empty_array_element.wyj](cases/syntax/empty_array_element.wyj) | 数组不允许空元素 | 异常 | 独立触发 数组不允许空元素，核对诊断位置与脚本输出。 | `stdout ""，退出非零，E_SYNTAX，1:10` | A01 | 通过 |

### 运算符

| 用例编号 | 文件路径 | 测试内容 | 类型 | 设计目的 | 预期结果 | 对应规范编号 | 实际结果 |
|---|---|---|---|---|---|---|---|
| numeric_rules | [cases/operators/numeric_rules.wyj](cases/operators/numeric_rules.wyj) | 算术与逻辑优先级 | 组合 | 核对左结合、数值结果类型、负数取模、精确比较、显式容差及允许下溢。 | `stdout "100000000000000000000\n7\n9\n5\n2\n-2.5\n7.5\n2.5\n2.5\n2.5\n2.0\n-3\n-2\n-3\n2\n3\ntrue\nfalse\ntrue\ntrue\ntrue\ntrue\nfalse\ntrue\ntrue\n0.0\ntrue\n"，stderr 为空，退出 0` | D01、D03、O01、O02、O03、O04、O05、O08、O09、O13 | 通过 |
| eval_order | [cases/operators/eval_order.wyj](cases/operators/eval_order.wyj) | 求值与短路顺序 | 组合 | 用打印观察普通二元、实参、数组和记录的左到右顺序，并证明短路不执行副作用。 | `stdout "1\n2\n3\n7\n4\n5\n9\n6\n7\n8\n9\nfalse\ntrue\nfalse\ntrue\n"，stderr 为空，退出 0` | O10、O15、F01 | 通过 |

### 变量绑定

| 用例编号 | 文件路径 | 测试内容 | 类型 | 设计目的 | 预期结果 | 对应规范编号 | 实际结果 |
|---|---|---|---|---|---|---|---|
| bindings | [cases/variables/bindings.wyj](cases/variables/bindings.wyj) | 绑定与作用域 | 组合 | 检查初始化读取旧绑定、作用域遮蔽、全局写入、函数名称与变量独立。 | `stdout "12\n3\n2\n3\n7\n新类型\n"，stderr 为空，退出 0` | V01、V03、V04、V05、V06、F01 | 通过 |

### 数组与记录

| 用例编号 | 文件路径 | 测试内容 | 类型 | 设计目的 | 预期结果 | 对应规范编号 | 实际结果 |
|---|---|---|---|---|---|---|---|
| shared_objects | [cases/containers/shared_objects.wyj](cases/containers/shared_objects.wyj) | 共享、同一性及嵌套写入 | 组合 | 区分同一对象与同内容对象，验证字段名可为内置名、对象成环及原地删除。 | `stdout "0\nnull\ntrue\nfalse\ntrue\n1\ntrue\ntrue\nfalse\n2\n1\n"，stderr 为空，退出 0` | D04、A01、A02、A04、R01、R02、E03 | 通过 |
| capture_target | [cases/containers/capture_target.wyj](cases/containers/capture_target.wyj) | 右侧重绑后写入原数组 | 组合 | 通过下标计数和右侧重绑，验证下标只求一次且写入捕获的容器。 | `stdout "index\nrhs\n1\n99\n42\n"，stderr 为空，退出 0` | V07、A02 | 通过 |

### 控制流

| 用例编号 | 文件路径 | 测试内容 | 类型 | 设计目的 | 预期结果 | 对应规范编号 | 实际结果 |
|---|---|---|---|---|---|---|---|
| branch_paths | [cases/control_flow/branch_paths.wyj](cases/control_flow/branch_paths.wyj) | 分支首次命中与回退 | 组合 | 后续条件包含动态错误，验证首个分支命中后跳过，并让第二分支和否则分支各有一次命中。 | `stdout "first\nsecond\nfallback\n"，stderr 为空，退出 0` | C01、V05、O10 | 通过 |
| loop_transfers | [cases/control_flow/loop_transfers.wyj](cases/control_flow/loop_transfers.wyj) | 嵌套循环及最近循环跳转 | 组合 | 检查零次循环、continue 后重查条件、repeat 次数只求值一次且消耗当前轮。 | `stdout "count\n2\n2\n2\n3\n"，stderr 为空，退出 0` | C02、C03、C05 | 通过 |

### 用户函数

| 用例编号 | 文件路径 | 测试内容 | 类型 | 设计目的 | 预期结果 | 对应规范编号 | 实际结果 |
|---|---|---|---|---|---|---|---|
| call_frames | [cases/functions/call_frames.wyj](cases/functions/call_frames.wyj) | 前向调用、递归及共享传参 | 组合 | 检查每层递归的局部绑定、相互调用、循环内早退、裸返回和自然返回，以及形参重绑。 | `stdout "120\ntrue\n100\ntrue\n9\n3\nnull\nnull\n"，stderr 为空，退出 0` | F01、F02、F03、F04 | 通过 |

### 内置函数

| 用例编号 | 文件路径 | 测试内容 | 类型 | 设计目的 | 预期结果 | 对应规范编号 | 实际结果 |
|---|---|---|---|---|---|---|---|
| scalar_format | [cases/builtins/scalar_format.wyj](cases/builtins/scalar_format.wyj) | 标量格式 | 正常 | 覆盖 print 和 str 对五种标量的显示、负零、空串及 print 返回 Null。 | `stdout "7\nnull\n2.0\n-0.0\ntrue\nfalse\n\n-7\|2.0\|true\|false\|null\|中\n"，stderr 为空，退出 0` | D02、B01、B09 | 通过 |
| input_lines | [cases/builtins/input_lines.wyj](cases/builtins/input_lines.wyj) | 输入行边界 | 边界 | 用同一真实进程读取空行、CRLF 带空格及无最终 LF 的行，逐字节核对提示。 | `stdout "> []\n> [  WYJ  ]\n> [last]\n"，stderr 为空，退出 0` | B02 | 通过 |
| unicode_text | [cases/builtins/unicode_text.wyj](cases/builtins/unicode_text.wyj) | Unicode 计数和子串 | 边界 | 组合字符分别计数，验证连续子串、大小写和空串。 | `stdout "4\ntrue\ntrue\ntrue\nfalse\nfalse\n"，stderr 为空，退出 0` | B04 | 通过 |
| convert_round | [cases/builtins/convert_round.wyj](cases/builtins/convert_round.wyj) | 转换及中点取偶 | 边界 | 验证 Unicode 去空白、整数截断、十进制指数、负零及 round 类型保持。 | `stdout "7\n-3\n12\n-250.0\n12.0\n12.0\n1.25\n-0.0\n2.0\n4.0\n-2.0\n2.67\n42\n"，stderr 为空，退出 0` | B05、B06、B08 | 通过 |
| recognition | [cases/builtins/recognition.wyj](cases/builtins/recognition.wyj) | 数值文本识别边界 | 边界 | 将同一组文本交给两个识别函数，区分词形、ASCII 数字与有限数。 | `stdout "true\ntrue\ntrue\ntrue\ntrue\ntrue\nfalse\ntrue\nfalse\ntrue\nfalse\nfalse\nfalse\nfalse\nfalse\nfalse\nfalse\nfalse\nfalse\nfalse\nfalse\nfalse\nfalse\nfalse\nfalse\nfalse\nfalse\nfalse\nfalse\nfalse\nfalse\nfalse\n"，stderr 为空，退出 0` | B07 | 通过 |
| print_array | [cases/builtins/print_array.wyj](cases/builtins/print_array.wyj) | 拒绝 print([]) | 异常 | 独立触发 拒绝 print([])，核对诊断位置与脚本输出。 | `stdout ""，退出非零，E_TYPE，1:1` | B01 | 通过 |
| print_record | [cases/builtins/print_record.wyj](cases/builtins/print_record.wyj) | 拒绝 print(record {}) | 异常 | 独立触发 拒绝 print(record {})，核对诊断位置与脚本输出。 | `stdout ""，退出非零，E_TYPE，1:1` | B01 | 通过 |
| str_array | [cases/builtins/str_array.wyj](cases/builtins/str_array.wyj) | 拒绝 str([]) | 异常 | 独立触发 拒绝 str([])，核对诊断位置与脚本输出。 | `stdout ""，退出非零，E_TYPE，1:1` | B09 | 通过 |
| str_record | [cases/builtins/str_record.wyj](cases/builtins/str_record.wyj) | 拒绝 str(record {}) | 异常 | 独立触发 拒绝 str(record {})，核对诊断位置与脚本输出。 | `stdout ""，退出非零，E_TYPE，1:1` | B09 | 通过 |
| len_record | [cases/builtins/len_record.wyj](cases/builtins/len_record.wyj) | 拒绝 len(record {}) | 异常 | 独立触发 拒绝 len(record {})，核对诊断位置与脚本输出。 | `stdout ""，退出非零，E_TYPE，1:1` | B04 | 通过 |
| append_scalar | [cases/builtins/append_scalar.wyj](cases/builtins/append_scalar.wyj) | 拒绝 append(1,2) | 异常 | 独立触发 拒绝 append(1,2)，核对诊断位置与脚本输出。 | `stdout ""，退出非零，E_TYPE，1:1` | A04 | 通过 |
| remove_type | [cases/builtins/remove_type.wyj](cases/builtins/remove_type.wyj) | 拒绝 remove_at([0],true) | 异常 | 独立触发 拒绝 remove_at([0],true)，核对诊断位置与脚本输出。 | `stdout ""，退出非零，E_TYPE，1:1` | A04 | 通过 |
| remove_index | [cases/builtins/remove_index.wyj](cases/builtins/remove_index.wyj) | 拒绝 remove_at([0],-1) | 异常 | 独立触发 拒绝 remove_at([0],-1)，核对诊断位置与脚本输出。 | `stdout ""，退出非零，E_INDEX，1:1` | A04 | 通过 |
| input_type | [cases/builtins/input_type.wyj](cases/builtins/input_type.wyj) | 拒绝 input(0) | 异常 | 独立触发 拒绝 input(0)，核对诊断位置与脚本输出。 | `stdout ""，退出非零，E_TYPE，1:1` | B02 | 通过 |
| contains_type | [cases/builtins/contains_type.wyj](cases/builtins/contains_type.wyj) | 拒绝 contains("x",0) | 异常 | 独立触发 拒绝 contains("x",0)，核对诊断位置与脚本输出。 | `stdout ""，退出非零，E_TYPE，1:1` | B04 | 通过 |
| int_bool | [cases/builtins/int_bool.wyj](cases/builtins/int_bool.wyj) | 拒绝 int(true) | 异常 | 独立触发 拒绝 int(true)，核对诊断位置与脚本输出。 | `stdout ""，退出非零，E_TYPE，1:1` | B05 | 通过 |
| int_fraction | [cases/builtins/int_fraction.wyj](cases/builtins/int_fraction.wyj) | 拒绝 int("1.0") | 异常 | 独立触发 拒绝 int("1.0")，核对诊断位置与脚本输出。 | `stdout ""，退出非零，E_CONVERT，1:1` | B05 | 通过 |
| int_unicode | [cases/builtins/int_unicode.wyj](cases/builtins/int_unicode.wyj) | 拒绝 int("１２") | 异常 | 独立触发 拒绝 int("１２")，核对诊断位置与脚本输出。 | `stdout ""，退出非零，E_CONVERT，1:1` | B05 | 通过 |
| float_bool | [cases/builtins/float_bool.wyj](cases/builtins/float_bool.wyj) | 拒绝 float(false) | 异常 | 独立触发 拒绝 float(false)，核对诊断位置与脚本输出。 | `stdout ""，退出非零，E_TYPE，1:1` | B06 | 通过 |
| float_bad | [cases/builtins/float_bad.wyj](cases/builtins/float_bad.wyj) | 拒绝 float(".5") | 异常 | 独立触发 拒绝 float(".5")，核对诊断位置与脚本输出。 | `stdout ""，退出非零，E_CONVERT，1:1` | B06 | 通过 |
| float_infinite | [cases/builtins/float_infinite.wyj](cases/builtins/float_infinite.wyj) | 拒绝 float("1e9999") | 异常 | 独立触发 拒绝 float("1e9999")，核对诊断位置与脚本输出。 | `stdout ""，退出非零，E_RANGE，1:1` | B06 | 通过 |
| float_nan | [cases/builtins/float_nan.wyj](cases/builtins/float_nan.wyj) | 拒绝 float("nan") | 异常 | 独立触发 拒绝 float("nan")，核对诊断位置与脚本输出。 | `stdout ""，退出非零，E_CONVERT，1:1` | B06 | 通过 |
| is_int_type | [cases/builtins/is_int_type.wyj](cases/builtins/is_int_type.wyj) | 拒绝 is_int(7) | 异常 | 独立触发 拒绝 is_int(7)，核对诊断位置与脚本输出。 | `stdout ""，退出非零，E_TYPE，1:1` | B07 | 通过 |
| is_float_type | [cases/builtins/is_float_type.wyj](cases/builtins/is_float_type.wyj) | 拒绝 is_float(7.0) | 异常 | 独立触发 拒绝 is_float(7.0)，核对诊断位置与脚本输出。 | `stdout ""，退出非零，E_TYPE，1:1` | B07 | 通过 |
| round_negative | [cases/builtins/round_negative.wyj](cases/builtins/round_negative.wyj) | 拒绝 round(1.5,-1) | 异常 | 独立触发 拒绝 round(1.5,-1)，核对诊断位置与脚本输出。 | `stdout ""，退出非零，E_RANGE，1:1` | B08 | 通过 |
| round_float | [cases/builtins/round_float.wyj](cases/builtins/round_float.wyj) | 拒绝 round(1.5,0.0) | 异常 | 独立触发 拒绝 round(1.5,0.0)，核对诊断位置与脚本输出。 | `stdout ""，退出非零，E_TYPE，1:1` | B08 | 通过 |
| round_bool_digits | [cases/builtins/round_bool_digits.wyj](cases/builtins/round_bool_digits.wyj) | 拒绝 round(1.5,false) | 异常 | 独立触发 拒绝 round(1.5,false)，核对诊断位置与脚本输出。 | `stdout ""，退出非零，E_TYPE，1:1` | B08 | 通过 |
| round_bool_value | [cases/builtins/round_bool_value.wyj](cases/builtins/round_bool_value.wyj) | 拒绝 round(true,0) | 异常 | 独立触发 拒绝 round(true,0)，核对诊断位置与脚本输出。 | `stdout ""，退出非零，E_TYPE，1:1` | B08 | 通过 |
| print_arity_short | [cases/builtins/print_arity_short.wyj](cases/builtins/print_arity_short.wyj) | print 固定元数，传入 0 项 | 异常 | 独立触发 print 固定元数，传入 0 项，核对诊断位置与脚本输出。 | `stdout ""，退出非零，E_ARITY，1:1` | B01 | 通过 |
| print_arity_long | [cases/builtins/print_arity_long.wyj](cases/builtins/print_arity_long.wyj) | print 固定元数，传入 2 项 | 异常 | 独立触发 print 固定元数，传入 2 项，核对诊断位置与脚本输出。 | `stdout ""，退出非零，E_ARITY，1:1` | B01 | 通过 |
| input_arity_short | [cases/builtins/input_arity_short.wyj](cases/builtins/input_arity_short.wyj) | input 固定元数，传入 0 项 | 异常 | 独立触发 input 固定元数，传入 0 项，核对诊断位置与脚本输出。 | `stdout ""，退出非零，E_ARITY，1:1` | B02 | 通过 |
| input_arity_long | [cases/builtins/input_arity_long.wyj](cases/builtins/input_arity_long.wyj) | input 固定元数，传入 2 项 | 异常 | 独立触发 input 固定元数，传入 2 项，核对诊断位置与脚本输出。 | `stdout ""，退出非零，E_ARITY，1:1` | B02 | 通过 |
| len_arity_short | [cases/builtins/len_arity_short.wyj](cases/builtins/len_arity_short.wyj) | len 固定元数，传入 0 项 | 异常 | 独立触发 len 固定元数，传入 0 项，核对诊断位置与脚本输出。 | `stdout ""，退出非零，E_ARITY，1:1` | B04 | 通过 |
| len_arity_long | [cases/builtins/len_arity_long.wyj](cases/builtins/len_arity_long.wyj) | len 固定元数，传入 2 项 | 异常 | 独立触发 len 固定元数，传入 2 项，核对诊断位置与脚本输出。 | `stdout ""，退出非零，E_ARITY，1:1` | B04 | 通过 |
| append_arity_short | [cases/builtins/append_arity_short.wyj](cases/builtins/append_arity_short.wyj) | append 固定元数，传入 1 项 | 异常 | 独立触发 append 固定元数，传入 1 项，核对诊断位置与脚本输出。 | `stdout ""，退出非零，E_ARITY，1:1` | A04 | 通过 |
| append_arity_long | [cases/builtins/append_arity_long.wyj](cases/builtins/append_arity_long.wyj) | append 固定元数，传入 3 项 | 异常 | 独立触发 append 固定元数，传入 3 项，核对诊断位置与脚本输出。 | `stdout ""，退出非零，E_ARITY，1:1` | A04 | 通过 |
| remove_at_arity_short | [cases/builtins/remove_at_arity_short.wyj](cases/builtins/remove_at_arity_short.wyj) | remove_at 固定元数，传入 1 项 | 异常 | 独立触发 remove_at 固定元数，传入 1 项，核对诊断位置与脚本输出。 | `stdout ""，退出非零，E_ARITY，1:1` | A04 | 通过 |
| remove_at_arity_long | [cases/builtins/remove_at_arity_long.wyj](cases/builtins/remove_at_arity_long.wyj) | remove_at 固定元数，传入 3 项 | 异常 | 独立触发 remove_at 固定元数，传入 3 项，核对诊断位置与脚本输出。 | `stdout ""，退出非零，E_ARITY，1:1` | A04 | 通过 |
| int_arity_short | [cases/builtins/int_arity_short.wyj](cases/builtins/int_arity_short.wyj) | int 固定元数，传入 0 项 | 异常 | 独立触发 int 固定元数，传入 0 项，核对诊断位置与脚本输出。 | `stdout ""，退出非零，E_ARITY，1:1` | B05 | 通过 |
| int_arity_long | [cases/builtins/int_arity_long.wyj](cases/builtins/int_arity_long.wyj) | int 固定元数，传入 2 项 | 异常 | 独立触发 int 固定元数，传入 2 项，核对诊断位置与脚本输出。 | `stdout ""，退出非零，E_ARITY，1:1` | B05 | 通过 |
| float_arity_short | [cases/builtins/float_arity_short.wyj](cases/builtins/float_arity_short.wyj) | float 固定元数，传入 0 项 | 异常 | 独立触发 float 固定元数，传入 0 项，核对诊断位置与脚本输出。 | `stdout ""，退出非零，E_ARITY，1:1` | B06 | 通过 |
| float_arity_long | [cases/builtins/float_arity_long.wyj](cases/builtins/float_arity_long.wyj) | float 固定元数，传入 2 项 | 异常 | 独立触发 float 固定元数，传入 2 项，核对诊断位置与脚本输出。 | `stdout ""，退出非零，E_ARITY，1:1` | B06 | 通过 |
| str_arity_short | [cases/builtins/str_arity_short.wyj](cases/builtins/str_arity_short.wyj) | str 固定元数，传入 0 项 | 异常 | 独立触发 str 固定元数，传入 0 项，核对诊断位置与脚本输出。 | `stdout ""，退出非零，E_ARITY，1:1` | B09 | 通过 |
| str_arity_long | [cases/builtins/str_arity_long.wyj](cases/builtins/str_arity_long.wyj) | str 固定元数，传入 2 项 | 异常 | 独立触发 str 固定元数，传入 2 项，核对诊断位置与脚本输出。 | `stdout ""，退出非零，E_ARITY，1:1` | B09 | 通过 |
| is_int_arity_short | [cases/builtins/is_int_arity_short.wyj](cases/builtins/is_int_arity_short.wyj) | is_int 固定元数，传入 0 项 | 异常 | 独立触发 is_int 固定元数，传入 0 项，核对诊断位置与脚本输出。 | `stdout ""，退出非零，E_ARITY，1:1` | B07 | 通过 |
| is_int_arity_long | [cases/builtins/is_int_arity_long.wyj](cases/builtins/is_int_arity_long.wyj) | is_int 固定元数，传入 2 项 | 异常 | 独立触发 is_int 固定元数，传入 2 项，核对诊断位置与脚本输出。 | `stdout ""，退出非零，E_ARITY，1:1` | B07 | 通过 |
| is_float_arity_short | [cases/builtins/is_float_arity_short.wyj](cases/builtins/is_float_arity_short.wyj) | is_float 固定元数，传入 0 项 | 异常 | 独立触发 is_float 固定元数，传入 0 项，核对诊断位置与脚本输出。 | `stdout ""，退出非零，E_ARITY，1:1` | B07 | 通过 |
| is_float_arity_long | [cases/builtins/is_float_arity_long.wyj](cases/builtins/is_float_arity_long.wyj) | is_float 固定元数，传入 2 项 | 异常 | 独立触发 is_float 固定元数，传入 2 项，核对诊断位置与脚本输出。 | `stdout ""，退出非零，E_ARITY，1:1` | B07 | 通过 |
| round_arity_short | [cases/builtins/round_arity_short.wyj](cases/builtins/round_arity_short.wyj) | round 固定元数，传入 1 项 | 异常 | 独立触发 round 固定元数，传入 1 项，核对诊断位置与脚本输出。 | `stdout ""，退出非零，E_ARITY，1:1` | B08 | 通过 |
| round_arity_long | [cases/builtins/round_arity_long.wyj](cases/builtins/round_arity_long.wyj) | round 固定元数，传入 3 项 | 异常 | 独立触发 round 固定元数，传入 3 项，核对诊断位置与脚本输出。 | `stdout ""，退出非零，E_ARITY，1:1` | B08 | 通过 |
| contains_arity_short | [cases/builtins/contains_arity_short.wyj](cases/builtins/contains_arity_short.wyj) | contains 固定元数，传入 1 项 | 异常 | 独立触发 contains 固定元数，传入 1 项，核对诊断位置与脚本输出。 | `stdout ""，退出非零，E_ARITY，1:1` | B04 | 通过 |
| contains_arity_long | [cases/builtins/contains_arity_long.wyj](cases/builtins/contains_arity_long.wyj) | contains 固定元数，传入 3 项 | 异常 | 独立触发 contains 固定元数，传入 3 项，核对诊断位置与脚本输出。 | `stdout ""，退出非零，E_ARITY，1:1` | B04 | 通过 |

### 异常与诊断

| 用例编号 | 文件路径 | 测试内容 | 类型 | 设计目的 | 预期结果 | 对应规范编号 | 实际结果 |
|---|---|---|---|---|---|---|---|
| duplicate_fields | [cases/errors/duplicate_fields.wyj](cases/errors/duplicate_fields.wyj) | 静态拒绝重名字段 | 异常 | 独立触发 静态拒绝重名字段，核对诊断位置与脚本输出。 | `stdout ""，退出非零，E_STATIC，2:22` | R04、E01 | 通过 |
| keyword_field | [cases/errors/keyword_field.wyj](cases/errors/keyword_field.wyj) | 关键字不能作为记录字段 | 异常 | 独立触发 关键字不能作为记录字段，核对诊断位置与脚本输出。 | `stdout ""，退出非零，E_SYNTAX，1:18` | R04 | 通过 |
| string_field | [cases/errors/string_field.wyj](cases/errors/string_field.wyj) | 字符串不能作为记录字段 | 异常 | 独立触发 字符串不能作为记录字段，核对诊断位置与脚本输出。 | `stdout ""，退出非零，E_SYNTAX，1:18` | R04 | 通过 |
| undefined_read | [cases/errors/undefined_read.wyj](cases/errors/undefined_read.wyj) | 读取未声明变量 | 异常 | 独立触发 读取未声明变量，核对诊断位置与脚本输出。 | `stdout "before\n"，退出非零，E_NAME，2:7` | V02、E02 | 通过 |
| undefined_write | [cases/errors/undefined_write.wyj](cases/errors/undefined_write.wyj) | 赋值不隐式声明变量 | 异常 | 独立触发 赋值不隐式声明变量，核对诊断位置与脚本输出。 | `stdout ""，退出非零，E_NAME，1:1` | V02 | 通过 |
| caller_local | [cases/errors/caller_local.wyj](cases/errors/caller_local.wyj) | 被调用函数不能读调用者的局部变量 | 异常 | 独立触发 被调用函数不能读调用者的局部变量，核对诊断位置与脚本输出。 | `stdout ""，退出非零，E_NAME，2:11` | V04 | 通过 |
| unselected_binding | [cases/errors/unselected_binding.wyj](cases/errors/unselected_binding.wyj) | 未执行分支不创建绑定 | 异常 | 独立触发 未执行分支不创建绑定，核对诊断位置与脚本输出。 | `stdout ""，退出非零，E_NAME，4:7` | V05 | 通过 |
| floor_float | [cases/errors/floor_float.wyj](cases/errors/floor_float.wyj) | 浮点不能整除 | 异常 | 独立触发 浮点不能整除，核对诊断位置与脚本输出。 | `stdout ""，退出非零，E_TYPE，1:10` | O06 | 通过 |
| mod_float | [cases/errors/mod_float.wyj](cases/errors/mod_float.wyj) | 浮点不能取模 | 异常 | 独立触发 浮点不能取模，核对诊断位置与脚本输出。 | `stdout ""，退出非零，E_TYPE，1:8` | O06 | 通过 |
| div_int_zero | [cases/errors/div_int_zero.wyj](cases/errors/div_int_zero.wyj) | 整数零作普通除法除数 | 异常 | 独立触发 整数零作普通除法除数，核对诊断位置与脚本输出。 | `stdout ""，退出非零，E_ZERO，1:8` | O07 | 通过 |
| div_positive_zero | [cases/errors/div_positive_zero.wyj](cases/errors/div_positive_zero.wyj) | 浮点正零作普通除法除数 | 异常 | 独立触发 浮点正零作普通除法除数，核对诊断位置与脚本输出。 | `stdout ""，退出非零，E_ZERO，1:8` | O07 | 通过 |
| div_negative_zero | [cases/errors/div_negative_zero.wyj](cases/errors/div_negative_zero.wyj) | 浮点负零作普通除法除数 | 异常 | 独立触发 浮点负零作普通除法除数，核对诊断位置与脚本输出。 | `stdout ""，退出非零，E_ZERO，1:8` | O07 | 通过 |
| floor_zero | [cases/errors/floor_zero.wyj](cases/errors/floor_zero.wyj) | 整除除数为零 | 异常 | 独立触发 整除除数为零，核对诊断位置与脚本输出。 | `stdout ""，退出非零，E_ZERO，1:8` | O07 | 通过 |
| mod_zero | [cases/errors/mod_zero.wyj](cases/errors/mod_zero.wyj) | 取模除数为零 | 异常 | 独立触发 取模除数为零，核对诊断位置与脚本输出。 | `stdout ""，退出非零，E_ZERO，1:8` | O07 | 通过 |
| or_rhs_type | [cases/errors/or_rhs_type.wyj](cases/errors/or_rhs_type.wyj) | 被执行的 or 右侧须为 Boolean | 异常 | 独立触发 被执行的 or 右侧须为 Boolean，核对诊断位置与脚本输出。 | `stdout ""，退出非零，E_TYPE，1:13` | O11 | 通过 |
| and_rhs_type | [cases/errors/and_rhs_type.wyj](cases/errors/and_rhs_type.wyj) | 被执行的 and 右侧须为 Boolean | 异常 | 独立触发 被执行的 and 右侧须为 Boolean，核对诊断位置与脚本输出。 | `stdout ""，退出非零，E_TYPE，1:12` | O11 | 通过 |
| not_integer | [cases/errors/not_integer.wyj](cases/errors/not_integer.wyj) | not 拒绝 Integer | 异常 | 独立触发 not 拒绝 Integer，核对诊断位置与脚本输出。 | `stdout ""，退出非零，E_TYPE，1:7` | O11 | 通过 |
| bool_add | [cases/errors/bool_add.wyj](cases/errors/bool_add.wyj) | Boolean 拒绝算术 | 异常 | 独立触发 Boolean 拒绝算术，核对诊断位置与脚本输出。 | `stdout ""，退出非零，E_TYPE，1:11` | O11 | 通过 |
| string_order | [cases/errors/string_order.wyj](cases/errors/string_order.wyj) | 字符串拒绝有序比较 | 异常 | 独立触发 字符串拒绝有序比较，核对诊断位置与脚本输出。 | `stdout ""，退出非零，E_TYPE，1:10` | O11 | 通过 |
| string_number | [cases/errors/string_number.wyj](cases/errors/string_number.wyj) | 字符串拒绝隐式数值拼接 | 异常 | 独立触发 字符串拒绝隐式数值拼接，核对诊断位置与脚本输出。 | `stdout ""，退出非零，E_TYPE，1:10` | O11 | 通过 |
| float_overflow | [cases/errors/float_overflow.wyj](cases/errors/float_overflow.wyj) | 运算结果不可为无穷大 | 异常 | 独立触发 运算结果不可为无穷大，核对诊断位置与脚本输出。 | `stdout ""，退出非零，E_RANGE，1:12` | O14 | 通过 |
| left_error_skips_right | [cases/errors/left_error_skips_right.wyj](cases/errors/left_error_skips_right.wyj) | 左侧求值失败跳过右侧 | 异常 | 独立触发 左侧求值失败跳过右侧，核对诊断位置与脚本输出。 | `stdout ""，退出非零，E_NAME，1:7` | O15 | 通过 |
| right_before_type | [cases/errors/right_before_type.wyj](cases/errors/right_before_type.wyj) | 普通二元先求右侧再检查类型 | 异常 | 独立触发 普通二元先求右侧再检查类型，核对诊断位置与脚本输出。 | `stdout "rhs\n"，退出非零，E_TYPE，1:12` | O15、O11、E02 | 通过 |
| negative_index | [cases/errors/negative_index.wyj](cases/errors/negative_index.wyj) | 非法数组下标 -1 | 异常 | 独立触发 非法数组下标 -1，核对诊断位置与脚本输出。 | `stdout ""，退出非零，E_INDEX，1:10` | A03 | 通过 |
| end_index | [cases/errors/end_index.wyj](cases/errors/end_index.wyj) | 非法数组下标 1 | 异常 | 独立触发 非法数组下标 1，核对诊断位置与脚本输出。 | `stdout ""，退出非零，E_INDEX，1:10` | A03 | 通过 |
| float_index | [cases/errors/float_index.wyj](cases/errors/float_index.wyj) | 非法数组下标 0.0 | 异常 | 独立触发 非法数组下标 0.0，核对诊断位置与脚本输出。 | `stdout ""，退出非零，E_TYPE，1:10` | A03 | 通过 |
| bool_index | [cases/errors/bool_index.wyj](cases/errors/bool_index.wyj) | 非法数组下标 false | 异常 | 独立触发 非法数组下标 false，核对诊断位置与脚本输出。 | `stdout ""，退出非零，E_TYPE，1:10` | A03 | 通过 |
| string_index | [cases/errors/string_index.wyj](cases/errors/string_index.wyj) | 字符串不允许下标 | 异常 | 独立触发 字符串不允许下标，核对诊断位置与脚本输出。 | `stdout ""，退出非零，E_TYPE，1:10` | A03 | 通过 |
| no_array_growth | [cases/errors/no_array_growth.wyj](cases/errors/no_array_growth.wyj) | 赋值不能增长数组且目标错误先于 RHS | 异常 | 独立触发 赋值不能增长数组且目标错误先于 RHS，核对诊断位置与脚本输出。 | `stdout ""，退出非零，E_INDEX，2:2` | A05、V07 | 通过 |
| shrink_target | [cases/errors/shrink_target.wyj](cases/errors/shrink_target.wyj) | 右侧缩短原数组后重查下标 | 异常 | 独立触发 右侧缩短原数组后重查下标，核对诊断位置与脚本输出。 | `stdout "removed\n"，退出非零，E_INDEX，7:2` | V07、A03、E02 | 通过 |
| unknown_field_read | [cases/errors/unknown_field_read.wyj](cases/errors/unknown_field_read.wyj) | 读取不存在的字段 | 异常 | 独立触发 读取不存在的字段，核对诊断位置与脚本输出。 | `stdout ""，退出非零，E_FIELD，1:17` | R03 | 通过 |
| unknown_field_write | [cases/errors/unknown_field_write.wyj](cases/errors/unknown_field_write.wyj) | 赋值不能新增字段 | 异常 | 独立触发 赋值不能新增字段，核对诊断位置与脚本输出。 | `stdout ""，退出非零，E_FIELD，2:3` | R03 | 通过 |
| repeat_negative | [cases/errors/repeat_negative.wyj](cases/errors/repeat_negative.wyj) | 非法 repeat 次数 -1 | 异常 | 独立触发 非法 repeat 次数 -1，核对诊断位置与脚本输出。 | `stdout ""，退出非零，E_RANGE，1:8` | C04 | 通过 |
| repeat_float | [cases/errors/repeat_float.wyj](cases/errors/repeat_float.wyj) | 非法 repeat 次数 0.0 | 异常 | 独立触发 非法 repeat 次数 0.0，核对诊断位置与脚本输出。 | `stdout ""，退出非零，E_TYPE，1:8` | C04 | 通过 |
| repeat_bool | [cases/errors/repeat_bool.wyj](cases/errors/repeat_bool.wyj) | 非法 repeat 次数 false | 异常 | 独立触发 非法 repeat 次数 false，核对诊断位置与脚本输出。 | `stdout ""，退出非零，E_TYPE，1:8` | C04 | 通过 |
| when_nonbool | [cases/errors/when_nonbool.wyj](cases/errors/when_nonbool.wyj) | when 条件不接受整数 | 异常 | 独立触发 when 条件不接受整数，核对诊断位置与脚本输出。 | `stdout ""，退出非零，E_TYPE，1:6` | C07 | 通过 |
| while_nonbool | [cases/errors/while_nonbool.wyj](cases/errors/while_nonbool.wyj) | while 条件不接受字符串 | 异常 | 独立触发 while 条件不接受字符串，核对诊断位置与脚本输出。 | `stdout ""，退出非零，E_TYPE，1:7` | C07 | 通过 |
| dead_break | [cases/errors/dead_break.wyj](cases/errors/dead_break.wyj) | 死分支中的 break 仍执行静态检查 | 异常 | 独立触发 死分支中的 break 仍执行静态检查，核对诊断位置与脚本输出。 | `stdout ""，退出非零，E_STATIC，3:5` | C06、E01 | 通过 |
| isolated_continue | [cases/errors/isolated_continue.wyj](cases/errors/isolated_continue.wyj) | 调用者的循环不许可函数内任意 continue | 异常 | 独立触发 调用者的循环不许可函数内任意 continue，核对诊断位置与脚本输出。 | `stdout ""，退出非零，E_STATIC，5:5` | C06、F05 | 通过 |
| top_return | [cases/errors/top_return.wyj](cases/errors/top_return.wyj) | 顶层 return 静态错误 | 异常 | 独立触发 顶层 return 静态错误，核对诊断位置与脚本输出。 | `stdout ""，退出非零，E_STATIC，2:5` | C06、F03 | 通过 |
| duplicate_functions | [cases/errors/duplicate_functions.wyj](cases/errors/duplicate_functions.wyj) | 顶层函数不能重名 | 异常 | 独立触发 顶层函数不能重名，核对诊断位置与脚本输出。 | `stdout ""，退出非零，E_STATIC，3:4` | F05 | 通过 |
| duplicate_params | [cases/errors/duplicate_params.wyj](cases/errors/duplicate_params.wyj) | 同一函数形参不能重名 | 异常 | 独立触发 同一函数形参不能重名，核对诊断位置与脚本输出。 | `stdout ""，退出非零，E_STATIC，1:8` | F05 | 通过 |
| nested_function | [cases/errors/nested_function.wyj](cases/errors/nested_function.wyj) | 拒绝嵌套函数 | 异常 | 独立触发 拒绝嵌套函数，核对诊断位置与脚本输出。 | `stdout ""，退出非零，E_SYNTAX，2:5` | F05 | 通过 |
| bad_call_name | [cases/errors/bad_call_name.wyj](cases/errors/bad_call_name.wyj) | 未知函数先于实参副作用报错 | 异常 | 独立触发 未知函数先于实参副作用报错，核对诊断位置与脚本输出。 | `stdout ""，退出非零，E_NAME，1:1` | F06 | 通过 |
| arity_too_few | [cases/errors/arity_too_few.wyj](cases/errors/arity_too_few.wyj) | 用户函数实参数量不符 | 异常 | 独立触发 用户函数实参数量不符，核对诊断位置与脚本输出。 | `stdout ""，退出非零，E_ARITY，3:1` | F06 | 通过 |
| arity_too_many | [cases/errors/arity_too_many.wyj](cases/errors/arity_too_many.wyj) | 用户函数实参数量不符 | 异常 | 独立触发 用户函数实参数量不符，核对诊断位置与脚本输出。 | `stdout ""，退出非零，E_ARITY，3:1` | F06 | 通过 |
| argument_failure | [cases/errors/argument_failure.wyj](cases/errors/argument_failure.wyj) | 实参出错后不求后续实参 | 异常 | 独立触发 实参出错后不求后续实参，核对诊断位置与脚本输出。 | `stdout ""，退出非零，E_NAME，3:3` | F06、O15 | 通过 |
| reserved_let | [cases/errors/reserved_let.wyj](cases/errors/reserved_let.wyj) | 内置名称不能用于声明 | 异常 | 独立触发 内置名称不能用于声明，核对诊断位置与脚本输出。 | `stdout ""，退出非零，E_STATIC，2:5` | E03、E01 | 通过 |
| reserved_parameter | [cases/errors/reserved_parameter.wyj](cases/errors/reserved_parameter.wyj) | 内置名称不能用作形参 | 异常 | 独立触发 内置名称不能用作形参，核对诊断位置与脚本输出。 | `stdout ""，退出非零，E_STATIC，1:6` | E03 | 通过 |
| reserved_assign | [cases/errors/reserved_assign.wyj](cases/errors/reserved_assign.wyj) | 内置名称不能直接赋值 | 异常 | 独立触发 内置名称不能直接赋值，核对诊断位置与脚本输出。 | `stdout ""，退出非零，E_STATIC，1:1` | E03 | 通过 |
| reserved_function | [cases/errors/reserved_function.wyj](cases/errors/reserved_function.wyj) | 内置名称不能用作用户函数名 | 异常 | 独立触发 内置名称不能用作用户函数名，核对诊断位置与脚本输出。 | `stdout ""，退出非零，E_STATIC，1:4` | E03 | 通过 |
| input_eof | [cases/errors/input_eof.wyj](cases/errors/input_eof.wyj) | EOF 保留已经刷新的提示 | 异常 | 独立触发 EOF 保留已经刷新的提示，核对诊断位置与脚本输出。 | `stdout "before\n> "，退出非零，E_INPUT，2:1` | B03、E02 | 通过 |
| recursion_limit | [cases/errors/recursion_limit.wyj](cases/errors/recursion_limit.wyj) | 受控的递归资源耗尽 | 异常 | 独立触发 受控的递归资源耗尽，核对诊断位置与脚本输出。 | `stdout ""，退出非零，E_RESOURCE，2:有效列` | §2.1 或 §13.2 附加检查 | 通过 |

### 综合运行

| 用例编号 | 文件路径 | 测试内容 | 类型 | 设计目的 | 预期结果 | 对应规范编号 | 实际结果 |
|---|---|---|---|---|---|---|---|
| student_scores | [cases/integration/student_scores.wyj](cases/integration/student_scores.wyj) | 交互式记录更新 | 组合 | 用输入、数组、记录、循环、函数和输出验证跨模块组合。 | `stdout "姓名：成绩：Alice：90.0\n"，stderr 为空，退出 0` | B02、B04、B05、B07、B09、A04、R02、C02、F01 | 通过 |

## 代表用例解析

### 逻辑行与词法组合 · logical_lf

将声明、括号、记录和数组的续行放在同一脚本，另设 CRLF 同伴用例。先创建记录，圆括号内的加法两侧可跨物理行，乘法先结合。再分别读取数组和浮点字段，最后区分整除与普通除法。

```wyj
# 行尾注释
let letter := record {
 a: [007,
 (1 +
 2*3),],
 b: 2.5E-4,
}
	let _x1 := 1e3
let Letter := letter.a[1]
print(letter.a[0])
print(Letter)
print(_x1)
print(letter.b)
print(7//3)
print(7/2)
```

预期为 `stdout "7\n7\n1000.0\n0.00025\n2\n3.5\n"，stderr 为空，退出 0`。实测通过，输出和退出状态与预期一致。验证了括号栈内换行、关键词前缀、名称大小写、前导零、指数、运算符最长匹配。 [源程序](cases/lexical/logical_lf.wyj)

### 求值与短路顺序 · eval_order

用 mark 的打印作为求值探针，让结果与访问顺序同时可观察。先输出 1、2、3 才输出 7。调用、数组及记录再按写法产生后续标记。false and 与 true or 跳过其右侧。

```wyj
fn mark(x) do
    print(x)
    return x
end
fn sum(a,b) do
    return a+b
end
print(mark(1)+mark(2)*mark(3))
print(sum(mark(4),mark(5)))
let a := [mark(6),mark(7),]
let r := record {x:mark(8),y:mark(9),}
print(false and missing)
print(true or missing)
print(false and mark(99)==99)
print(true or 3)
```

预期为 `stdout "1\n2\n3\n7\n4\n5\n9\n6\n7\n8\n9\nfalse\ntrue\nfalse\ntrue\n"，stderr 为空，退出 0`。实测通过，输出和退出状态与预期一致。验证了乘法优先级改变结合方式，普通求值仍从左到右，短路跳过名称访问、类型检查和副作用。 [源程序](cases/operators/eval_order.wyj)

### 绑定与作用域 · bindings

在调用者局部和全局建立同名 x，识别查找范围。第一次重声明读旧值。caller 的局部 x 得到 12，update 修改全局 x 为 3。顶层随后分别读取变量 value 和调用函数 value。

```wyj
let x := 1
let x := x+1
when true do
    let visible := x
end
fn update() do
    x := x+1
end
fn caller() do
    let x := x+10
    update()
    print(x)
end
fn value() do
    return 7
end
let value := 3
caller()
print(x)
print(visible)
print(value)
print(value())
x := "新类型"
print(x)
```

预期为 `stdout "12\n3\n2\n3\n7\n新类型\n"，stderr 为空，退出 0`。实测通过，输出和退出状态与预期一致。验证了声明初始化顺序、块沿用当前环境、全局父环境、函数和变量独立命名空间。 [源程序](cases/variables/bindings.wyj)

### 共享、同一性及嵌套写入 · shared_objects

同时观察对象身份、数组原地操作和记录字段写入。先给空数组追加自身，使第零项与别名相同。随后通过别名改嵌套值、删除首项，使后续元素左移，最后重绑别名。

```wyj
let empty := record {}
let a := []
let alias := a
print(len(a))
print(append(a,a))
print(a[0]==alias)
print(a==[])
let r := record {print:[[1,null,],],s:"中",}
let copy := r
copy.print[0][1] := true
print(r.print[0][1])
print(remove_at(r.print[0],0))
print(r.print[0][0])
print(copy==r)
print(empty==record {})
copy.s := 2
print(r.s)
alias := []
print(len(a))
```

预期为 `stdout "0\nnull\ntrue\nfalse\ntrue\n1\ntrue\ntrue\nfalse\n2\n1\n"，stderr 为空，退出 0`。实测通过，输出和退出状态与预期一致。验证了共享和成环、对象身份比较、记录允许内置名字段、重绑定与原地修改的效果。 [源程序](cases/containers/shared_objects.wyj)

### 右侧重绑后写入原数组 · capture_target

人为让 RHS 改变原变量指向，以探测左值是否已捕获。计算 index 输出 index 并把 n 加到 1。rhs 输出 rhs 并重绑 a。写入后旧共享数组元素为 99，新 a 保持 42。

```wyj
let a := [10,20]
let old := a
let n := 0
fn index() do
    n := n+1
    print("index")
    return 0
end
fn rhs() do
    a := [42]
    print("rhs")
    return 99
end
a[index()] := rhs()
print(n)
print(old[0])
print(a[0])
```

预期为 `stdout "index\nrhs\n1\n99\n42\n"，stderr 为空，退出 0`。实测通过，输出和退出状态与预期一致。验证了先定位后求 RHS，下标只求一次，写入先前捕获的原容器。 [源程序](cases/containers/capture_target.wyj)

### 右侧缩短原数组后重查下标 · shrink_target

通过缩短已捕获的数组，验证初始有效下标仍须复查。下标 0 原先可用。shrink 删除元素、输出 removed，然后返回 8。写回时下标失效，最后一条 print 无法执行。

```wyj
let a := [10]
fn shrink() do
    remove_at(a,0)
    print("removed")
    return 8
end
a[0] := shrink()
print("skip")
```

预期为 `stdout "removed\n"，退出非零，E_INDEX，7:2`。实测通过，输出和退出状态与预期一致，诊断位置与错误编号也一致。验证了写回前复查原下标，失败保留 RHS 副作用并在目标处报告 E_INDEX。 [源程序](cases/errors/shrink_target.wyj)

### 嵌套循环及最近循环跳转 · loop_transfers

把 while 放进 repeat，并在两个循环中分别使用控制转移。零次循环跳过。count 仅运行一次，n 改成 0 也执行既定两轮。内层 continue 跳过 i 为 1 的轮次，break 退出内层；末尾 repeat 的 continue 每次消耗一轮。

```wyj
while false do
    print(missing)
end
repeat 0 times do
    print(missing)
end
let n := 2
fn count() do
    print("count")
    return n
end
repeat count() times do
    n := 0
    let i := 0
    while i < 5 do
        i := i+1
        when i==1 do
            continue
        end
        print(i)
        break
    end
    let seen := i
end
print(seen)
repeat 3 times do
    n := n+1
    continue
    print(missing)
end
print(n)
```

预期为 `stdout "count\n2\n2\n2\n3\n"，stderr 为空，退出 0`。实测通过，输出和退出状态与预期一致。验证了repeat 固定次数，无隐式块作用域，while 每轮重算条件，控制转移只作用最近循环。 [源程序](cases/control_flow/loop_transfers.wyj)

### 前向调用、递归及共享传参 · call_frames

把直接递归、相互递归和共享实参放在一次真实运行中。fact 先调用后定义，保存各层 n 再相乘。even 与 odd 相互调用。update 修改共享对象后重绑形参，循环内 return 结束该次调用；最后验证裸返回和自然返回。

```wyj
print(fact(5))
fn fact(n) do
    when n==0 do
        return 1
    end
    let saved := n
    let partial := fact(n-1)
    return saved*partial
end
fn even(n) do
    when n==0 do
        return true
    end
    return odd(n-1)
end
fn odd(n) do
    when n==0 do
        return false
    end
    return even(n-1)
end
fn update(r,a,x) do
    r.item := a
    a[0] := 9
    a := [100]
    x := 8
    repeat 1 times do
        return a
    end
    print(missing)
end
fn bare() do
    return
end
fn implicit() do
end
let r := record {item:null}
let a := [1]
let x := 3
print(even(4))
print(update(r,a,x)[0])
print(r.item==a)
print(a[0])
print(x)
print(bare())
print(implicit())
```

预期为 `stdout "120\ntrue\n100\ntrue\n9\n3\nnull\nnull\n"，stderr 为空，退出 0`。实测通过，输出和退出状态与预期一致。验证了预注册函数、递归局部独立、按共享传参、形参重绑和 return 边界。 [源程序](cases/functions/call_frames.wyj)

### 输入行边界 · input_lines

先观察提示，再送入三行边界数据，使未及时刷新的实现可被超时捕获。启动解释器后保持 stdin 打开，等待 > 空格。收到后送入 LF 空行、带空格的 CRLF 行、无末尾 LF 的末行，再关闭输入。

```wyj
repeat 3 times do
    print("["+input("> ")+"]")
end
```

预设输入为 `"\n  WYJ  \r\nlast"`。预期为 `stdout "> []\n> [  WYJ  ]\n> [last]\n"，stderr 为空，退出 0`。实测通过，输出和退出状态与预期一致。验证了提示先写并刷新，无输入回显，输入只去掉行结束符，保留空格与空行。 [源程序](cases/builtins/input_lines.wyj)

### 转换及中点取偶 · convert_round

选取有符号文本、负数、下溢和精确二进制中点作为探针。int 去除首尾空白、识别 ASCII 数字，并将负浮点向零截断。float 解析指数，极小数下溢且保留负零；round 分别对正负中点和二进制近似值舍入。

```wyj
print(int("　+007 "))
print(int(-3.99))
print(int(12))
print(float(" -2.5e2 "))
print(float("12"))
print(float(12))
print(float(1.25))
print(float("-1e-9999"))
print(round(2.5,0))
print(round(3.5,0))
print(round(-2.5,0))
print(round(2.675,2))
print(round(42,5))
```

预期为 `stdout "7\n-3\n12\n-250.0\n12.0\n12.0\n1.25\n-0.0\n2.0\n4.0\n-2.0\n2.67\n42\n"，stderr 为空，退出 0`。实测通过，输出和退出状态与预期一致。验证了转换词形、向零截断、有限浮点及下溢、中点取偶、保留数值类型。 [源程序](cases/builtins/convert_round.wyj)

### 死分支中的 break 仍执行静态检查 · dead_break

把非法跳转放在永远不进入的分支，并在前面安置 print。CLI 先检查整棵脚本的静态结构，发现循环外的 break。整个程序退出，前置 print 的 stdout 也为空。

```wyj
print("before")
when false do
    break
end
```

预期为 `stdout ""，退出非零，E_STATIC，3:5`。实测通过，输出和退出状态与预期一致，诊断位置与错误编号也一致。验证了静态检查先于脚本执行，死分支不会隐藏结构性错误。 [源程序](cases/errors/dead_break.wyj)

### 未知函数先于实参副作用报错 · bad_call_name

给未知函数传入带输出的实参，让错误顺序可见。在执行调用时查找名称失败，实参中的 print 未执行，诊断指向调用起点。

```wyj
missing(print("skip"))
```

预期为 `stdout ""，退出非零，E_NAME，1:1`。实测通过，输出和退出状态与预期一致，诊断位置与错误编号也一致。验证了名称检查先于实参求值，动态错误在实际执行时发生。 [源程序](cases/errors/bad_call_name.wyj)

### 交互式记录更新 · student_scores

用确定的输入驱动完整数据流，验证多项已独立测试的规则能共同工作。读姓名和成绩，校验文本后转换并追加，再执行 average 的循环和普通除法，最后打印记录字段与平均分。

```wyj
fn average(a) do
    let total := 0
    let i := 0
    while i < len(a) do
        total := total+a[i]
        i := i+1
    end
    return total/len(a)
end
let student := record {name:input("姓名："),scores:[80,90]}
let text := input("成绩：")
when is_int(text) do
    append(student.scores,int(text))
    print(student.name+"："+str(average(student.scores)))
end
```

预设输入为 `"Alice\n100\n"`。预期为 `stdout "姓名：成绩：Alice：90.0\n"，stderr 为空，退出 0`。实测通过，输出和退出状态与预期一致。验证了CLI 输入输出、条件、转换、复合对象、函数调用和浮点输出的组合语义。 [源程序](cases/integration/student_scores.wyj)

## 执行器原理

1. `load_cases` 读取 JSON 清单并验证编号、脚本路径与实际用例文件一一对应。
2. `execute` 按清单顺序调用当前 Python 的公开 `main.py`，使用文件路径参数和标准库子进程。普通用例用 `input` 参数传入 UTF-8 字节。
3. `interact` 用 `Popen` 打开三条管道。后台线程读取固定长度的提示，控制线程在截止时间内收到后才用 `communicate` 发送预设输入，并继续读完标准流。超时或异常时回收进程。
4. `mismatches` 比较精确 stdout。成功时要求空 stderr 和退出 0。失败时要求正整数退出状态和一条诊断，核对文件名、行列及编号。原因措辞与绝对路径前缀可变化。
5. `main` 捕获超时并打印已捕获的流内容，继续运行后续独立用例。最后汇总总数、通过数与失败数，存在失败返回 1，清单无法加载返回 2。

## 现场验收问答

1. **为什么是黑盒？** 入口只接收 WYJ 文件和标准输入，断言基于标准流与进程状态。
2. **它与开发测试有什么互补？** 开发测试定位模块错误。黑盒测试检查公开 CLI 从读取源码到退出的完整契约。
3. **预期输出从哪里来？** 从 LANGUAGE.md 手算或按规则推导。比如 `7%-3` 的余数为 -2，因为余数与除数同号。
4. **为什么逐字节比较 stdout？** input 提示、末尾 LF、空行及输入中的空格是可观察契约。
5. **如何知道 input 在读前刷新？** `input_lines` 先等待管道中的提示，再发送数据。没有提示时测试到达截止时间。
6. **为什么非法程序分开执行？** 首个错误会终止脚本，独立进程保证每个预期错误都有执行机会。
7. **如何区分静态和动态错误？** `dead_break` 要求前置 stdout 为空，`undefined_read` 要求保留 `before`。
8. **如何观察短路？** `eval_order` 的右侧含未定义名称和可打印标记的函数，输出中不能出现该标记或错误。
9. **为什么赋值需要两个相关用例？** `capture_target` 检查右侧重绑后的原对象写入，`shrink_target` 检查原下标失效时不写入且保留副作用。
10. **如何确定递归调用没有共用同一个局部变量表？** `call_frames` 将每层的 n 保存在局部变量中并在递归返回后使用，预期阶乘为 120。
11. **如何避免依赖 Python 或操作系统诊断细节？** 错误只锁定文件名、行列、WYJ 编号和退出契约。递归的位置列只要求有效。
12. **如何同时核对规范覆盖与通过情况？** 以清单中每个编号的实际用例做映射，再按用例 ID 与日志中逐条 PASS 对齐。

## 实际结果

WSL2 Ubuntu 24.04.1 LTS、Python 3.12.3 实测 **144 个用例通过，0 个失败，退出 0**。映射覆盖 70 个规范验收编号及其复合规则和全部 12 个内置函数。运行期间未发现解释器缺陷，交付针对测试套件。此轮沿用已通过的解释器开发回归证据。[本轮实际输出](../../agent_logs/blackbox_tests/evidence/attempt01_suite.txt)
