# WYJ 解释器

WYJ v1.0 是动态类型的脚本语言。当前已实现源文件读取、规范化与 Lexer，可从源码生成带位置的 Token 流。Parser、运行时和脚本执行入口安排在后续阶段。

- [语言规范](LANGUAGE.md)定义程序行为与错误边界。
- [实现计划](docs/IMPLEMENTATION_PLAN.md)记录责任模块、接口与验收矩阵。
- [任务状态](docs/TASK_STATUS.md)和[开发日志](docs/DEVELOPMENT_LOG.md)列出实际进度和证据。
- [Codex 协作记录](agent_logs/README.md)索引任务卡及验证记录。
- [Lexer 验收报告](docs/LEXER_ACCEPTANCE.md)记录词法覆盖、WSL2 测试及阶段边界。

目标环境为 WSL2 Ubuntu 24.04.1 LTS 和 Python 3.12.3。开发使用 Python 标准库。在仓库根目录可先检查基础包：

```sh
python3 -B -c 'import interpreter'
```

阶段 05 完整 CLI 就绪后，按语言规范使用 `python3 main.py path/to/script.wyj` 运行脚本。
