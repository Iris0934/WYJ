# WYJ 解释器

WYJ v1.0 是动态类型的脚本语言。CLI 支持七种数据类型、声明与赋值、表达式、条件与循环、用户函数和规范定义的十二个内置函数。

- [语言规范](LANGUAGE.md)定义程序行为与错误边界。
- [实现计划](docs/IMPLEMENTATION_PLAN.md)记录责任模块、接口与验收矩阵。
- [任务状态](docs/TASK_STATUS.md)和[开发日志](docs/DEVELOPMENT_LOG.md)列出实际进度和证据。
- [Codex 协作记录](agent_logs/README.md)索引任务卡及验证记录。
- [Lexer 验收报告](docs/LEXER_ACCEPTANCE.md)记录词法覆盖、WSL2 测试及阶段边界。
- [Parser 与静态检查验收报告](docs/PARSER_ACCEPTANCE.md)记录语法和静态覆盖、WSL2 测试及运行时边界。
- [基础运行时验收报告](docs/RUNTIME_ACCEPTANCE.md)记录阶段四的样例和规范覆盖。
- [完整运行时验收报告](docs/FUNCTIONS_ACCEPTANCE.md)记录阶段五的运行示例、任务和测试结果。

- [实现说明与现场问答](docs/IMPLEMENTATION.md)从实际源码解释执行机制。
- [规范一致性报告](docs/CONFORMANCE.md)关联规范、源代码、实际用例、运行证据和已修复缺陷。

## 环境与运行

运行环境为 Python 3.12，已在 WSL2 Ubuntu 24.04.1 LTS、Python 3.12.3 验证。运行及开发测试使用 Python 标准库。在仓库根目录执行以下命令。

```sh
python3 main.py examples/hello.wyj
python3 main.py examples/phase_04_basics.wyj
python3 main.py examples/phase_05_functions.wyj
printf 'Alice\n' | python3 main.py examples/phase_05_students.wyj
```

hello 输出 `Hello, WYJ!`。学生示例读取一行姓名，输出 `平均成绩：90.0` 和 `成绩评价：优秀`。通过管道提供输入时，提示与第一行结果相邻，stdout 不含终端键盘回显。运行自己的 UTF-8 脚本时，传入单个路径，含空格的路径用引号包裹。标准扩展名为 `.wyj`，CLI 根据文件内容解析。

## 项目结构

| 路径 | 用途 |
|---|---|
| `main.py` | 文件读取、检查和执行入口，统一诊断与退出状态 |
| `interpreter/` | 源规范化、Lexer、Token、Parser、AST、静态检查、变量环境、值模型、解释执行和内置函数 |
| `examples/` | 最小程序、算术与复合数据、递归与控制流、学生成绩统计 |
| `tests/development/` | 标准库 unittest 开发测试及真实 CLI 子进程用例 |
| `docs/`、`agent_logs/` | 规范审查、实现说明、任务状态、协作摘要与实际测试证据 |

## 开发测试

```sh
python3 -B -m unittest discover -s tests/development -p 'test_*.py' -v
```

## 诊断与已知限制

- 正常退出 0。用户错误诊断写入 stderr，CLI 退出 1。按诊断的错误代码、文件和行列排查。语法或静态错误先于脚本输出，运行错误保留已经写出的内容。遇到 E_INPUT 时检查是否给每次 input 提供一行输入。
- Python 的递归深度及内存上限适用于深层语法与函数调用。Python 3.12 默认的十进制整数文本转换上限为 4300 位，超限会有 E_RESOURCE 诊断。整数运算保留任意精度，Float 遵循有限双精度和宿主舍入。
- WYJ v1.0 的范围是单文件脚本。模块导入、脚本文件读写、REPL 和脚本参数均在语言范围之外。[规范边界](LANGUAGE.md#15-实现与测试边界)
