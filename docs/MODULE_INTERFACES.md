# WYJ 解释器模块接口

本页是阶段 01 的实现契约，列出的模块与签名按责任卡引入。接口调整应同步调用点、验证及文档。语言行为遵循 [LANGUAGE.md](../LANGUAGE.md)。

## 源文本、Token 与诊断

| 归属 | 计划签名或数据 | 契约 |
|---|---|---|
| `source.py`（02-01） | `SourceText(filename: str, text: str)`、`read_source(path: Path) -> SourceText`、`normalize_source(data: bytes, filename: str) -> SourceText` | 读取字节并严格 UTF-8 解码；忽略一个开头 BOM，将 CRLF 统一为 LF，并检查孤立 CR 与 NUL。文件读取、解码和整份源文本约束失败由源文件错误报告。直接注入字节可独立验证规范化。 |
| `source_positions.py`（02-01） | `SourcePosition(offset: int, line: int, column: int)`、`SourceSpan(filename: str, start: SourcePosition, end: SourcePosition)` | 位置在规范化文本上计量，偏移从 0 开始，行列从 1 开始；列按 Unicode 码点计数，Tab 占一列，范围为左闭右开。两个位置相等可表达 EOF 或补入的 NEWLINE。合成 Token 不推动源码游标。 |
| `tokens.py`（02-01） | `TokenKind`、`Token(kind: TokenKind, lexeme: str, value: int \| float \| str \| None, span: SourceSpan)` | `lexeme` 为规范化源码中的原始片段。整数、浮点、字符串和标识符携带已处理的值；关键字与符号由 kind 表达。Boolean、Null 字面量由 AST 层根据各自 TokenKind 构造。 |
| `lexer.py`（02） | `Lexer(source: SourceText)`、`tokenize() -> list[Token]` | 接收已规范化文本，从头扫描到 EOF，按 §3 处理位置、逻辑行、括号和数值。不负责文件 I/O；括号错误以语法类诊断报告。 |
| `errors.py`（02-01 起） | `WyjError(code: ErrorCode, message: str, span: SourceSpan \| None = None)`、`format_diagnostic(error: WyjError) -> str` | 用户错误共用携带类别、信息及位置的异常，支持无 Token 位置的 CLI 错误。诊断格式采用 §13.2 的文件、行列、类别、代码、原因；位置无法取得时只省去无法定位的部分。格式化无 I/O，由 CLI 写入 stderr。 |

计划采用 §13.2 的映射。源文件、词法、语法和静态错误分别使用 `E_SOURCE`、`E_LEX`、`E_SYNTAX`、`E_STATIC`。运行错误使用 `E_NAME`、`E_ARITY`、`E_TYPE`、`E_INDEX`、`E_FIELD`、`E_ZERO`、`E_CONVERT`、`E_RANGE`、`E_INPUT`、`E_RESOURCE`。只在已知的数值、输入、资源等边界转换对应的宿主异常。解释器内部缺陷应保留可定位信息。

位置模块供源读取、诊断、Token 和 AST 使用。错误模块仅依赖位置模块，源文件读取可据此生成源文件诊断。

## AST 与静态检查

| 归属 | 计划签名或数据 | 契约 |
|---|---|---|
| `ast_nodes.py`（03-01） | `Program(items: list[FunctionDef \| Stmt], *, span: SourceSpan)`、`Expr`、`Stmt` | 核心节点及诊断相关的子结构保存源区间。表达式承载字面量、变量、运算、调用、构造、下标和字段访问。语句承载声明、赋值、直接调用、分支、循环与跳转。函数定义仅存在于顶层项。 |
| `ast_nodes.py`（03） | `AssignmentTarget(name: Name, suffixes: list[IndexAccess \| FieldAccess], *, span: SourceSpan)`、`RecordField(name: Name, value: Expr, *, span: SourceSpan)` | 赋值目标仅从名称起始，后接零个或多个访问后缀。名称节点同时保留文本与准确区间。Record 字面量保存有序字段列表，允许静态检查定位重复项，运行时按该顺序求值。 |
| `parser.py`（03） | `Parser(tokens: Sequence[Token])`、`parse() -> Program`、`parse_expression() -> Expr` | 程序入口按逻辑行递归下降，完整消费唯一的末尾 EOF。表达式入口供开发检查，要求单个表达式逻辑行并消费 EOF。语法错误报告 E_SYNTAX，宿主递归超限报告 E_RESOURCE。 |
| `static_checker.py`（03-07） | `StaticChecker().check(program: Program) -> None` | 在执行前遍历完整 AST，检查顶层与函数的独立循环上下文、重复函数/形参/字段和保留名称绑定。非法结构报告 E_STATIC。未知名称、参数数量和表达式的值在运行时判定。 |

AST 的 `span` 为关键字参数。Program 与 Block 保留源码顺序的顶层项和语句。

| §12 产生式 | AST 映射 |
|---|---|
| program、top_item、block | Program、FunctionDef 或 Stmt、Block |
| primary、expression、postfix | Literal、Name、Group、Unary、Binary、Call、ArrayLiteral、RecordLiteral、Access |
| fields、access_suffix、target | 有序 RecordField、IndexAccess 或 FieldAccess、AssignmentTarget |
| declaration、assignment、call_statement | Declaration、Assignment、CallStatement |
| when_stmt、while_stmt、repeat_stmt | When 内的有序 ConditionalBranch 与可选 Block、While、Repeat |
| function_def、return_stmt、break_stmt、continue_stmt | FunctionDef 与有序 Name 参数、Return、Break、Continue |

## 运行时与 CLI

| 归属 | 计划签名或数据 | 契约 |
|---|---|---|
| `environment.py`（04-02） | `Environment(parent: Environment \| None = None)`、`define(name: str, value: Value) -> None`、`lookup(name: str, span: SourceSpan) -> Value`、`resolve(name: str, span: SourceSpan) -> Environment` | define 只绑定当前环境，resolve 返回已有绑定所属环境，lookup 读取该环境的值。未绑定名称报 `E_NAME`。函数局部父环境直接指向全局，对复合值保留对象引用。 |
| `interpreter.py`（04、05） | `Interpreter(*, stdin: TextIO, stdout: TextIO)`、`run(program: Program) -> None` | 输入为已通过静态检查的 Program；每次 run 建立独立全局环境和函数表，阶段 05 在顺序执行顶层语句前注册全部用户函数。运行错误向 CLI 传播。 |
| `interpreter.py`（04、05） | `_evaluate(expr: Expr, env: Environment) -> Value`、`_execute(stmt: Stmt, env: Environment) -> None`、`_capture_target(target: AssignmentTarget, env: Environment) -> CapturedTarget` | 捕获变量所在环境和名称，或容器对象与索引/字段。完成目标检查后才求 RHS，写回已保存目标，数组索引再检查；避免重复求值或因 rebind 写到新对象。循环和函数只消费属于自己的控制转移。 |
| `interpreter.py`（04、05） | `_call(name: str, arguments: Sequence[Expr], env: Environment, span: SourceSpan) -> Value` | 统一内置及用户函数的查名和元数检查，在调用者环境从左到右求实参。用户函数建立以全局为父的新局部环境；内置函数在收到值后检查类型。 |
| `builtin_signatures.py`（03-07）、`builtin_functions.py`（04、05） | `BUILTIN_ARITIES: Mapping[str, int]`、`BuiltinFunction = Callable[[Sequence[Value], TextIO, TextIO, SourceSpan], Value]` | 内置名称与元数仅定义在签名模块；StaticChecker 读取成员资格，运行时从该表检查元数并分派处理函数。处理函数接收已求值参数、输入流、输出流和调用位置。04-07 启用 print、str、len、append、remove_at，05 核对十二个处理函数与签名一致。 |
| `main.py`（04-07、05-07） | `main(argv: Sequence[str] \| None = None, *, stdin: TextIO \| None = None, stdout: TextIO \| None = None, stderr: TextIO \| None = None) -> int` | 接收一个路径，直接读取文件内容，扩展名不参与校验。依次执行 Lexer、Parser、静态检查和运行，默认使用进程标准流。阶段 04 验证基础子集，阶段 05 提供完整入口。正常退出 0，用户错误输出诊断并非零退出。静态错误路径不上送运行层。[扩展名决定](SPEC_REVIEW.md) |

`Value` 作为运行层的类型定义与判断集中在 `values.py`。它覆盖规范的七类值，标量以宿主同类值表示，数组和记录分别以 list、dict 承载可变共享对象。类型判断显式区分 Boolean 与 Integer，复合值按身份比较。`CapturedTarget` 由运行层内部定义，不存入 AST。CLI 与运行时的 I/O 契约按 §11.2 保护保留空格、输出 LF 和输入提示先刷新的行为。测试可用独立文本流或调用 CLI 子进程。

阶段 04 已接通上述接口的基础部分。`CapturedTarget` 是保存已检查位置的写入函数。数组的重查、读取和 `remove_at` 共用 `check_array_index`。内置处理函数由 `BUILTIN_FUNCTIONS` 提供，名称元数来自 `BUILTIN_ARITIES`。阶段 04 在静态检查后、实际执行前报告脚本中的用户函数定义，执行到控制流或未接通的内置函数时报 `E_UNSUPPORTED`。基础 `print` 写输出流失败时报 `E_OUTPUT`。Python 的整数十进制文本转换上限保留，输出转换超限报 `E_RESOURCE`。输入提示及读取语义由 05-06 接通。

## 依赖方向

- CLI 调用源读取、Lexer、Parser、StaticChecker、Runtime，并统一显示诊断。包入口不从 CLI 导入。
- 源读取依赖位置及错误；Lexer 依赖源文本、Token 与错误；Parser 依赖 Token、AST 与错误。Token、AST 与错误依赖位置，AST 不依赖 Parser 或 Runtime。
- StaticChecker 依赖 AST、错误与内置签名。内置签名是纯元数据，不依赖运行实现或静态检查。
- Runtime 依赖 AST、Environment、值模型、错误、内置签名和处理函数。Environment、值模型与内置处理函数均不反向依赖 Runtime。内置处理函数通过参数获取 I/O。
- 用 `tests/development/` 下的 unittest 分别验证模块契约和 CLI 行为，见[开发测试说明](../tests/development/README.md)。

阶段 02 的入口接口为 `read_source(path)`、`normalize_source(data, filename)` 和 `Lexer(source).tokenize()`，下一消费者是 Parser。
