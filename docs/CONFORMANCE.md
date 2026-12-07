# WYJ v1.0 规范一致性报告

审查依据为 [LANGUAGE.md](../LANGUAGE.md) 修订版 1.2。阶段六基线为 `2b31177`，正式测试在 WSL2 Ubuntu 24.04.1 LTS、Python 3.12.3 执行。下表区分基线复验、补充验证及实际缺陷，测试期望依规范推导。

## 第 0–17 章审查

| 章节 | 规则与源码入口 | 取证与基线结果 |
|---|---|---|
| §0–1 | 按 §2–13 与 EBNF 核对，显式声明、块及记录由 `Parser._statement`、`_primary` 支持 | V01、C01–C05、R01。语言设计目标在此作结构审查。 |
| §2 | `source.normalize_source` 严格解码、单 BOM、CRLF、NUL 及孤立 CR。 `main.main` 接受单路径、检查完整程序后才执行 | L01–L04、E01。源码错误和 CLI 的路径、扩展名、输入输出边界有基线证据，非法文件的精确 stderr 交 06-03 补验。 |
| §3 | `Lexer.tokenize`、`_scan_number`、`_scan_string` 按 Unicode 码点定位，以 ASCII 规则识别名称、数字和空白 | L05–L10。额外核对括号错配、.5、5. 与 5.foo 的分层拒绝。 |
| §4 | `values.is_number`、`validate_value` 及 `interpreter._equal` 处理精确类型、有限性和身份 | D01–D04，主机默认十进制文本位数及递归资源限制有独立诊断测试。 |
| §5 | `Environment.resolve` 与 `Interpreter._capture_target` 对应局部、全局查找及目标定位后求 RHS | V01–V07，复合顺序和目标捕获由 06-02 补充组合 CLI。 |
| §6 | `Parser._left_associative`、`_comparison` 与 `Interpreter._evaluate_infix` 处理优先级、类型、有限性、短路及求值顺序 | O01–O15，由 06-02 补跨层组合，由 06-03 补正浮点零及错误流。 |
| §7 | `Interpreter._access_location` 与 `values.check_array_index` 确保整数下标与已有元素 | A01–A05，`_remove_at` 共享该下标检查。 |
| §8 | `_record_field` 保留有序字段，`StaticChecker.check` 检查重复，`_access_location` 拒绝新字段 | R01–R04，带内置名称的字段读写已有证据。 |
| §9 | `_execute_when`、`_execute_while`、`_execute_repeat`、`_execute_iteration` | C01–C07，条件类型、固定次数、最近循环及静态错误均复验。 |
| §10 | `Interpreter.run` 先注册定义。 `_call` 按名称、元数、实参顺序执行。 `_call_user` 隔离环境及返回 | F01–F06，参数共享与动态失败顺序均复验。 |
| §11 | `BUILTIN_ARITIES` 与 `BUILTIN_FUNCTIONS` 覆盖同一组十二个固定签名。 `_format_scalar`、`_input`、`_float_from_text`、`_round` 对应 I/O、转换和舍入边界 | A04、B01–B09 及下文内置复核。宿主重定向 stdout 失败另有基线缺陷 D-06-01。 |
| §12 | `Parser._program` 完整消费 EOF，`_block` 只接纳归属自身的结束符，`_comma_list` 区分参数与容器尾逗号 | L03–L04、O12、A01、R01、F05，合法及非法形式有 Parser 断言，部分待 CLI 加验。 |
| §13 | `main.main` 依序执行 Lexer、Parser、StaticChecker、Interpreter 并分离标准流。 `format_diagnostic` 提供文件、行、列和原因 | E01–E03，错误类别与完整诊断由 06-03 补验，D-06-01 移交 06-04。 |
| §14 | `examples/phase_05_students.wyj` 经真实 CLI，采用 Alice 输入，检查提示与无回显的精确输出 | 基线 `test_phase_05_07_language_student_example` 通过，06-02 复跑真实示例。 |
| §15 | `main.py` 到 `Interpreter._execute` 自有 AST 执行。Integer 与 Float 使用明确宿主边界 | 源码审查和 O、B 编号测试为证据，06-05 核对依赖和可读性。 |
| §16 | 依据 §16.2 的编号逐项复跑，非法程序独立执行 | 下表逐项绑定测试断言，新增 CLI 场景沿用独立进程。 |
| §17 | BOM、数字后缀、静态输出、调用与写入顺序、循环引用、输入及资源限制 | §2–13 的对应行记录实际情况。设计参考及修订历史经文档核对。 |

## §16.2 基线逐项复验

测试链接指向实际用例，结果来自本阶段重新运行的 [204 项基线日志](../agent_logs/interpreter/phase_06/evidence/06-01_attempt01_regression.txt)。同一编号内分别列明所核对的行为及用例。源码函数名按 `模块.函数` 标识，模块位于 [interpreter](../interpreter) 或根目录 `main.py`。报告脚注与下文登记附加边界及基线缺陷。

### 源文本及词法

| 编号 | 规范位置与已复验子规则 | 源码 | 用例 | 基线结果 |
|---|---|---|---|---|
| L01 | §2 空文件、纯注释无输出。末尾无 LF 执行最后一条语句。 | `lexer.tokenize`、`main.main` | [`test_empty_comment_only_no_final_lf_and_crlf`](../tests/development/test_cli_runtime.py)、[`test_synthetic_newline_uses_eof_position_without_moving_cursor`](../tests/development/test_lexer_lines.py) | 通过 |
| L02 | §2 LF、CRLF 得到相同 Token，缩进仅影响位置。整条 CLI 链路输出一致。 | `source.normalize_source`、`lexer.tokenize` | [`test_lf_and_crlf_match_and_indentation_changes_only_positions`](../tests/development/test_lexer_lines.py)、[`test_empty_comment_only_no_final_lf_and_crlf`](../tests/development/test_cli_runtime.py) | 通过 |
| L03 | §2 三类括号内部抑制逻辑换行。括号内多行表达式按原分组解析。 | `lexer.tokenize`、`parser._primary` | [`test_nested_brackets_suppress_newlines_and_ignore_string_comment_brackets`](../tests/development/test_lexer_lines.py)、[`test_parenthesized_multiline_operator_remains_legal`](../tests/development/test_parser_statements.py) | 通过 |
| L04 | §2 括号外运算符后产出 NEWLINE，由 Parser 拒绝。 | `lexer.tokenize`、`parser._finish_line` | [`test_outside_operator_keeps_line_boundary_for_parser`](../tests/development/test_lexer_lines.py)、[`test_l04_rejects_operator_followed_by_newline_outside_brackets`](../tests/development/test_parser_statements.py)、[`test_full_frontend_rejects_before_any_script_output`](../tests/development/test_cli_runtime.py) | 通过 |
| L05 | §3.1 letter 完整扫描，_x1 合法，大小写区分。 | `lexer._scan_name` | [`test_names_scan_before_classifying_keywords`](../tests/development/test_lexer_names.py)、[`test_all_keywords_have_distinct_kinds`](../tests/development/test_lexer_names.py) | 通过 |
| L06 | §3.2 007、1e3、2.5E-4 分别为 7、1000.0、0.00025。负号独立。 | `lexer._scan_number` | [`test_integers_and_floats_preserve_lexeme_and_type`](../tests/development/test_lexer_numbers.py)、[`test_minus_and_dot_boundaries_are_separate_tokens`](../tests/development/test_lexer_numbers.py) | 通过 |
| L07 | §3.2–3.3 缺指数数字、非法数字后缀及非有限 Float 均为 E_LEX。 | `lexer._scan_number` | [`test_invalid_exponents_suffix_and_nonfinite_literals`](../tests/development/test_lexer_numbers.py) | 通过 |
| L08 | §3.4 井号保留为字符串内容。五种转义解码正确。 | `lexer._scan_string`、`lexer._scan_escape` | [`test_empty_unicode_and_symbols_are_literal_content`](../tests/development/test_lexer_strings.py)、[`test_all_five_escapes_are_decoded_and_spelling_is_preserved`](../tests/development/test_lexer_strings.py) | 通过 |
| L09 | §3.4 缺闭引号、物理换行、未知转义和分号均报词法错误。 | `lexer._scan_string`、`lexer._scan_escape`、`lexer._scan_symbol` | [`test_rejects_unclosed_string_physical_newline_or_dangling_escape`](../tests/development/test_lexer_strings.py)、[`test_rejects_unknown_escape_and_keeps_escape_position`](../tests/development/test_lexer_strings.py)、[`test_rejects_undefined_symbols_and_non_ascii_names_or_spacing`](../tests/development/test_lexer_names.py) | 通过 |
| L10 | §3.2 //、:= 及比较符按最长匹配，/、: 保留单独类别。 | `lexer._scan_symbol` | [`test_symbol_scanning_prefers_longest_match`](../tests/development/test_lexer_names.py) | 通过 |

### 值模型

| 编号 | 规范位置与已复验子规则 | 源码 | 用例 | 基线结果 |
|---|---|---|---|---|
| D01 | §4.2 整数乘法保持任意精度。 | `interpreter._arithmetic` | [`test_big_integer_and_mixed_arithmetic`](../tests/development/test_runtime_arithmetic.py) | 通过 |
| D02 | §4、11.2 Float 2.0 和 -0.0、两个 Boolean、Null 保留标量格式。 | `builtin_functions._format_scalar` | [`test_print_and_str_share_exact_scalar_formats`](../tests/development/test_cli_runtime.py) | 通过 |
| D03 | §4.2、6 Boolean 与 Integer/Float 不等，Null 与自身相等。 | `values.is_number`、`interpreter._equal` | [`test_scalar_equality_has_no_implicit_conversion`](../tests/development/test_runtime_logic.py) | 通过 |
| D04 | §4.1 同一数组或记录的别名相等，内容相同的独立对象不等。共享写入及循环引用可观察。 | `interpreter._equal`、`interpreter._capture_target` | [`test_array_and_record_equality_uses_identity_even_for_cycles`](../tests/development/test_runtime_logic.py)、[`test_nested_updates_are_visible_through_shared_aliases`](../tests/development/test_runtime_assignment.py)、[`test_append_remove_and_cycles_keep_reference_semantics`](../tests/development/test_cli_runtime.py) | 通过 |

### 变量和赋值

| 编号 | 规范位置与已复验子规则 | 源码 | 用例 | 基线结果 |
|---|---|---|---|---|
| V01 | §5.2 初始化读旧绑定。重复声明和普通赋值支持动态类型。 | `environment.define`、`interpreter._execute` | [`test_declaration_initializes_before_rebinding_and_can_change_type`](../tests/development/test_runtime_assignment.py) | 通过 |
| V02 | §5.1 未定义名称读取或赋值均报 E_NAME。 | `environment.resolve`、`interpreter._capture_target` | [`test_unknown_read_and_resolution_report_name_location`](../tests/development/test_environment.py)、[`test_bad_target_errors_precede_rhs_and_preserve_container`](../tests/development/test_runtime_assignment.py) | 通过 |
| V03 | §5.1–5.2 局部声明可先读取全局。局部遮蔽保留全局，普通赋值可更新已有全局。 | `environment.resolve`、`interpreter._call_user` | [`test_phase_05_03_global_parent_and_local_shadowing`](../tests/development/test_cli_runtime.py) | 通过 |
| V04 | §5.1、10.1 被调用函数使用全局同名值。仅在调用者局部可见的名称报 E_NAME。 | `interpreter._call_user`、`environment.resolve` | [`test_phase_05_03_global_parent_and_local_shadowing`](../tests/development/test_cli_runtime.py) | 通过 |
| V05 | §5.2 已执行分支创建当前作用域变量。未执行分支不产生绑定。 | `interpreter._execute_block`、`interpreter._execute_when` | [`test_phase_05_01_block_bindings_use_current_environment`](../tests/development/test_cli_runtime.py) | 通过 |
| V06 | §5.3 同名变量读到绑定值，调用独立查函数注册表。 | `interpreter._evaluate_node`、`interpreter._call` | [`test_phase_05_03_forward_registration_and_separate_names`](../tests/development/test_cli_runtime.py) | 通过 |
| V07 | §5.4 下标函数只求值一次且先于 RHS。右侧重绑时写原对象，缩短时复查原下标。 | `interpreter._capture_target`、`interpreter._access_location` | [`test_phase_05_04_assignment_captures_target_before_rhs_rebinding`](../tests/development/test_cli_runtime.py)、[`test_phase_05_04_shrinking_captured_array_keeps_effects_then_fails`](../tests/development/test_cli_runtime.py) | 通过 |

### 运算

| 编号 | 规范位置与已复验子规则 | 源码 | 用例 | 基线结果 |
|---|---|---|---|---|
| O01 | §6 乘法优先，括号改分组，结果 7、9。 | `parser._primary`、`parser._multiplicative`、`interpreter._evaluate_binary` | [`test_precedence_grouping_left_association_and_unary`](../tests/development/test_runtime_arithmetic.py) | 通过 |
| O02 | §6.3 10-3-2 和连续取负得到 5、2。 | `parser._left_associative`、`parser._unary` | [`test_precedence_grouping_left_association_and_unary`](../tests/development/test_runtime_arithmetic.py) | 通过 |
| O03 | §6.2 纯整数加减乘保留整数，混合算术返回 Float，取负保留类型。 | `interpreter._arithmetic`、`interpreter._evaluate_node` | [`test_big_integer_and_mixed_arithmetic`](../tests/development/test_runtime_arithmetic.py)、[`test_precedence_grouping_left_association_and_unary`](../tests/development/test_runtime_arithmetic.py) | 通过 |
| O04 | §6 5/2 为 2.5，4/2 为 Float 2.0。 | `interpreter._arithmetic` | [`test_division_types_floor_and_remainder_sign`](../tests/development/test_runtime_arithmetic.py) | 通过 |
| O05 | §6.3 负整除向下取整，余数与除数同号。 | `interpreter._arithmetic` | [`test_division_types_floor_and_remainder_sign`](../tests/development/test_runtime_arithmetic.py) | 通过 |
| O06 | §6.2 Float 参与 // 或 % 报 E_TYPE。 | `interpreter._arithmetic` | [`test_types_are_checked_before_operating`](../tests/development/test_runtime_arithmetic.py) | 通过 |
| O07 | §6.4 三种除法/取模的非法零除数报 E_ZERO，普通除法包含浮点负零。 | `interpreter._arithmetic` | [`test_zero_and_overflow_report_operator`](../tests/development/test_runtime_arithmetic.py) | 通过，正浮点零见 06-03 |
| O08 | §6.4 5 与 5.0 相等，大整数的混合等值及有序比较保持精度。 | `interpreter._compare`、`interpreter._equal` | [`test_six_comparisons_return_boolean`](../tests/development/test_runtime_logic.py)、[`test_large_integer_comparison_does_not_round_integer`](../tests/development/test_runtime_logic.py) | 通过 |
| O09 | §6 六种比较返回 Boolean。比较比 not 紧，and 比 or 紧。 | `parser._comparison`、`parser._not_expr`、`parser._and_expr`、`interpreter._compare` | [`test_six_comparisons_return_boolean`](../tests/development/test_runtime_logic.py)、[`test_not_binds_outside_comparison_and_can_recur`](../tests/development/test_parser_expressions.py)、[`test_and_binds_more_tightly_than_or`](../tests/development/test_parser_expressions.py) | 通过 |
| O10 | §6 false and 与 true or 各自跳过未定义名称及右侧类型检查。 | `interpreter._evaluate_infix` | [`test_short_circuit_skips_value_and_type_checks`](../tests/development/test_runtime_logic.py)、[`test_phase_05_04_user_function_effects_follow_evaluation_order`](../tests/development/test_cli_runtime.py) | 通过 |
| O11 | §6.2 实际求值的逻辑操作数须为 Boolean，Boolean 算术报类型错误。 | `values.require_boolean`、`interpreter._arithmetic` | [`test_require_boolean_on_executed_operands_and_numeric_ordering`](../tests/development/test_runtime_logic.py)、[`test_types_are_checked_before_operating`](../tests/development/test_runtime_arithmetic.py)、[`test_short_circuit_skips_builtin_side_effects`](../tests/development/test_cli_runtime.py) | 通过 |
| O12 | §5.4、12 链式比较、调用或表达式作为左值、链式赋值均报语法错误。 | `parser._comparison`、`parser._statement` | [`test_rejects_unsupported_prefix_chain_and_missing_operands`](../tests/development/test_parser_expressions.py)、[`test_rejects_illegal_targets_and_noncall_expression_statements`](../tests/development/test_parser_statements.py)、[`test_rejects_chained_assignment_same_line_statements_and_invalid_tail`](../tests/development/test_parser_statements.py) | 通过 |
| O13 | §6.1 显式绝对容差比较通过。 | `interpreter._arithmetic`、`interpreter._compare` | [`test_explicit_float_tolerance`](../tests/development/test_runtime_logic.py) | 通过 |
| O14 | §6.4 1e308 * 10.0 导致 E_RANGE，正常下溢为零。 | `interpreter._arithmetic`、`values.validate_value` | [`test_zero_and_overflow_report_operator`](../tests/development/test_runtime_arithmetic.py)、[`test_rounding_underflow_and_negative_zero`](../tests/development/test_runtime_arithmetic.py) | 通过 |
| O15 | §6.3 普通二元执行左、右、运算，左侧读失败跳过右侧，类型检查在两侧之后。 | `interpreter._evaluate_binary`、`interpreter._evaluate_infix` | [`test_phase_05_04_user_function_effects_follow_evaluation_order`](../tests/development/test_cli_runtime.py)、[`test_arguments_and_composite_items_execute_left_to_right`](../tests/development/test_cli_runtime.py) | 通过 |

### 数组

| 编号 | 规范位置与已复验子规则 | 源码 | 用例 | 基线结果 |
|---|---|---|---|---|
| A01 | §7.1 空数组、混合值及 null 均可构造，允许末尾逗号。 | `parser._comma_list`、`interpreter._evaluate_node` | [`test_empty_mixed_and_nested_containers`](../tests/development/test_runtime_composites.py)、[`test_nested_multiline_literals_and_optional_trailing_commas`](../tests/development/test_parser_composites.py) | 通过 |
| A02 | §7.1 嵌套下标顺序读写，共享引用可见。 | `interpreter._read_access`、`interpreter._capture_target` | [`test_nested_updates_are_visible_through_shared_aliases`](../tests/development/test_runtime_assignment.py) | 通过 |
| A03 | §7.1 负数或越界为 E_INDEX，Float/Boolean 为 E_TYPE。 | `values.check_array_index`、`interpreter._access_location` | [`test_array_index_rejects_wrong_types_and_positions`](../tests/development/test_runtime_composites.py)、[`test_bad_target_errors_precede_rhs_and_preserve_container`](../tests/development/test_runtime_assignment.py) | 通过 |
| A04 | §7.1、11.1 append 原地增项返 null，remove_at 返回旧项并左移，len 返回长度。 | `builtin_functions._append`、`builtin_functions._remove_at`、`builtin_functions._len` | [`test_phase_05_05_array_and_scalar_builtins_use_existing_contracts`](../tests/development/test_cli_runtime.py) | 通过 |
| A05 | §7.1 长度位置写入报 E_INDEX，并跳过 RHS。 | `interpreter._capture_target`、`values.check_array_index` | [`test_assignment_target_is_captured_before_rhs_and_rechecked`](../tests/development/test_cli_runtime.py) | 通过 |

### 记录

| 编号 | 规范位置与已复验子规则 | 源码 | 用例 | 基线结果 |
|---|---|---|---|---|
| R01 | §8.1 空记录、异构字段、嵌套和尾逗号合法。每次构造创建新对象。 | `parser._primary`、`interpreter._evaluate_node` | [`test_empty_mixed_and_nested_containers`](../tests/development/test_runtime_composites.py)、[`test_nested_multiline_literals_and_optional_trailing_commas`](../tests/development/test_parser_composites.py)、[`test_each_evaluation_creates_a_new_container`](../tests/development/test_runtime_composites.py) | 通过 |
| R02 | §8.1 现有字段原地更新，新值类型可变，共享引用可见。 | `interpreter._access_location`、`interpreter._capture_target` | [`test_nested_updates_are_visible_through_shared_aliases`](../tests/development/test_runtime_assignment.py)、[`test_phase_05_04_parameter_rebinding_and_object_sharing`](../tests/development/test_cli_runtime.py) | 通过 |
| R03 | §8.1 缺失字段读写均报 E_FIELD。 | `interpreter._access_location` | [`test_unknown_field_and_non_record_receiver`](../tests/development/test_runtime_composites.py)、[`test_bad_target_errors_precede_rhs_and_preserve_container`](../tests/development/test_runtime_assignment.py) | 通过 |
| R04 | §8.1、13.1 重复字段由静态检查拒绝，关键字字段由 Parser 拒绝。 | `static_checker._check_unique`、`parser._record_field` | [`test_duplicate_fields_are_checked_through_expression_subtrees`](../tests/development/test_static_checker.py)、[`test_rejects_empty_items_illegal_fields_and_argument_trailing_comma`](../tests/development/test_parser_composites.py) | 通过 |

### 控制流

| 编号 | 规范位置与已复验子规则 | 源码 | 用例 | 基线结果 |
|---|---|---|---|---|
| C01 | §9.1 分支依序执行首个匹配，可进入 otherwise。命中后其余条件不求值。 | `interpreter._execute_when` | [`test_phase_05_01_selects_first_match_with_nested_and_empty_blocks`](../tests/development/test_cli_runtime.py) | 通过 |
| C02 | §9.2 while 零次及多次，continue 后重查，嵌套循环独立。 | `interpreter._execute_while` | [`test_phase_05_02_while_rechecks_after_continue_in_current_scope`](../tests/development/test_cli_runtime.py)、[`test_phase_05_02_nested_transfers_reach_only_the_nearest_loop`](../tests/development/test_cli_runtime.py) | 通过 |
| C03 | §9.3 repeat 零次跳过，正整数固定次数，修改次数变量不影响循环。 | `interpreter._execute_repeat` | [`test_phase_05_02_repeat_fixes_count_and_continue_consumes_iteration`](../tests/development/test_cli_runtime.py) | 通过 |
| C04 | §9.3 负数报 E_RANGE，Float/Boolean 报 E_TYPE。 | `interpreter._execute_repeat` | [`test_phase_05_02_invalid_count_and_dead_jump_fail_at_correct_stage`](../tests/development/test_cli_runtime.py) | 通过 |
| C05 | §9.4 break、continue 只作用于最近循环，repeat 的 continue 消耗一轮。 | `interpreter._execute_iteration` | [`test_phase_05_02_nested_transfers_reach_only_the_nearest_loop`](../tests/development/test_cli_runtime.py)、[`test_phase_05_02_repeat_fixes_count_and_continue_consumes_iteration`](../tests/development/test_cli_runtime.py) | 通过 |
| C06 | §9.5、13.1 死分支、未调用函数和零次循环均静态检查跳转位置，无提前输出。 | `static_checker.check`、`main.main` | [`test_checks_zero_iterations_and_uncalled_functions`](../tests/development/test_static_checker.py)、[`test_phase_05_07_lex_parse_and_static_checks_finish_before_io`](../tests/development/test_cli_runtime.py) | 通过 |
| C07 | §9 when 和 while 的非 Boolean 条件报 E_TYPE。 | `interpreter._execute_when`、`interpreter._execute_while`、`values.require_boolean` | [`test_phase_05_01_checks_conditions_and_validates_whole_program`](../tests/development/test_cli_runtime.py)、[`test_phase_05_02_invalid_count_and_dead_jump_fail_at_correct_stage`](../tests/development/test_cli_runtime.py) | 通过 |

### 函数

| 编号 | 规范位置与已复验子规则 | 源码 | 用例 | 基线结果 |
|---|---|---|---|---|
| F01 | §10.2 允许先调用后定义，独立调用可丢弃返回值。 | `interpreter.run`、`interpreter._execute` | [`test_phase_05_03_forward_registration_and_separate_names`](../tests/development/test_cli_runtime.py)、[`test_phase_05_04_forward_return_and_direct_and_mutual_recursion`](../tests/development/test_cli_runtime.py) | 通过 |
| F02 | §10、10.2 直接递归与相互调用，局部环境互不干扰，超限报 E_RESOURCE。 | `interpreter._call_user`、`interpreter._evaluate` | [`test_phase_05_04_forward_return_and_direct_and_mutual_recursion`](../tests/development/test_cli_runtime.py)、[`test_phase_05_04_recursion_limit_and_function_error_are_diagnostics`](../tests/development/test_cli_runtime.py) | 通过 |
| F03 | §10.2–10.3 显式、裸及隐式返回，循环内 return 穿过循环并结束当前调用。 | `interpreter._execute`、`interpreter._call_user` | [`test_phase_05_04_forward_return_and_direct_and_mutual_recursion`](../tests/development/test_cli_runtime.py)、[`test_phase_05_04_returns_cross_nested_loops_and_stop_one_invocation`](../tests/development/test_cli_runtime.py) | 通过 |
| F04 | §10.2 形参重新绑定不传给调用者，复合对象成员修改可见。 | `interpreter._call_user`、`interpreter._capture_target` | [`test_phase_05_04_parameter_rebinding_and_object_sharing`](../tests/development/test_cli_runtime.py) | 通过 |
| F05 | §10、13.1 重复函数和形参为静态错误，嵌套定义为语法错误。 | `static_checker.check`、`parser._top_item` | [`test_duplicate_function_and_parameter_point_to_second_spelling`](../tests/development/test_static_checker.py)、[`test_rejects_function_definitions_inside_any_block`](../tests/development/test_parser_functions.py) | 通过 |
| F06 | §10.1 未知函数和过多/过少实参先于副作用失败。 | `interpreter._call` | [`test_phase_05_03_call_checks_names_and_arity_before_side_effects`](../tests/development/test_cli_runtime.py) | 通过 |

### 内置函数

| 编号 | 规范位置与已复验子规则 | 源码 | 用例 | 基线结果 |
|---|---|---|---|---|
| B01 | §11.1–11.2 print 标量原样输出和一个 LF，返回 null，数组和记录均报 E_TYPE。 | `builtin_functions._print`、`builtin_functions._format_scalar` | [`test_print_and_str_share_exact_scalar_formats`](../tests/development/test_cli_runtime.py)、[`test_builtins_reject_types_and_invalid_indices`](../tests/development/test_cli_runtime.py) | 通过 |
| B02 | §11.2 保留空行、首尾空格及末尾无 LF 输入，去掉 LF 或 CRLF。读前提示刷新。 | `builtin_functions._input` | [`test_phase_05_06_input_preserves_lines_and_only_fails_at_true_eof`](../tests/development/test_cli_runtime.py)、[`test_phase_05_06_input_flushes_prompt_before_reading`](../tests/development/test_cli_runtime.py) | 通过 |
| B03 | §11.2 EOF 保留已输出提示，stderr 报 E_INPUT。 | `builtin_functions._input`、`main.main` | [`test_phase_05_06_input_preserves_lines_and_only_fails_at_true_eof`](../tests/development/test_cli_runtime.py) | 通过 |
| B04 | §11.4 Unicode 码点计数、连续子串精确匹配、区分大小写、空子串匹配。 | `builtin_functions._len`、`builtin_functions._contains` | [`test_len_counts_unicode_codepoints_and_elements`](../tests/development/test_cli_runtime.py)、[`test_phase_05_05_contains_is_literal_case_sensitive_and_accepts_empty`](../tests/development/test_cli_runtime.py) | 通过 |
| B05 | §11.3 int 接受有符号 ASCII 文本和数值，Float 向零截断，非法文本与 Boolean 拒绝。 | `builtin_functions._int` | [`test_phase_05_06_conversion_values_and_type_dispatch`](../tests/development/test_cli_runtime.py)、[`test_phase_05_06_numeric_text_boundaries`](../tests/development/test_cli_runtime.py) | 通过 |
| B06 | §11.3 float 支持带符号小数/指数及数值，非法词形 E_CONVERT，非有限 E_RANGE。 | `builtin_functions._float`、`builtin_functions._float_from_text` | [`test_phase_05_06_conversion_values_and_type_dispatch`](../tests/development/test_cli_runtime.py)、[`test_phase_05_06_numeric_text_boundaries`](../tests/development/test_cli_runtime.py) | 通过 |
| B07 | §11.3 识别去 Unicode 空白后的 ASCII 数值文本，非字符串报 E_TYPE，is_int 不受宿主转换位数限制。 | `builtin_functions._is_int`、`builtin_functions._is_float` | [`test_phase_05_06_numeric_text_boundaries`](../tests/development/test_cli_runtime.py)、[`test_phase_05_06_conversion_values_and_type_dispatch`](../tests/development/test_cli_runtime.py)、[`test_phase_05_06_integer_parser_limit_only_affects_conversion`](../tests/development/test_cli_runtime.py) | 通过 |
| B08 | §11.3 中点取偶和二进制舍入，保留数值类型，拒绝负数、Float 或 Boolean 位数。 | `builtin_functions._round` | [`test_phase_05_06_round_preserves_type_and_uses_host_ties_to_even`](../tests/development/test_cli_runtime.py) | 通过 |
| B09 | §11.1–11.2 str 共享标量格式，拒绝数组和记录。 | `builtin_functions._str`、`builtin_functions._format_scalar` | [`test_print_and_str_share_exact_scalar_formats`](../tests/development/test_cli_runtime.py)、[`test_builtins_reject_types_and_invalid_indices`](../tests/development/test_cli_runtime.py) | 通过 |

### 错误分层

| 编号 | 规范位置与已复验子规则 | 源码 | 用例 | 基线结果 |
|---|---|---|---|---|
| E01 | §13.2 后续语法错误先于脚本输出，进程非零退出。 | `main.main`、`parser._expected` | [`test_phase_05_07_lex_parse_and_static_checks_finish_before_io`](../tests/development/test_cli_runtime.py) | 通过 |
| E02 | §13.2 动态错误保留先前输出和提示，诊断位于 stderr，进程非零退出。 | `main.main`、`errors.format_diagnostic` | [`test_runtime_error_keeps_prior_output_and_location`](../tests/development/test_cli_runtime.py)、[`test_phase_05_07_runtime_error_keeps_input_prompt_and_prior_output`](../tests/development/test_cli_runtime.py) | 通过 |
| E03 | §13.1 内置名不得用于声明、普通名称赋值、函数及形参，字段名可用。 | `static_checker._check_binding`、`static_checker.check` | [`test_reserved_builtin_names_in_all_binding_positions`](../tests/development/test_static_checker.py)、[`test_allows_builtin_field_name_and_separate_function_namespace`](../tests/development/test_static_checker.py)、[`test_phase_05_07_lex_parse_and_static_checks_finish_before_io`](../tests/development/test_cli_runtime.py) | 通过 |

## 内置函数逐项复核

| 名称 | 元数 | 正常与边界 | 非法调用及效果 |
|---|---:|---|---|
| print | 1 | B01、D02 的标量和返回 null | 拒绝复合值。缓冲 stdout 出错见 D-06-01。 |
| input | 1 | B02 的刷新顺序与保留输入字符 | B03 的 EOF 及 `test_phase_05_06_host_input_failure_and_flush_failure_are_distinct`。 |
| len | 1 | B04、A04 的码点与数组长度 | 拒绝 null、记录，见 A04 配套 `test_phase_05_05_invalid_types_and_indices`。 |
| append | 2 | A04 的原地增长、共享、null | 拒绝非 Array，见该错误用例。 |
| remove_at | 2 | A04 的原地左移、返回旧值 | 拒绝错误接收者、下标类型及范围，见该错误用例。 |
| int | 1 | B05 的整数、Float 截断和十进制文本 | 非法文本、类型及转换位数越界，见 B05、B07。 |
| float | 1 | B06 的三类输入、符号、指数和下溢 | 非法文本、类型及非有限结果，见 B06。 |
| str | 1 | B09 的各标量格式 | 拒绝数组及记录，见 B09。 |
| is_int | 1 | B07 的去空白、文本形式与超长文本 | 非字符串 E_TYPE，见 B07。 |
| is_float | 1 | B07 的共享词形与有限性 | 非法文本返回 false，非字符串 E_TYPE。 |
| round | 2 | B08 的中点取偶和类型 | 负位数、Boolean、Float 位数、非数值参数。 |

全部固定元数通过不足及过多参数测试，错误元数不会执行副作用实参。签名和处理表一致，静态检查沿用同一签名表。[测试源码](../tests/development/test_cli_runtime.py)

## 基线差异、缺口与责任

| 标识 | 状态 | 影响、实际证据与责任卡 |
|---|---|---|
| D-06-01 | 基线失败，06-04 已修复 | §11.2、§13.2。WSL2 运行 `python3 -B main.py examples/phase_04_basics.wyj > /dev/full`，脚本输出在 Python 最终刷新时失败，stderr 为宿主异常，退出 120。预期在 WYJ 调用位置给出项目既有 `E_OUTPUT` 并停止。06-03 建立稳定复现断言，06-04 修复。 |
| G-06-01 | 已验证，06-02 | 补实际 `examples/hello.wyj`，复跑基础算术、共享、控制流、递归、学生示例，并独立检查数值、内置和副作用的组合。 |
| G-06-02 | 已验证，输出缺陷经 06-04 修复 | 以精确诊断逐个复验源、词法、语法、静态及运行类别，覆盖 EOF、浮点正零、动态死分支、受控宿主资源边界及输出设备失败。 |
| G-06-03 | 已通过，06-06 | 无先前缓存的本地干净 Git 检出复验。 |

[输出失败基线实测](../agent_logs/interpreter/phase_06/evidence/06-01_attempt01_output_probe.txt) · [06-01 摘要及结构核对](../agent_logs/interpreter/phase_06/task_06-01.md)

## 正常程序与组合边界复验

| 规则 | CLI 用例 | 结果 |
|---|---|---|
| L01–L03、L05–L08、L10、R01、R02、E03 | `test_phase_06_02_source_bytes_and_logical_lines` | LF 与单 BOM/CRLF 的两次运行均通过。跨三类括号、前导零、指数、区分大小写及字符串转义输出一致。 |
| D01–D03、O01–O05、O08–O09、O13–O14 | `test_phase_06_02_numeric_types_and_explicit_tolerance` | 41 位整数输出精确，大整数比较未损失精度，验证了负零、下溢、浮点容差和逻辑优先级。 |
| V07、O10、O15、A01、A02、R01、F01、F06 | `test_phase_06_02_compound_evaluation_and_assignment_order` | 目标下标先于实参，RHS 重绑定后原数组为 9、新数组为 5，数组/记录构造依序执行，短路跳过调用。 |
| D04、C01、C03、F02–F04、A04 | `test_phase_06_02_recursive_control_flow_with_shared_record` | 前向递归调用跨分支和循环返回，复合参数传递共享状态，记录自引用按身份比较。 |
| A04、B01、B02、B04–B09 | `test_phase_06_02_builtin_pipeline_preserves_input_and_types` | 十二个内置经一次真实程序组合调用，确认提示、末尾无 LF 输入、保留空格、转换、舍入、复合更新与标量输出。 |

测试所用 stdout 为独立推导的精确字节。另逐个运行 hello、算术及复合数据示例、递归示例和 §14 学生示例，四个进程均退出 0，stderr 均为空。[专项输出](../agent_logs/interpreter/phase_06/evidence/06-02_attempt01_cli.txt) · [四个示例实际输出](../agent_logs/interpreter/phase_06/evidence/06-02_attempt01_examples.txt)

## 异常程序与诊断复验

| 规则 | 独立 CLI 检查 | 结果 |
|---|---|---|
| §2.1、E01 | 非法 UTF-8、NUL、孤立 CR | 退出 1，精确 E_SOURCE 文件及位置，前置 print 零输出。 |
| L04、L07、L09、E01 | 缺指数数字、非有限字面量、非法转义、分号、括号错配、缺 end 的 EOF、独立 .5/5.、逻辑行截断 | 退出 1，按词法或语法类别在实际位置报错，stdout 为空。 |
| C06、F05、R04、E03 | 死分支 break、未调用函数 continue、顶层 return、重复字段/参数、保留名 | 精确 E_STATIC，stdout 为空。 |
| V02、F06、O07、O11、O14、A03、R03、B03、B05、E02 | 名称、元数、类型、越界、未知字段、正浮点零、转换、范围、输入 EOF | 退出 1，错误位置与原因吻合，stdout 精确保留已有输出和提示，后续语句未执行。 |
| O10、§13.1 | 死分支或未调用函数里的动态错误 | 退出 0，stdout 只有 start 和 done，stderr 为空。 |
| §10.2、§13.2 | 无限源码递归受宿主栈限制，以及 2,048 层括号的受控解析失败 | 退出 1，E_RESOURCE，诊断位置有效。解析失败先于输出，运行递归失败保留先前输出。 |
| D-06-01 | 让真实 CLI 的 stdout 指向 WSL2 /dev/full，第一条 print 后故意安排第二条动态错误 | 基线退出 120，先错误执行第二条语句并报告 E_NAME，退出刷新再泄露宿主 OSError。应于首条 print 报 E_OUTPUT 并停止。移交 06-04。 |

[异常专项实测](../agent_logs/interpreter/phase_06/evidence/06-03_attempt01_cli.txt) · [含已登记失败的完整回归](../agent_logs/interpreter/phase_06/evidence/06-03_attempt01_regression.txt)

## 修复及跨模块复验

D-06-01 由 `main.py` 的真实进程入口启用 stdout 行缓冲，`print` 的 LF 在当前调用内刷新，读前提示继续显式刷新。原有输出错误映射在调用处产生 `E_OUTPUT`。终止脚本后丢弃失败进程 stdout 的待刷新缓冲，避免 Python 关闭时再次报宿主异常。

同一测试在基线退出 120，修复后仅报告首条调用的 `E_OUTPUT` 并退出 1。原有基础示例重定向至 /dev/full 时，实测 `examples/phase_04_basics.wyj:10:1: RuntimeError [E_OUTPUT]: cannot write to stdout`。四个正例全部通过，正例及错误专项 12 项、完整回归 216 项均通过，0 失败、0 跳过。[修复前复现](../agent_logs/interpreter/phase_06/evidence/06-04_attempt01_reproduce.txt) · [专项复测](../agent_logs/interpreter/phase_06/evidence/06-04_attempt02_cli.txt) · [实际输出错误复测](../agent_logs/interpreter/phase_06/evidence/06-04_attempt03_output_probe.txt) · [完整回归](../agent_logs/interpreter/phase_06/evidence/06-04_attempt02_regression.txt)

## 最终验收

在 WSL2 Ubuntu 24.04.1 LTS、Python 3.12.3 中，以本地 `git clone --no-local --single-branch` 检出候选 `5930ca55d0051b797793f84976a6c1bce6d7d991`。检出时工作区干净，无 Python 字节码、构建缓存、忽略的提示词目录或原始会话副本。交付卡仅修改文档及真实证据，解释器、规范、示例和开发测试均与候选一致。

| 验收范围 | 实测结果 |
|---|---|
| §16.2 的 70 个编号 | 全部有实际源码及测试对应，复合规则按上表核对，正浮点零由 06-03 补验。 |
| §11 的 12 个内置 | 全部经正常、边界及非法调用验证，固定元数用例均通过。 |
| 干净检出与当前工作区完整回归 | 两处各运行 216 项，216 项通过、0 失败、0 跳过。 |
| 规范示例 | 从 LANGUAGE.md 提取 32 段可执行原文，其中 30 段合法、2 段预期失败。另执行 §12.2 的 7 组正反例，共 14 个 CLI 程序，全部符合预期。 |
| 仓库示例 | hello、基础示例、递归复合示例及学生示例共 4 个，stderr 为空，退出 0。 |
| D-06-01 | 输出设备失败的回归用例通过，原始失败与定位证据保留。 |

受控资源测试覆盖实际解析栈、递归调用栈和整数文本转换上限。内存错误在模块级通过故障注入验证，耗尽系统物理内存未作实测。保留 Python 3.12 默认的 4300 位十进制转换上限，深层语法与调用受宿主栈限制。当前开发验证范围内无已知未解决的必需功能问题。阶段六正式人工验收由用户确认。

[干净检出、原文与示例实测](../agent_logs/interpreter/phase_06/evidence/06-06_attempt01_clean_checkout.txt) · [工作区完整回归](../agent_logs/interpreter/phase_06/evidence/06-06_attempt01_regression.txt) · [36 卡及交付核对](../agent_logs/interpreter/phase_06/evidence/06-06_attempt01_delivery.txt)
