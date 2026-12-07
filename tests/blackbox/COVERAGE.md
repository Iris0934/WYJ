# 规范覆盖对照表

依据 [LANGUAGE.md §16.2](../../LANGUAGE.md#162-功能与边界测试矩阵)。按清单映射核对 70 个唯一编号，下面同号的多个脚本分别验证复合行为。与实际测试日志逐项比对后，表中引用的用例均通过。[实际测试输出](../../agent_logs/blackbox_tests/evidence/attempt01_suite.txt)

| 编号 | 规范检查项 | 实测用例 |
|---|---|---|
| L01 | §2 空文件、纯注释、末尾无 LF | [empty](cases/lexical/empty.wyj)、[comment_only](cases/lexical/comment_only.wyj)、[logical_lf](cases/lexical/logical_lf.wyj)、[logical_crlf](cases/lexical/logical_crlf.wyj) |
| L02 | §2 CRLF 与 LF、不同缩进 | [logical_lf](cases/lexical/logical_lf.wyj)、[logical_crlf](cases/lexical/logical_crlf.wyj) |
| L03 | §2 括号内部跨行表达式 | [logical_lf](cases/lexical/logical_lf.wyj)、[logical_crlf](cases/lexical/logical_crlf.wyj)、[bad_brackets](cases/syntax/bad_brackets.wyj) |
| L04 | §2 括号外 `1 +` 换行 | [outside_newline](cases/syntax/outside_newline.wyj) |
| L05 | §3 `letter`、`_x1`、大小写区分 | [logical_lf](cases/lexical/logical_lf.wyj)、[logical_crlf](cases/lexical/logical_crlf.wyj) |
| L06 | §3 `007`、`1e3`、`2.5E-4` | [logical_lf](cases/lexical/logical_lf.wyj)、[logical_crlf](cases/lexical/logical_crlf.wyj) |
| L07 | §3 非法指数、非有限字面量 | [exponent_missing](cases/lexical/exponent_missing.wyj)、[exponent_sign](cases/lexical/exponent_sign.wyj)、[literal_infinite](cases/lexical/literal_infinite.wyj)、[number_suffix](cases/lexical/number_suffix.wyj)、[number_separator](cases/lexical/number_separator.wyj) |
| L08 | §3 `"a#b"`、合法转义 | [string_escapes](cases/lexical/string_escapes.wyj) |
| L09 | §3 未闭合字符串、未知转义、`;` | [unfinished_string](cases/lexical/unfinished_string.wyj)、[bad_escape](cases/lexical/bad_escape.wyj)、[semicolon](cases/lexical/semicolon.wyj) |
| L10 | §3 `//` 与 `/`、`:=` 与 `:` | [logical_lf](cases/lexical/logical_lf.wyj)、[logical_crlf](cases/lexical/logical_crlf.wyj) |
| D01 | §4 整数大数乘法 | [numeric_rules](cases/operators/numeric_rules.wyj) |
| D02 | §4 Float、Boolean、Null 输出 | [scalar_format](cases/builtins/scalar_format.wyj) |
| D03 | §4 `true == 1`、`null == null` | [numeric_rules](cases/operators/numeric_rules.wyj) |
| D04 | §4 复合对象共享与不同对象比较 | [shared_objects](cases/containers/shared_objects.wyj) |
| V01 | §5 声明、重复 let、动态类型 | [bindings](cases/variables/bindings.wyj) |
| V02 | §5 读取及修改未定义变量 | [undefined_read](cases/errors/undefined_read.wyj)、[undefined_write](cases/errors/undefined_write.wyj) |
| V03 | §5 局部遮蔽、全局更新 | [bindings](cases/variables/bindings.wyj) |
| V04 | §5 函数不读取调用者局部环境 | [bindings](cases/variables/bindings.wyj)、[caller_local](cases/errors/caller_local.wyj) |
| V05 | §5 分支内声明与未执行分支 | [bindings](cases/variables/bindings.wyj)、[branch_paths](cases/control_flow/branch_paths.wyj)、[unselected_binding](cases/errors/unselected_binding.wyj) |
| V06 | §5 变量与用户函数同名 | [bindings](cases/variables/bindings.wyj) |
| V07 | §5 赋值下标函数有副作用 | [capture_target](cases/containers/capture_target.wyj)、[no_array_growth](cases/errors/no_array_growth.wyj)、[shrink_target](cases/errors/shrink_target.wyj) |
| O01 | §6 `1 + 2 * 3`、`(1+2)*3` | [numeric_rules](cases/operators/numeric_rules.wyj) |
| O02 | §6 `10-3-2`、`--2` | [numeric_rules](cases/operators/numeric_rules.wyj) |
| O03 | §6 整数、浮点加减乘、负号 | [numeric_rules](cases/operators/numeric_rules.wyj) |
| O04 | §6 `5/2`、`4/2` | [numeric_rules](cases/operators/numeric_rules.wyj) |
| O05 | §6 `-7//3`、`7%-3` | [numeric_rules](cases/operators/numeric_rules.wyj) |
| O06 | §6 浮点参与 `//` 或 `%` | [floor_float](cases/errors/floor_float.wyj)、[mod_float](cases/errors/mod_float.wyj) |
| O07 | §6 各种零除数，包括 -0.0 | [div_int_zero](cases/errors/div_int_zero.wyj)、[div_positive_zero](cases/errors/div_positive_zero.wyj)、[div_negative_zero](cases/errors/div_negative_zero.wyj)、[floor_zero](cases/errors/floor_zero.wyj)、[mod_zero](cases/errors/mod_zero.wyj) |
| O08 | §6 `5==5.0` 与大整数混合比较 | [numeric_rules](cases/operators/numeric_rules.wyj) |
| O09 | §6 六种比较符、逻辑优先级 | [numeric_rules](cases/operators/numeric_rules.wyj) |
| O10 | §6 `false and missing`、`true or missing` | [eval_order](cases/operators/eval_order.wyj)、[branch_paths](cases/control_flow/branch_paths.wyj) |
| O11 | §6 `false or 3`、`not 1`、`true+1` | [or_rhs_type](cases/errors/or_rhs_type.wyj)、[and_rhs_type](cases/errors/and_rhs_type.wyj)、[not_integer](cases/errors/not_integer.wyj)、[bool_add](cases/errors/bool_add.wyj)、[string_order](cases/errors/string_order.wyj)、[string_number](cases/errors/string_number.wyj)、[right_before_type](cases/errors/right_before_type.wyj) |
| O12 | §6 链式比较、非法赋值目标 | [leading_dot](cases/syntax/leading_dot.wyj)、[trailing_dot](cases/syntax/trailing_dot.wyj)、[chain_comparison](cases/syntax/chain_comparison.wyj)、[call_target](cases/syntax/call_target.wyj)、[group_target](cases/syntax/group_target.wyj)、[literal_target](cases/syntax/literal_target.wyj)、[arithmetic_target](cases/syntax/arithmetic_target.wyj)、[chained_assignment](cases/syntax/chained_assignment.wyj) |
| O13 | §6 `0.1+0.2` 容差检查 | [numeric_rules](cases/operators/numeric_rules.wyj) |
| O14 | §6 `1e308*10.0` | [float_overflow](cases/errors/float_overflow.wyj) |
| O15 | §6 普通二元操作数的副作用顺序 | [eval_order](cases/operators/eval_order.wyj)、[left_error_skips_right](cases/errors/left_error_skips_right.wyj)、[right_before_type](cases/errors/right_before_type.wyj)、[argument_failure](cases/errors/argument_failure.wyj) |
| A01 | §7 空数组、混合元素、末尾逗号 | [logical_lf](cases/lexical/logical_lf.wyj)、[logical_crlf](cases/lexical/logical_crlf.wyj)、[shared_objects](cases/containers/shared_objects.wyj)、[empty_array_element](cases/syntax/empty_array_element.wyj) |
| A02 | §7 索引读写、嵌套数组 | [shared_objects](cases/containers/shared_objects.wyj)、[capture_target](cases/containers/capture_target.wyj) |
| A03 | §7 负数、越界、浮点/布尔下标 | [negative_index](cases/errors/negative_index.wyj)、[end_index](cases/errors/end_index.wyj)、[float_index](cases/errors/float_index.wyj)、[bool_index](cases/errors/bool_index.wyj)、[string_index](cases/errors/string_index.wyj)、[shrink_target](cases/errors/shrink_target.wyj) |
| A04 | §7 append、remove_at、len | [shared_objects](cases/containers/shared_objects.wyj)、[student_scores](cases/integration/student_scores.wyj)、[append_scalar](cases/builtins/append_scalar.wyj)、[remove_type](cases/builtins/remove_type.wyj)、[remove_index](cases/builtins/remove_index.wyj)、[append_arity_short](cases/builtins/append_arity_short.wyj)、[append_arity_long](cases/builtins/append_arity_long.wyj)、[remove_at_arity_short](cases/builtins/remove_at_arity_short.wyj)、[remove_at_arity_long](cases/builtins/remove_at_arity_long.wyj) |
| A05 | §7 `a[len(a)] := 1` | [no_array_growth](cases/errors/no_array_growth.wyj) |
| R01 | §8 空记录、混合字段、嵌套访问 | [logical_lf](cases/lexical/logical_lf.wyj)、[logical_crlf](cases/lexical/logical_crlf.wyj)、[shared_objects](cases/containers/shared_objects.wyj) |
| R02 | §8 修改已存在字段 | [shared_objects](cases/containers/shared_objects.wyj)、[student_scores](cases/integration/student_scores.wyj) |
| R03 | §8 不存在字段读写 | [unknown_field_read](cases/errors/unknown_field_read.wyj)、[unknown_field_write](cases/errors/unknown_field_write.wyj) |
| R04 | §8 重复字段、关键字字段 | [duplicate_fields](cases/errors/duplicate_fields.wyj)、[keyword_field](cases/errors/keyword_field.wyj)、[string_field](cases/errors/string_field.wyj) |
| C01 | §9 when、otherwise when、otherwise | [branch_paths](cases/control_flow/branch_paths.wyj) |
| C02 | §9 while 零次、多次、嵌套 | [loop_transfers](cases/control_flow/loop_transfers.wyj)、[student_scores](cases/integration/student_scores.wyj) |
| C03 | §9 repeat 0、正整数、次数变量修改 | [loop_transfers](cases/control_flow/loop_transfers.wyj) |
| C04 | §9 repeat 负数/浮点/布尔 | [repeat_negative](cases/errors/repeat_negative.wyj)、[repeat_float](cases/errors/repeat_float.wyj)、[repeat_bool](cases/errors/repeat_bool.wyj) |
| C05 | §9 break、continue、嵌套跳转 | [loop_transfers](cases/control_flow/loop_transfers.wyj) |
| C06 | §9 无效跳转置于死分支 | [dead_break](cases/errors/dead_break.wyj)、[isolated_continue](cases/errors/isolated_continue.wyj)、[top_return](cases/errors/top_return.wyj) |
| C07 | §9 非布尔分支或循环条件 | [when_nonbool](cases/errors/when_nonbool.wyj)、[while_nonbool](cases/errors/while_nonbool.wyj) |
| F01 | §10 正常调用、先调用后定义 | [eval_order](cases/operators/eval_order.wyj)、[bindings](cases/variables/bindings.wyj)、[call_frames](cases/functions/call_frames.wyj)、[student_scores](cases/integration/student_scores.wyj) |
| F02 | §10 递归、间接调用 | [call_frames](cases/functions/call_frames.wyj) |
| F03 | §10 return、无 return、循环内 return | [call_frames](cases/functions/call_frames.wyj)、[top_return](cases/errors/top_return.wyj) |
| F04 | §10 形参重绑定、对象成员修改 | [call_frames](cases/functions/call_frames.wyj) |
| F05 | §10 重复函数/形参、嵌套定义 | [parameter_comma](cases/syntax/parameter_comma.wyj)、[isolated_continue](cases/errors/isolated_continue.wyj)、[duplicate_functions](cases/errors/duplicate_functions.wyj)、[duplicate_params](cases/errors/duplicate_params.wyj)、[nested_function](cases/errors/nested_function.wyj) |
| F06 | §10 未定义函数、参数过多或不足 | [argument_comma](cases/syntax/argument_comma.wyj)、[bad_call_name](cases/errors/bad_call_name.wyj)、[arity_too_few](cases/errors/arity_too_few.wyj)、[arity_too_many](cases/errors/arity_too_many.wyj)、[argument_failure](cases/errors/argument_failure.wyj) |
| B01 | §11 print 标量、拒绝复合对象 | [string_escapes](cases/lexical/string_escapes.wyj)、[scalar_format](cases/builtins/scalar_format.wyj)、[print_array](cases/builtins/print_array.wyj)、[print_record](cases/builtins/print_record.wyj)、[print_arity_short](cases/builtins/print_arity_short.wyj)、[print_arity_long](cases/builtins/print_arity_long.wyj) |
| B02 | §11 input 空行、空格、最后一行无 LF | [input_lines](cases/builtins/input_lines.wyj)、[student_scores](cases/integration/student_scores.wyj)、[input_type](cases/builtins/input_type.wyj)、[input_arity_short](cases/builtins/input_arity_short.wyj)、[input_arity_long](cases/builtins/input_arity_long.wyj) |
| B03 | §11 input 到 EOF | [input_eof](cases/errors/input_eof.wyj) |
| B04 | §11 len Unicode、contains 空子串 | [unicode_text](cases/builtins/unicode_text.wyj)、[student_scores](cases/integration/student_scores.wyj)、[len_record](cases/builtins/len_record.wyj)、[contains_type](cases/builtins/contains_type.wyj)、[len_arity_short](cases/builtins/len_arity_short.wyj)、[len_arity_long](cases/builtins/len_arity_long.wyj)、[contains_arity_short](cases/builtins/contains_arity_short.wyj)、[contains_arity_long](cases/builtins/contains_arity_long.wyj) |
| B05 | §11 int 整数文本、浮点截断 | [convert_round](cases/builtins/convert_round.wyj)、[student_scores](cases/integration/student_scores.wyj)、[int_bool](cases/builtins/int_bool.wyj)、[int_fraction](cases/builtins/int_fraction.wyj)、[int_unicode](cases/builtins/int_unicode.wyj)、[int_arity_short](cases/builtins/int_arity_short.wyj)、[int_arity_long](cases/builtins/int_arity_long.wyj) |
| B06 | §11 float 科学计数法、非法或非有限值 | [convert_round](cases/builtins/convert_round.wyj)、[float_bool](cases/builtins/float_bool.wyj)、[float_bad](cases/builtins/float_bad.wyj)、[float_infinite](cases/builtins/float_infinite.wyj)、[float_nan](cases/builtins/float_nan.wyj)、[float_arity_short](cases/builtins/float_arity_short.wyj)、[float_arity_long](cases/builtins/float_arity_long.wyj) |
| B07 | §11 is_int/is_float 边界文本及非字符串 | [recognition](cases/builtins/recognition.wyj)、[student_scores](cases/integration/student_scores.wyj)、[is_int_type](cases/builtins/is_int_type.wyj)、[is_float_type](cases/builtins/is_float_type.wyj)、[is_int_arity_short](cases/builtins/is_int_arity_short.wyj)、[is_int_arity_long](cases/builtins/is_int_arity_long.wyj)、[is_float_arity_short](cases/builtins/is_float_arity_short.wyj)、[is_float_arity_long](cases/builtins/is_float_arity_long.wyj) |
| B08 | §11 round 中点取偶、非法 digits | [convert_round](cases/builtins/convert_round.wyj)、[round_negative](cases/builtins/round_negative.wyj)、[round_float](cases/builtins/round_float.wyj)、[round_bool_digits](cases/builtins/round_bool_digits.wyj)、[round_bool_value](cases/builtins/round_bool_value.wyj)、[round_arity_short](cases/builtins/round_arity_short.wyj)、[round_arity_long](cases/builtins/round_arity_long.wyj) |
| B09 | §11 str 各类标量、拒绝复合值 | [scalar_format](cases/builtins/scalar_format.wyj)、[student_scores](cases/integration/student_scores.wyj)、[str_array](cases/builtins/str_array.wyj)、[str_record](cases/builtins/str_record.wyj)、[str_arity_short](cases/builtins/str_arity_short.wyj)、[str_arity_long](cases/builtins/str_arity_long.wyj) |
| E01 | §13 语法错误前出现 print | [semicolon](cases/lexical/semicolon.wyj)、[outside_newline](cases/syntax/outside_newline.wyj)、[bad_brackets](cases/syntax/bad_brackets.wyj)、[missing_end](cases/syntax/missing_end.wyj)、[chain_comparison](cases/syntax/chain_comparison.wyj)、[duplicate_fields](cases/errors/duplicate_fields.wyj)、[dead_break](cases/errors/dead_break.wyj)、[reserved_let](cases/errors/reserved_let.wyj) |
| E02 | §13 运行时错误前出现 print | [undefined_read](cases/errors/undefined_read.wyj)、[right_before_type](cases/errors/right_before_type.wyj)、[shrink_target](cases/errors/shrink_target.wyj)、[input_eof](cases/errors/input_eof.wyj) |
| E03 | §13 保留内置名称被声明或作为形参 | [shared_objects](cases/containers/shared_objects.wyj)、[reserved_let](cases/errors/reserved_let.wyj)、[reserved_parameter](cases/errors/reserved_parameter.wyj)、[reserved_assign](cases/errors/reserved_assign.wyj)、[reserved_function](cases/errors/reserved_function.wyj) |

## 内置函数

固定参数数目的检查为每个内置函数分别运行 `<名称>_arity_short` 和 `<名称>_arity_long`。过多实参中含输出副作用，预期元数错误先于实参求值发生。

| 名称 | 正常和边界 | 代表错误 |
|---|---|---|
| print | scalar_format、string_escapes | print_array、print_record |
| input | input_lines、student_scores | input_eof、input_type |
| len | unicode_text、shared_objects | len_record |
| append | shared_objects、student_scores | append_scalar |
| remove_at | shared_objects、shrink_target | remove_type、remove_index |
| int | convert_round、student_scores | int_bool、int_fraction、int_unicode |
| float | convert_round | float_bool、float_bad、float_infinite、float_nan |
| str | scalar_format、student_scores | str_array、str_record |
| is_int | recognition、student_scores | is_int_type |
| is_float | recognition | is_float_type |
| round | convert_round | round_negative、round_float、round_bool_digits、round_bool_value |
| contains | unicode_text | contains_type |

附加契约覆盖 §2.1 的非法 UTF-8、NUL 和孤立 CR，§2.2 及 §12 的 EOF、尾逗号和非法访问目标，§10.2 和 §13.2 的递归资源错误。附加项与 §16.2 编号的关系见完整用例表。[测试设计与清单](TEST_DESIGN.md)
