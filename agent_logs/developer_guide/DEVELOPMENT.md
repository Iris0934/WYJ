# 人类编程指南与 Agent Skill 验收

记录类型为 Codex 生成的协作过程摘要。2026-12-08（UTC+08:00）在 `D:/GitHub/WYJ` 执行用户一次性授权的验收。分支为 `dev/programming-guide`，基线为 `c493a4a4b5a3a2b15dc1fe875f71913cc7190351`，开始时工作区有用户已编写的指南、Skill 和三个教学示例，均尚未跟踪。

- 依据 `LANGUAGE.md` §2–13 核对指南和 Skill 的源文本、文法、作用域、求值顺序、12 个内置函数及诊断说明。未发现明显的语法、语义或内置函数契约错误。指南原先仍写着示例待运行，并引用未随本批文件提供的使用说明。更新为实测说明、可复现命令和证据链接，并用现有规范一致性报告核对 `E_OUTPUT` 的实现说明。保留原 Skill 和示例内容。
- Codex 在当前会话实际读取仓库的 `.agents/skills/wyj-programming/SKILL.md` 与本机 `skill-creator/SKILL.md`。在仓库根目录执行 `python -X utf8 D:/application/Codex/CodexHome/skills/.system/skill-creator/scripts/quick_validate.py .agents/skills/wyj-programming`，stdout 为 `Skill is valid!`，退出 0。检查了目录名、YAML 的 `name` 和 `description`、说明中引用的仓库文件。此 Skill 只需 `SKILL.md` 即可组织现有内容。
- 首次在沙箱内调用 `wsl.exe --list --verbose` 时返回 `Wsl/EnumerateDistros/Service/E_ACCESSDENIED`，退出 1。经授权重试列出 Ubuntu，WSL 版本为 2。随后在 Ubuntu 24.04.1 LTS、Python 3.12.3 中通过 CLI 运行三个示例。共 5 项通过，stderr 均为空，退出码均为 0。成绩示例额外检查文本非法及越界后仍统计剩余成绩，以及三次输入均无效时报告无有效成绩。命令、输入和 stdout/stderr/退出码见[实际证据](evidence/attempt01_examples.txt)。
- 按本次授权提交指南、Skill、三个示例及协作记录。解释器源码未修改，未重跑 216 项开发测试。工程验证完成，人工验收待确认。
- 原始会话累计快照已保存在本地，详情见[协作索引](../README.md#课程任务四--人类编程指南与-agent-skill)。
