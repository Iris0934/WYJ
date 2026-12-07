# WYJ 解释器实现说明

WYJ v1.0 按 [LANGUAGE.md](../LANGUAGE.md) 修订版 1.2 执行。运行环境与命令见 [README](../README.md)，实测结果见 [规范一致性报告](CONFORMANCE.md)。

## 执行入口和模块依赖

```text
main.main
  -> source.read_source -> normalize_source -> SourceText
  -> Lexer.tokenize -> 带 SourceSpan 的 Token 序列
  -> Parser.parse -> Program AST
  -> StaticChecker.check -> 结构符合规范的 Program
  -> Interpreter.run -> 全局环境和顶层函数表 -> AST 解释执行
```

CLI 负责文件、执行生命周期、标准流和退出状态。Lexer 依赖源码、Token 和位置，Parser 依赖 Token、AST 和诊断。AST 保存结构和位置，无运行环境。StaticChecker 读取 AST 和内置签名，Interpreter 使用 AST、环境、值模型、内置签名和处理表。源位置和诊断供各层共享，解释器包可独立于 CLI 导入。[模块接口](MODULE_INTERFACES.md)

| 模块 | 关键结构或函数 | 实现要点 |
|---|---|---|
| `source.py`、`source_positions.py` | `normalize_source`、`SourcePosition`、`SourceSpan` | 严格 UTF-8 解码，去掉恰好一个开头 BOM，CRLF 归一化，拒绝 NUL 与孤立 CR。位置按规范化文本的 Unicode 码点计数，行列从 1 起。 |
| `lexer.py`、`tokens.py` | `Lexer.tokenize`、`_track_brackets`、`_scan_number` | 括号栈决定物理换行是否产生 NEWLINE。末尾按需补换行，EOF 仍指向源码实际末尾。只有点后紧跟 ASCII 数字才并入浮点数。 |
| `parser.py`、`ast_nodes.py` | `Parser._program`、`_left_associative`、`_comparison`、`AssignmentTarget` | 每层生产相应 AST，紧绑定层先形成子树，同层二元由左向右折叠。比较只出现一次。独立左值节点固定从变量名起始，数组和记录保留初始化顺序。 |
| `static_checker.py` | `StaticChecker.check` | 显式栈携带所在函数和循环深度。预检全程序中的静态结构，包括未执行分支及未调用函数中的重复字段、保留名和非法跳转。 |
| `environment.py`、`values.py` | `Environment.resolve`、`is_number`、`check_array_index` | 先定位当前作用域已有绑定，再查全局父级。Boolean 用精确类型与 Integer 分离，数组下标需要非负且在当前范围内。 |
| `interpreter.py` | `Interpreter.run`、`_execute`、`_evaluate_infix`、`_capture_target`、`_call` | 按 AST 解释执行，使用原对象保持复合值共享。分支、循环沿用当前环境。赋值捕获目标后才执行 RHS，数组写前重查原下标。 |
| `builtin_signatures.py`、`builtin_functions.py` | `BUILTIN_ARITIES`、`BUILTIN_FUNCTIONS`、`_format_scalar`、`_input` | 静态保留名和运行元数共用一张签名表。处理函数只消费已求值实参，检查类型和范围并执行对应操作。 |
| `errors.py`、`main.py` | `WyjError`、`format_diagnostic`、`main` | 用户错误统一含类别、代码、原因和可用的源位置。stderr 与脚本 stdout 分离，正常返回 0，用户错误返回 1。 |

## 从源代码到输出

以 `examples/phase_05_students.wyj` 为例，`Parser._top_item` 将 `calculate_average` 构造成顶层 FunctionDef，`Parser._statement` 为函数体生成声明、循环和返回节点。静态检查先遍历整个 Program。随后 `Interpreter.run` 注册函数，再执行顶层 `let name := input(...)`。`_call` 查签名后求实参，`_input` 将提示写入 stdout 并刷新，然后读取一行。记录字段依序初始化。调用 `calculate_average(student.scores)` 时，`_call_user` 将数组引用绑定到独立局部环境，`_execute_while` 每轮重查条件，`_arithmetic` 将普通除法结果保留为 Float。返回信号由本次调用接住，后续 `_execute_when` 选择首个匹配评价，`_print` 输出标量文本与 LF。[学生程序](../examples/phase_05_students.wyj)

## 控制流、状态与失败边界

- 一次运行只持有自己的全局环境及函数表。函数先查名称、检查元数、依序求实参，再以全局为父创建局部环境。形参可重绑定。数组和记录共享对象，修改内部元素或字段可从其他引用观察。
- 二元运算通常先求左侧再求右侧。`_evaluate_infix` 对逻辑运算判断短路，复合访问按后缀顺序推进。循环边界接收 break 和 continue，只有本次函数调用边界接收 return。
- 前端及静态错误发生在脚本 I/O 之前。动态错误保留已经执行的副作用与输出。CLI 行缓冲让 print 的 LF 在当次调用内暴露输出错误，input 提示由内置函数主动刷新。整数文本限制、解析深度、递归深度等受宿主约束。

## 核心源码规模与阅读入口

`main.py` 与 `interpreter/*.py` 共 15 个文件，2011 个物理行、1659 个非空行。用 Python AST 识别文档字符串、用 tokenize 识别独立注释行，去掉二者后为 1427 个非空行，统计保留含行尾注释的代码行。排除测试、示例及文档。[行数与依赖实查](../agent_logs/interpreter/phase_06/evidence/06-05_attempt01_review.txt)

现场验收可从 `Lexer.tokenize` 中的逻辑行、`Parser._left_associative` 中的左折叠、`Interpreter._capture_target` 中的原位置写回及 `Interpreter._call` 中的调用顺序入手。四处均保留中文设计说明。

## 现场验收问答

1. **Lexer 为什么要维护括号栈？** `Lexer._track_brackets` 检查最近开始符号的配对类型。`tokenize` 根据栈是否为空决定是否产生逻辑行 Token。这样嵌套数组、记录和圆括号内可以跨行。
2. **`007`、`1e3` 和 `5.foo` 如何分词？** `Lexer._scan_number` 按十进制读 007，完整消费指数得到 Float。点后为字母时保留点号；Parser 接受字段访问，运行层再检查容器类型。
3. **为什么 `10-3-2` 得到 5？** `Parser._left_associative` 每次把累积结果作为下一节点的左子树。`Interpreter._evaluate_binary` 用显式栈依次计算长左结合链。
4. **为什么保留重复字段和参数？** `RecordLiteral.fields` 和 `FunctionDef.parameters` 按源码顺序存列表。 `StaticChecker.check` 能定位重复项。合法字段也能按源码顺序初始化。
5. **为什么 `false and missing` 合法，死分支里的非法 break 却会报错？** 静态检查涵盖全部语句的结构。名称解析发生在求值期，`_evaluate_infix` 短路后跳过右侧。
6. **循环内的声明为何在循环后可见？** `Interpreter._execute_block` 传递同一个 Environment，`Environment.define` 写当前环境。循环只改变执行顺序。
7. **函数能看到调用者局部变量吗？** `_call` 在调用者环境求实参，`_call_user` 创建以全局为父的新局部环境。函数体查找范围为本次调用局部和全局。
8. **RHS 改变数组变量后赋值写到哪里？** `_capture_target` 先保存原对象和已求出的下标，执行 RHS 后复查原下标，成功才写回原数组。
9. **return 如何穿过嵌套循环？** `_execute_iteration` 只接收当前循环的 break 和 continue。 `_ReturnFromCall` 携带值穿过循环层，由当前 `_call_user` 接收。
10. **为什么不会把 true 当成整数，且提示能先于输入显示？** `values.is_number` 精确比较宿主类型。 `builtin_functions._input` 先写提示并刷新，再读取一行。两处分别对应 §4.2 与 §11.2。
