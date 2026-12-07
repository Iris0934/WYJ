# WYJ 解释器

WYJ v1.0 是动态类型的脚本语言。当前 CLI 可执行声明和赋值、算术与布尔表达式、数组与记录及五个基础内置函数。阶段五负责控制流、用户函数和其余内置函数。

- [语言规范](LANGUAGE.md)定义程序行为与错误边界。
- [实现计划](docs/IMPLEMENTATION_PLAN.md)记录责任模块、接口与验收矩阵。
- [任务状态](docs/TASK_STATUS.md)和[开发日志](docs/DEVELOPMENT_LOG.md)列出实际进度和证据。
- [Codex 协作记录](agent_logs/README.md)索引任务卡及验证记录。
- [Lexer 验收报告](docs/LEXER_ACCEPTANCE.md)记录词法覆盖、WSL2 测试及阶段边界。
- [Parser 与静态检查验收报告](docs/PARSER_ACCEPTANCE.md)记录语法和静态覆盖、WSL2 测试及运行时边界。
- [基础运行时验收报告](docs/RUNTIME_ACCEPTANCE.md)记录实际示例、规范覆盖和阶段五的验证责任。

目标环境为 WSL2 Ubuntu 24.04.1 LTS 和 Python 3.12.3。开发使用 Python 标准库。在仓库根目录运行示例或开发回归。

```sh
python3 main.py examples/phase_04_basics.wyj
python3 -B -m unittest discover -s tests/development -p 'test_*.py' -v
```
