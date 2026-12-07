# WYJ 独立黑盒测试

在仓库根目录执行。使用 Python 标准库，正式验收环境为 WSL2 Ubuntu 24.04.1 LTS、Python 3.12.3。

```sh
python3 tests/blackbox/run_tests.py
```

执行器按 `manifest.json` 顺序加载实际 `.wyj` 文件。每个脚本运行一个独立的 `main.py` 子进程，超时上限 5 秒。普通用例逐字节比较 stdout、要求 stderr 为空及退出 0。异常用例核对 stdout、非零退出和一条带文件名、源码位置及错误编号的诊断。提示时序用例收到提示后才写入 stdin。失败会显示预期和实际结果，测试结束退出非零。

- `cases/` 按词法、语法、运算、变量、容器、控制流、函数、内置、错误和集成组织。
- `manifest.json` 保存独立推导的预期输出、可选 stdin、诊断编号和位置。空字符串与末尾换行均有意义。
- 部分词法夹具须保留精确字节，包括空文件、无末尾 LF、BOM、CRLF、非法 UTF-8、NUL 和孤立 CR。`cases/lexical/.gitattributes` 保护需要固定字节的文件。

[覆盖对照表](COVERAGE.md) · [测试设计、完整用例及现场问答](TEST_DESIGN.md) · [真实执行证据](../../agent_logs/blackbox_tests/evidence/)
