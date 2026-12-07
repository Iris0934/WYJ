# WYJ v1.0 编程指南

面向初次使用 WYJ 的程序员 | 中文教程 | 对应语言参考规范修订版 1.2

本文讲解如何编写、运行和调试 WYJ 程序。语言行为以项目根目录的 [LANGUAGE.md](../LANGUAGE.md) 为准。指南附带的三个独立示例已在 WSL2 Ubuntu 24.04.1 LTS、Python 3.12.3 中验证，运行命令和实际结果见[示例验证记录](../agent_logs/developer_guide/evidence/attempt01_examples.txt)。

## 目录

1. [认识 WYJ 与快速开始](#1-认识-wyj-与快速开始)
2. [源文件与基本语法](#2-源文件与基本语法)
3. [变量与数据类型](#3-变量与数据类型)
4. [表达式和运算符](#4-表达式和运算符)
5. [输入输出与转换](#5-输入输出与转换)
6. [条件与循环](#6-条件与循环)
7. [数组与记录](#7-数组与记录)
8. [函数与作用域](#8-函数与作用域)
9. [求值顺序和副作用](#9-求值顺序和副作用)
10. [内置函数速查](#10-内置函数速查)
11. [综合编程示例](#11-综合编程示例)
12. [调试与测试](#12-调试与测试)
13. [常见错误与语言限制](#13-常见错误与语言限制)
14. [开发流程与练习](#14-开发流程与练习)

## 1. 认识 WYJ 与快速开始

WYJ 是动态类型、通用解释型脚本语言，适合命令行小工具、计算和内存中的数据管理。它将 `let` 和 `:=`、`when ... do ... end`、`repeat ... times do ... end`、`record { ... }` 组合成明确的语法风格。不要求预先声明变量类型，不依赖缩进划分代码块。

在项目根目录新建 `hello.wyj`（UTF-8 编码）：

```wyj
# 我的第一个 WYJ 程序
let name := "WYJ"
print("Hello, " + name + "!")
```

在 WSL2 终端进入仓库根目录（如果仓库位于 D:\GitHub\WYJ，则通常为 `/mnt/d/GitHub/WYJ`），执行：

```bash
python3 main.py hello.wyj
```

预期 stdout：

```text
Hello, WYJ!
```

成功退出码为 0；失败为非零，诊断写入 stderr。每次运行创建新的全局环境，前一次程序的变量不会保留。`.wyj` 是标准扩展名；命令接受单个源文件路径。不依赖非标准扩展名是否被接受，也不假定支持 REPL 或脚本参数。

解释器先读入源文件，完成词法、语法、静态检查和顶层函数注册，然后执行顶层语句。因此后面出现的结构性错误也会让前面的 `print` 不执行。

## 2. 源文件与基本语法

| 规则 | 写法或说明 |
|---|---|
| 编码 | UTF-8；允许开头单个 BOM；LF/CRLF 合法，孤立 CR、NUL 非法 |
| 大小写 | `name` 与 `Name` 是不同名称 |
| 标识符 | ASCII 字母或下划线开头，后接 ASCII 字母、数字、下划线 |
| 语句边界 | 一条逻辑行一个语句，无分号 |
| 注释 | `#` 到行尾，字符串中的 `#` 是普通字符 |
| 缩进 | 不影响语义，建议每级四空格；Token 间只用 ASCII 空格或水平制表符 |
| 块 | `do` 后换行，`end` 独占逻辑行（可以接注释） |
| 跨行 | 仅在未闭合的 `()`、`[]`、记录 `{}` 内跨行 |
| 文件尾 | 可以没有最后的换行 |

保留关键字：`let record true false null when otherwise do end while repeat times break continue fn return and or not`。

12 个内置函数名不得用于变量、形参、用户函数定义；内置函数名可以作记录字段，关键字不能。完整名称见第 10 节。

```wyj
let total := (
    1 +
    2 * 3
)
print(total) # 预期 7
```

不要写 `let total := 1 +` 后直接换行，也不要写 `let x := 1 print(x)`。字符串必须用双引号，支持 `\n`、`\r`、`\t`、`\"`、`\\` 五种转义；Unicode 可直接写入，不支持单引号、插值、`\u` 转义或字符串中的物理换行。

**数字字面量**：`007` 为十进制整数 7；`0.5`、`3.0`、`1e3`、`2.5E-4` 为 Float；负号是一元运算。`.5`、`5.`、`1e+`、`1_000`、`0x10` 均不合法。`nan`、`inf` 不是特殊浮点字面量，而是普通名称。数字不能紧跟字母或下划线形成合法组合（指数部分除外）。

规范依据：§2–3、§12。

## 3. 变量与数据类型

```wyj
let count := 10
count := count + 1
let count := count * 2
print(count)
count := "完成"
print(count)
```

预期两行 `22`、`完成`。`let` 在当前环境创建或重新绑定；初始化先求值再绑定。普通 `:=` 必须有已存在的目标。变量可改绑为不同类型；未声明名称不可读取或赋值。

| 类型 | 字面量示例 | 主要性质 |
|---|---|---|
| Integer | `42`、`-5` | 任意精度整数，受宿主资源限制 |
| Float | `3.14`、`1e3` | 有限双精度二进制浮点数 |
| String | `"你好"` | 不可变 Unicode 字符串 |
| Boolean | `true`、`false` | 独立逻辑类型，不是整数 |
| Null | `null` | 合法的无值标记，不等于未声明 |
| Array | `[1, "a", true]` | 可变有序序列，零基下标 |
| Record | `record {name: "Amy", age: 20}` | 固定字段集合，字段值可变 |

没有函数值这一数据类型。数组和记录可以混合类型、嵌套、共享甚至形成循环引用。基本类型不可变，复合类型传递时不自动复制。

`let value := null` 创建了一个合法绑定。不要使用 `null` 代替未声明变量的自动初始化，也不要把 `true` 当作 1 进行加法。

规范依据：§4–5。

## 4. 表达式和运算符

优先级由高到低：

| 优先级 | 形式 | 说明 |
|---|---|---|
| 1 | 字面量、名称、括号、调用、下标、字段 | 访问链从左到右 |
| 2 | 一元 `-` | 数值取负，可写 `--2` |
| 3 | `* / // %` | 乘法、普通除法、整除、取模 |
| 4 | `+ -` | 数值加减，两个字符串可拼接 |
| 5 | `== != < <= > >=` | 单层只允许一次比较 |
| 6 | `not` | 布尔取反 |
| 7 | `and` | 布尔与，短路 |
| 8 | `or` | 布尔或，短路 |

同层二元运算左结合；一元负号与 `not` 可递归。括号改变分组。没有一元 `+`、`**`、`++`、`+=`、三元运算符。

```wyj
print(1 + 2 * 3)
print((1 + 2) * 3)
print(10 - 3 - 2)
print(5 / 2)
print(4 / 2)
print(-7 // 3)
print(-7 % 3)
print(5 + 2.5)
print(5 == 5.0)
print(true == 1)
print(false and missing)
print(true or missing)
```

预期逐行：

```text
7
9
5
2.5
2.0
-3
2
7.5
true
false
false
true
```

- `+ - *` 双整数返回 Integer，含 Float 返回 Float；字符串只支持两个 String 的 `+` 拼接。
- `/` 总返回 Float；`//`、`%` 只接受 Integer，整除向负无穷取整，余数为零或与除数同号。三种除法相关运算均拒绝零除数（包括 `-0.0`）。
- 有序比较仅接受数值；`==`、`!=` 支持所有类型，数值可跨 Integer/Float 比较，其余不同类型不等；数组/记录按身份而非内容比较。
- 逻辑运算与条件只接受 Boolean；短路时未执行的一侧不检查动态类型，不读取其名称。`true or 3` 合法，`false or 3` 报错。
- `1 < 2 < 3` 非法，改写为 `1 < 2 and 2 < 3`。`not 1 == 2` 等价于 `not (1 == 2)`。
- 不把大整数统一转成 Float 再比较；例如 `9007199254740993 == 9007199254740992.0` 为 false。

浮点数不保证精确十进制表示。用明确容差测试近似结果：

```wyj
let error := (0.1 + 0.2) - 0.3
print(error > -0.000001 and error < 0.000001)
```

预期 `true`。浮点运算溢出或非有限结果报错，允许下溢为零。若需要金额精确计算，建议使用整数最小货币单位，而不是依赖二进制浮点数。

规范依据：§4.2、§6。

## 5. 输入输出与转换

`print(value)` 仅接受一个标量，输出内容及 LF；若需输出多个值，可拼接字符串并使用 `str`。不能直接打印数组或记录。

`input(prompt)` 接受字符串提示，先写 stdout（不换行）并刷新，读一行后返回 String。只去掉行结束符，保留其他首尾空格。空行返回空字符串；最后一行无换行也可读取；EOF 且无字符时错误。输入不会被解释为代码。

```wyj
let name := input("姓名：")
let text := input("年龄：")
when is_int(text) do
    let age := int(text)
    when age >= 0 do
        print(name + " 明年 " + str(age + 1))
    otherwise
        print("年龄无效")
    end
otherwise
    print("年龄无效")
end
```

标准输入 `Alice\n20\n` 时，捕获 stdout 的精确内容（以转义表示）为 `姓名：年龄：Alice 明年 21\n`。交互终端可能回显输入，但回显不是解释器 stdout。

`is_int` 和 `is_float` 只接受字符串，不是类型查询。合法文本可先验证再转换：

```wyj
print(is_int(" +007 "))
print(int(" +007 "))
print(int(-3.99))
print(is_float("-2.5e2"))
print(float("-2.5e2"))
print(is_float(".5"))
print(round(2.5, 0))
print(round(3.5, 0))
```

预期依次为 `true`、`7`、`-3`、`true`、`-250.0`、`false`、`2.0`、`4.0`。

文本转换去掉首尾 Unicode 空白后匹配 ASCII 数字；内部空白不合法。整数文本不接受小数或指数；浮点转换接受合法整数或浮点形式，可带正负号，但拒绝非有限值。`is_int` 只判断语法，超长文本仍可能因宿主资源限制无法转为整数。对不受信任的交互输入可额外限制长度和数值范围。`round` 中点取偶，不能保证固定显示小数位数。

规范依据：§11。

## 6. 条件与循环

### 6.1 条件分支

```wyj
let score := 85
when score >= 90 do
    print("优秀")
otherwise when score >= 60 do
    print("及格")
otherwise
    print("不及格")
end
```

预期 `及格`。按顺序判断，首个为真后不再求后续条件。`otherwise when` 可重复且必须同一逻辑行；`otherwise` 可省略，最多一次且不加 `do`；所有分支共享一个 `end`。条件必须是真正的 Boolean。

### 6.2 while 条件循环

```wyj
let i := 0
while i < 5 do
    i := i + 1
    when i == 2 do
        continue
    end
    when i == 4 do
        break
    end
    print(i)
end
```

预期 `1`、`3`。每轮重新判断条件。注意在可能执行 `continue` 之前维护循环变量，避免死循环。

### 6.3 repeat 定次循环

```wyj
let n := 3
repeat n times do
    print(n)
    n := n - 1
end
print(n)
```

预期 `3`、`2`、`1`、`0`。次数只在进入循环时求值一次，必须非负 Integer；不自动生成计数变量，`continue` 也消耗一次迭代。`break`/`continue` 只影响最近的当前函数内循环。

块不创建新作用域，执行过的块内 `let` 仍可在其外部使用。未执行的块不会创建绑定。非法的 `break` 或 `continue` 即使位于死分支，也会在执行前被拒绝。

规范依据：§5、§9、§13.1。

## 7. 数组与记录

### 7.1 数组的增删改查

```wyj
let nums := [10, 20, 30]
append(nums, 40)
nums[1] := 50
let removed := remove_at(nums, 0)
print(removed)
print(nums[0])
print(len(nums))
```

预期 `10`、`50`、`3`。数组下标必须为非负 Integer 且小于长度。负数、Float、Boolean 下标均不合法。赋值不能自动增加长度；追加用 `append`，删除用 `remove_at`（返回删除元素，其后元素左移）。`[]` 和 `[1,]` 合法。

遍历数组使用 `while`：

```wyj
let nums := [10, 20, 30]
let i := 0
while i < len(nums) do
    print(nums[i])
    i := i + 1
end
```

预期 `10`、`20`、`30`。删除当前元素后若继续遍历，要考虑后续元素左移，不能无条件增加下标。

### 7.2 记录与嵌套结构

```wyj
let student := record {
    name: "Alice",
    scores: [80, 90, 100],
    done: false,
}
student.scores[0] := 95
student.done := true
print(student.name)
print(student.scores[0])
print(student.done)
```

预期 `Alice`、`95`、`true`。必须写 `record`；字段名为标识符（不能带引号或使用关键字），重复字段是静态错误。允许空记录及末尾逗号。字段集合固定，不能添加或删除字段；可替换字段值。记录只能用点号访问字段，不支持字符串键下标或 `len(record)`。

### 7.3 共享、身份与手动复制

```wyj
let a := [1, 2]
let b := a
b[0] := 9
print(a[0])
print(a == b)
print(a == [9, 2])
b := [0]
print(a[0])
```

预期 `9`、`true`、`false`、`9`。两名称可以引用同一对象；重新绑定其中一个名称不会改变另一个绑定。如果需要新数组，手动创建并逐项追加；若元素本身是复合对象，这种复制仍然共享其内部对象。

规范依据：§4.1、§7–8。

## 8. 函数与作用域

### 8.1 声明、调用与返回

```wyj
print(double(4))
fn double(x) do
    return x * 2
end
fn factorial(n) do
    when n <= 1 do
        return 1
    end
    return n * factorial(n - 1)
end
print(factorial(5))
```

预期 `8`、`120`。函数必须在顶层定义，所有顶层函数在执行前注册，允许先调用后定义。每次调用有独立局部环境；`return` 结束整个函数，即使位于循环中。裸 `return` 或执行到末尾返回 `null`。形参不可重名，实参/形参不允许末尾逗号。无默认参数、重载、可变参数、匿名函数、闭包或函数值。

调用只支持 `name(...)`，允许 `make()[0]` 或 `make().field` 读取返回对象；不允许 `r.method()`、`f()()`、`(f)(1)`。独立表达式语句只能是直接调用；返回值可丢弃。`f()[0] := 3` 不是合法赋值目标。

### 8.2 全局与局部变量

```wyj
let count := 1
fn increase() do
    count := count + 1
end
fn local_demo() do
    let count := 100
    increase()
    print(count)
end
local_demo()
print(count)
```

预期 `100`、`2`。局部查找顺序是当前函数环境 → 全局环境；不访问调用者局部变量。`let` 总在当前作用域绑定，普通 `:=` 修改最近已有绑定。函数中的 `let x := x + 1` 可先读取全局 x 再创建局部 x。

变量名和用户函数名分属独立命名空间（内置名称除外）。定义 `fn value() ... end` 与 `let value := 3` 可以共存；`value` 读变量，`value()` 调函数。

### 8.3 参数共享

```wyj
fn update(a) do
    a[0] := 9
    a := [100]
    return a
end
let original := [1]
let result := update(original)
print(original[0])
print(result[0])
```

预期 `9`、`100`。对共享对象内部的修改可被调用方观察，重新绑定形参只改变当前调用的局部绑定。

规范依据：§5、§10。

## 9. 求值顺序和副作用

当函数会打印、修改全局变量或复合对象时，执行顺序很重要。

1. 普通二元运算先求左操作数，再求右操作数，然后检查运算类型并计算；左侧求值出错时不执行右侧。短路逻辑例外，按实际执行侧检查 Boolean。
2. 实参、数组元素、记录字段初始化从左到右求值。函数名称与参数数量先检查，失败时不求实参。
3. 赋值目标必须从普通变量名开始，后接零个或多个索引、字段访问。先定位并检查目标，再求右值，最后写入原目标；下标只求值一次。右侧导致原数组缩短时，写回前重新检查已捕获下标。
4. 运行失败停止执行，但已有输出和副作用不回滚。

```wyj
let a := [10, 20]
let i := 0
fn next_index() do
    i := i + 1
    return i - 1
end
a[next_index()] := 99
print(i)
print(a[0])
```

预期 `1`、`99`。即使右侧重新绑定 `a`，已定位的原容器也不会因此改成新容器。右侧若缩短原数组导致下标失效，赋值失败，但已发生的副作用保留。

规范依据：§5.4、§6.3、§10.1、§13.2。

## 10. 内置函数速查

所有函数采用固定参数数量，名称不可重定义；无隐式类型转换。`print`、`input`、`append`、`remove_at` 有 I/O 或对象修改副作用；其余无此类副作用。

| 签名 | 合法参数与行为 | 返回值 |
|---|---|---|
| `print(value)` | 标量；输出内容和换行，不加引号 | Null |
| `input(prompt)` | String；输出提示并读取一行，EOF 报错 | String |
| `len(value)` | Array 元素数或 String Unicode 码点数 | Integer |
| `append(array, value)` | Array、任意值；原地追加 | Null |
| `remove_at(array, index)` | Array、合法 Integer 下标；原地删除 | 被删除的值 |
| `int(value)` | Integer、有限 Float（向零截断）、合法十进制整数文本 | Integer |
| `float(value)` | Integer、有限 Float、合法有限数值文本 | Float |
| `str(value)` | 标量；布尔小写，空值为 `null`，浮点按宿主格式 | String |
| `is_int(text)` | String；检测十进制整数文本语法 | Boolean |
| `is_float(text)` | String；检测合法且可转有限 Float 的文本 | Boolean |
| `round(value, digits)` | 数值、非负 Integer 位数；中点取偶 | 与输入数值类型一致 |
| `contains(text, part)` | 两个 String；连续子串、区分大小写，空子串总匹配 | Boolean |

禁止 `print([])`、`str(record {})`、`len(null)`、`int(true)`、`int("1.0")`、`round(1.5, -1)`、`round(2.5, 1.0)`。字符串不能用下标，不能切片，不提供 `split`、`join`、`replace` 等未定义函数。`contains` 不是正则匹配；`len("你好")` 为 2，不是 UTF-8 字节数。

需要显示记录/数组时，编写函数逐字段或逐元素输出，不要依赖宿主容器格式化。详见规范 §11。

## 11. 综合编程示例

下面实现一个小型成绩统计程序，演示数组、记录、函数、输入校验、浮点数、分支及循环。完整文件见 `examples/guide/student_summary.wyj`。

```wyj
fn average(scores) do
    let i := 0
    let total := 0
    when len(scores) == 0 do
        return null
    end
    while i < len(scores) do
        total := total + scores[i]
        i := i + 1
    end
    return total / len(scores)
end

let student := record {name: input("姓名："), scores: []}
repeat 3 times do
    let text := input("成绩：")
    when is_float(text) do
        let score := float(text)
        when score >= 0 and score <= 100 do
            append(student.scores, score)
        otherwise
            print("成绩超出范围")
        end
    otherwise
        print("成绩无效")
    end
end
let result := average(student.scores)
print("姓名：" + student.name)
print("有效成绩数：" + str(len(student.scores)))
when result == null do
    print("暂无有效成绩")
otherwise
    print("平均成绩：" + str(round(result, 2)))
    when result >= 90 do
        print("优秀")
    otherwise when result >= 60 do
        print("及格")
    otherwise
        print("不及格")
    end
end
```

执行：

```bash
printf 'Alice\n80\n90\n100\n' | python3 main.py examples/guide/student_summary.wyj
```

预期 stdout（无输入回显）：

```text
姓名：成绩：成绩：成绩：姓名：Alice
有效成绩数：3
平均成绩：90.0
优秀
```

这里固定读取三次成绩，非法输入不重试且不加入数组。平均值函数显式处理空数组，避免除零；`round` 仅舍入，不保证两位显示。可以扩展为列表管理或搜索功能，但 v1.0 不支持文件持久化。

## 12. 调试与测试

### 12.1 错误分层

| 类别 | 常见原因 | 建议排查 |
|---|---|---|
| 源文件错误 | 文件不存在、UTF-8 错误、CLI 参数错误 | 检查路径、编码和命令 |
| 词法错误 | 非法符号、转义、数字后缀或指数 | 检查字符和字面量 |
| 语法错误 | 缺少 `end`、错误括号、非法赋值目标 | 检查逻辑行和块结构 |
| 静态错误 | 重复函数/形参/字段、非法跳转、绑定内置名称 | 检查声明和控制流位置 |
| 运行时错误 | 未定义名称、参数数量、类型、越界、除零、未知字段、转换失败、EOF | 检查真正执行的语句和值 |
| 资源错误 | 宿主递归、内存或整数文本转换限制 | 缩小规模或改变算法 |

规范 §13.2 建议诊断代码：`E_SOURCE`、`E_LEX`、`E_SYNTAX`、`E_STATIC`、`E_NAME`、`E_ARITY`、`E_TYPE`、`E_INDEX`、`E_FIELD`、`E_ZERO`、`E_CONVERT`、`E_RANGE`、`E_INPUT`、`E_RESOURCE`。本项目还用 `E_OUTPUT` 报告标准输出写入失败。[规范一致性报告](CONFORMANCE.md)

静态错误示例（单独文件，不与正常示例合并）：

```wyj
print("start")
when false do
    break
end
```

预期 stdout 为空，stderr 有静态错误，退出非零。相反，`when false do` 内的 `print(missing)` 不会触发动态名称错误。

运行时错误示例：

```wyj
print("start")
print(1 / 0)
```

预期 stdout 保留 `start\n`，stderr 报除零错误，退出非零。没有脚本内部异常捕获，不能依赖异常后继续执行。

### 12.2 从命令行检查程序

```bash
python3 main.py my_script.wyj > actual.out 2> actual.err
status=$?
printf 'exit=%s\n' "$status"
cat actual.out
cat actual.err
```

为正常程序预先写出期望结果，比较 stdout（包括提示、空格和换行）、stderr 和退出码。不要用首次实测结果自动作为正确答案。为每种异常创建独立脚本，因为错误会终止该次运行。浮点近似结果用明确容差，精确标量和输出格式直接比较。

## 13. 常见错误与语言限制

| 错误习惯 | WYJ 中的正确写法 |
|---|---|
| `x = 1`、`let x = 1` | `let x := 1`；之后 `x := 1` |
| `if score > 60:` | `when score > 60 do`，最后 `end` |
| `else:` 或 `otherwise do` | `otherwise` 后换行 |
| `def f(x):` | `fn f(x) do` ... `end` |
| `for i in range(n)` | 手动计数的 `while` 或 `repeat n times do` |
| `True`、`False`、`None` | `true`、`false`、`null` |
| `when n do`（n 为整数） | `when n != 0 do` |
| `print("a", x)` | `print("a" + str(x))` |
| `a.append(x)` | `append(a, x)` |
| `a[-1]` | 先确认非空，再用 `a[len(a) - 1]` |
| `r["name"]` | `r.name` |
| `let r := {name: "A"}` | `let r := record {name: "A"}` |
| `print(a)`（a 为数组） | 逐元素访问并输出标量 |
| `a == [1, 2]` 比较内容 | 检查长度，再逐个元素比较 |
| `// 注释` | `# 注释`，`//` 是整除 |
| `is_int(3)` | `is_int("3")` 检查字符串 |

v1.0 不支持类、继承、导入模块、文件读写、网络、GUI、多线程、异常捕获、匿名函数、闭包、函数重载、字符串索引、动态新增记录字段。无标准 REPL、脚本命令行参数、数组切片、内置排序或通用类型查询。需要排序时自行编写算法；需要跨运行持久化时应明确说明当前语言不能实现，而不是虚构接口。

## 14. 开发流程与练习

推荐先明确输入、输出、数据结构、函数和边界；再写最小可运行程序；最后逐步增加功能并用实际解释器运行。先处理空数组、非法输入、范围、循环结束条件，再考虑业务功能。

练习（目标是自己推导结果并实际运行）：

1. 读取一个整数文本，合法且非负时计算 1 至 n 的和，否则打印错误。输入 5 预期结果 15。
2. 对 `[3, 1, 2]` 编写插入排序，逐项输出，预期 1、2、3。不得调用未定义的排序函数。
3. 创建包含 `title`、`done`、`priority` 的任务记录数组，统计未完成任务数，验证空数组及多条记录。
4. 实现线性查找函数，找不到返回 `null`；验证首项、末项、空数组和找不到四种情况。
5. 分别构造短路跳过动态错误与死分支静态错误的脚本，比较 stdout、stderr 和退出码。

从仓库根目录运行三个独立示例。

```bash
python3 main.py examples/guide/basics.wyj
python3 main.py examples/guide/array_tasks.wyj
printf 'Alice\n80\n90\n100\n' | python3 main.py examples/guide/student_summary.wyj
```

`basics.wyj` 依次输出 `25`、`2.5`、`-3`、`false`、`通过`、`WYJ`、`WYJ`。`array_tasks.wyj` 依次输出 `2`、`1`、`复习`、`1`、`true`。成绩统计的正常输出见第 11 节，非法成绩和无有效成绩的输入及输出见[示例验证记录](../agent_logs/developer_guide/evidence/attempt01_examples.txt)。

---

参考：项目 `LANGUAGE.md` 修订版 1.2（§0–17）；其中 §12 是完整 EBNF，§16.2 是规范测试索引，§16.3 是 Agent 易错写法。本文为教学材料，不增加语言功能，不替代正式规范或实测记录。
