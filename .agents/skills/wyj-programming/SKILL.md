---
name: wyj-programming
description: 编写、阅读、调试和测试 WYJ v1.0 的 .wyj 脚本与命令行应用。Use when asked to create, modify, explain, or run WYJ programs using its existing interpreter, not when implementing the interpreter itself.
---

# WYJ 编程 Skill

面向 Coding Agent。语言版本 WYJ v1.0，参考规范修订版 1.2。本 Skill 指导使用现有解释器开发应用，不授权修改语言规范或解释器。用户的具体业务需求优先决定程序功能；语言行为以仓库 `LANGUAGE.md` 为准。

## 1. 工作入口与资料选择

从 WYJ 仓库根目录执行：

```bash
python3 main.py path/to/program.wyj
```

推荐项目目标环境 WSL2 Ubuntu 24.04.1 LTS / Python 3.12.3，以实际 README 和环境检查为准。新建 UTF-8 `.wyj` 源文件。仅使用规范已有能力。优先使用本 Skill 的速查规则；遇到复杂语义或不确定情况，按下表查阅仓库根目录 `LANGUAGE.md` 的对应章节，不必每次阅读全部解释器源码或历史记录。

| 问题 | 查阅 |
|---|---|
| 源文件、字面量、关键字 | §2–3 |
| 类型、绑定、作用域、赋值 | §4–5 |
| 运算、短路、精度 | §6 |
| 数组、记录 | §7–8 |
| 控制流、函数 | §9–10 |
| 内置函数、I/O、转换 | §11 |
| 形式文法、静态约束、诊断 | §12–13 |
| 综合示例、边界、验收 | §14–16 |

可选教学资料：`docs/PROGRAMMING_GUIDE.md`，`examples/guide/` 中的示例。如果 Skill 单独分发且无解释器或规范，明确说明无法实测或核对完整规则；不要声称已运行成功。

## 2. 生成语法：直接使用这些模板

```wyj
# 注释
let x := 10
x := x + 1
let message := "结果：" + str(x)
print(message)

when x > 10 do
    print("greater")
otherwise when x == 10 do
    print("equal")
otherwise
    print("smaller")
end

let i := 0
while i < 3 do
    print(i)
    i := i + 1
end

repeat 2 times do
    print("Hi")
end

fn double(value) do
    return value * 2
end
print(double(4))

let tasks := []
append(tasks, record {title: "Read", done: false, priority: 2})
tasks[0].done := true
print(tasks[0].title)
```

此模板是合法语法的组合，预期逐行输出 `结果：11`、`greater`、`0`、`1`、`2`、`Hi`、`Hi`、`8`、`Read`；需实际运行确认。

### 源文本与文法约束

- 一逻辑行一语句；不能用 `;`。只有未闭合 `()`、`[]`、记录 `{}` 内可以跨行。`do`、`otherwise`、`end` 后必须结束逻辑行；`otherwise when` 在同一逻辑行。缩进非语义，建议四空格。
- ASCII 标识符：首字符字母或 `_`，后续可含数字；区分大小写。保留字：`let record true false null when otherwise do end while repeat times break continue fn return and or not`。
- 注释 `#`；`//` 为整除。字符串双引号，支持 `\n`、`\r`、`\t`、`\"`、`\\`，不支持单引号、插值、物理换行或 `\u` 转义；Unicode 直接写入。源文件 UTF-8、LF/CRLF、可无末尾换行；无孤立 CR 或 NUL。
- 十进制整数允许前导零；Float 用 `0.5`、`5.0`、`1e3`、`2.5E-4`，禁止 `.5`、`5.`、十六进制、数字下划线、不完整指数和非有限字面量。一元负号合法，一元正号不合法。
- 数组/记录字面量可空、可带末尾逗号；实参/形参列表不可带末尾逗号。
- 独立语句仅允许声明、赋值、直接函数调用、分支、循环、合法跳转；不允许普通表达式语句。赋值不是表达式。

## 3. 数据、运算、作用域速查

### 类型与运算

七类值：Integer、Float、String、Boolean、Null、Array、Record。变量动态类型，布尔不是整数；无函数值，无通用隐式转换。Integer 不回绕但受宿主资源限制；Float 必须有限，允许舍入误差与下溢。数组/记录可变、共享引用；标量不可变。

优先级由高到低：基础表达式/调用/访问，`-`（一元），`* / // %`，`+ -`，`== != < <= > >=`，`not`，`and`，`or`。同层二元左结合，比较不能链式。

| 运算 | 契约 |
|---|---|
| `+ - *` | 数值，含 Float 则结果 Float；仅 `+` 另支持两个 String |
| `/` | 数值，始终 Float |
| `// %` | 仅 Integer；向下取整，余数为零或同除数符号 |
| `< <= > >=` | 仅数值，不含 Boolean |
| `== !=` | 所有值；数值跨类型按数值比较，数组/记录按身份，其余异类型不等 |
| `not and or` | 仅实际求值的 Boolean；`and`/`or` 短路 |

零除数（含 `-0.0`）、非有限运算结果报错。`5 == 5.0` 为 true，`true == 1` 为 false。不要把大整数提前强转浮点数比较。近似浮点检查使用显式容差，例如 `diff > -0.000001 and diff < 0.000001`。

### 变量与对象

- `let` 在当前作用域创建或重新绑定；先求初始化值。`:=` 只修改已有绑定或合法数组元素/记录字段。
- 数组下标必须 Integer 且 `0 <= i < len(a)`；负数、Float、Boolean 均非法。赋值不能扩容。`append` 原地追加，`remove_at` 原地删除并返回旧元素，后续左移。
- 记录用 `record {field: value}`；字段是非关键字标识符、不可重复。字段集合固定，不允许动态新增/删除。字段可使用内置函数名；访问用点号。
- 共享对象赋值或传参不复制；修改内部成员对其他引用可见；重新绑定仅改变当前变量。复合对象用 `==` 比较身份，如需内容比较自行逐项实现。
- 函数和变量名称独立，12 个内置名禁止用于变量绑定、形参、用户函数名。块不创建作用域；局部函数环境的父级是全局，不是调用者。

### 控制流、调用与执行顺序

- `when`/`while` 条件必须 Boolean。分支只执行首个匹配项；`otherwise` 无 `do`。`repeat n times do` 的 n 进入时求值一次，为非负 Integer，无自动计数器。`break`/`continue` 作用于最近的当前函数内循环；`return` 结束当前调用。
- `fn name(args) do` 只能在顶层定义；全部函数执行前注册。无默认参数、可变参数、重载或闭包。`return` 无表达式或执行到末尾返回 `null`。递归需有终止条件，宿主深度有限。
- 调用只允许 `name(...)`；可访问 `make()[0]`、`make().field`，不可 `r.method()`、`f()()`、`(f)(1)`。独立调用语句必须为直接调用。
- 函数名与实参数量先检查，再从左到右求实参；普通二元、数组元素、记录字段值也从左到右求值。普通二元先求两侧再检查运算类型（左侧求值自身出错则停止）。短路例外。
- 赋值目标从变量名开始，先捕获并检查左侧目标，再求右值，最后写回原目标；下标只求值一次，右值使数组缩短时写回前复查。`f()[0] := 1`、`(x) := 1` 非法。
- 静态错误（含死分支或未调用函数中的非法跳转、重复定义/形参/字段、保留名称）在任何脚本输出前拒绝；动态错误仅实际执行时检查，之前的输出和副作用不回滚。

## 4. 仅有以下 12 个内置函数

| 签名 | 行为和返回值 |
|---|---|
| `print(value)` | 标量输出及 LF，返回 null；禁止直接输出数组/记录 |
| `input(prompt)` | String 提示，无 LF，刷新后读一行；返回 String，EOF 报错 |
| `len(value)` | Array 元素数或 String Unicode 码点数，返回 Integer |
| `append(array, value)` | 原地追加，返回 null |
| `remove_at(array, index)` | 合法 Integer 索引原地删除，返回被删元素 |
| `int(value)` | Integer、有限 Float 向零截断、合法十进制整数文本；返回 Integer |
| `float(value)` | Integer、有限 Float、合法数值文本；返回有限 Float |
| `str(value)` | 仅标量；布尔小写、null 为 `null`、Float 按 Python 显示格式；返回 String |
| `is_int(text)` | 仅 String，检测带可选符号的 ASCII 十进制整数文本 |
| `is_float(text)` | 仅 String，检测合法数值文本且转换有限 |
| `round(value, digits)` | 数值、非负 Integer 位数；中点取偶，保持输入数值类型 |
| `contains(text, part)` | 两个 String，区分大小写的连续子串，空子串总匹配 |

固定参数数目，Boolean 不当作数值。`int`/`float` 与文本验证函数先去掉首尾 Unicode 空白，再匹配规范文本形式；不接受内部空白、下划线或特殊浮点文本。`is_int` 只查语法，极长文本仍可能无法转换。`round` 不保证固定小数位显示。`input` 只去掉行结束符，保留其他空格；空行合法，最后一行无 LF 也合法，读取不到字符且 EOF 才报错。输入内容绝不当代码执行。

## 5. 常见跨语言误写：生成前自检

| 不要生成 | 正确策略 |
|---|---|
| `x = 1`、`let x = 1` | `let x := 1` 或已声明 `x := 1` |
| `if` / `elif` / `else`、`def`、`for` | 使用 `when` / `otherwise when` / `otherwise`、`fn`、`while`/`repeat` |
| `otherwise do` | `otherwise` 后换行 |
| `True`、`False`、`None` | `true`、`false`、`null` |
| `when n do`（数值 n） | `when n != 0 do` |
| `print("name", x)` | `print("name" + str(x))` |
| `a.append(x)`、`a.pop()` | `append(a, x)`、`remove_at(a, i)`（先检查下标） |
| `a[-1]`、`a[1:3]` | 非空时 `a[len(a)-1]`；切片用循环复制 |
| `{name: "A"}`、`r["name"]` | `record {name: "A"}`、`r.name` |
| `print(a)`（a 为复合对象） | 遍历输出标量 |
| `a == [1, 2]` 内容比较 | 长度和元素分别比较 |
| `1 < x < 10` | `1 < x and x < 10` |
| `// comment`、`x += 1` | `# comment`、`x := x + 1` |
| `type(x)`、`is_int(x)`（x 为数值） | 无通用类型查询；`is_int` 仅验证文本 |

**未支持**：模块导入、文件读写、网络、GUI、类/继承、并发、异常捕获、函数值/闭包、字符串索引/切片、动态字段、标准 REPL 或脚本参数。无 `range`、`sort`、`split` 等未定义接口。不能用 Python 实现应用逻辑后冒充 WYJ；如需求超出现有能力，明确限制并建议合规替代，不擅自修改解释器。

## 6. 应用开发流程

1. 确定输入、输出、数据结构、功能范围和边界。若开发管理程序，优先采用记录数组存储数据，明确仅当前进程有效；固定记录字段，使用函数分解业务。
2. 写最小程序，随后增加完整功能。为循环提供终止条件；索引先检查边界；空数组不求平均或访问首元素；用户数值输入先用文本识别函数检查，再转换，并验证业务范围。对超长数值输入必要时先检查长度。
3. 生成 `.wyj` 源文件，关键逻辑用中文注释。避免大量重复代码、填充性代码与无意义注释。若用户规定行数，按真实有效代码统计并注明口径。
4. 运行实际 CLI，不仅做静态阅读。正常用例和边界用例分别准备预期结果；包含非法输入、空数据、查找失败、更新/删除、退出等与业务相关的场景。预期错误用独立脚本或独立进程。
5. 记录实际 stdin、stdout、stderr、退出码，与独立推导的预期比较。出现问题先按 §12–13 核对应用代码；如怀疑解释器缺陷，保留最小复现，不擅自改语义或修改解释器。未实际运行要标注未验证。
6. 根据用户授权保存简明真实协作摘要及测试证据，检查 Git 状态，按仓库规则提交。未经授权不合并分支、不提交原始会话；不虚构运行结果。完成后提供运行命令、主要功能、测试结果及限制。

### 可直接使用的输入验证模板

```wyj
let text := input("请输入非负整数：")
when is_int(text) and len(text) <= 20 do
    let n := int(text)
    when n >= 0 do
        print(n)
    otherwise
        print("输入不能为负数")
    end
otherwise
    print("请输入长度适当的整数文本")
end
```

这里 20 是应用层自行设定的长度限制，不是语言限制。

## 7. 运行与诊断

```bash
printf 'Alice\n80\n90\n100\n' | python3 main.py examples/guide/student_summary.wyj
```

仅在该示例文件实际存在时使用；否则运行本次新建脚本。正常退出 0、stderr 为空；失败非零，诊断写 stderr，输出及提示写 stdout。捕获结果时区分终端输入回显。错误分类参考 §13.2，具体诊断代码映射以实现文档为准；不要依赖未规定的宿主 traceback。对交互脚本准备足够的输入并包含退出操作，测试过程设置超时以防死循环。

交付前检查：源文件使用正确语法；没有调用未定义内置接口；正常、边界与关键错误路径已测试；退出码及输出符合预期；文件和日志真实存在；用户知道如何复现。
