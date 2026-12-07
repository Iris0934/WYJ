"""按 LANGUAGE.md §2.3、§13 接通单文件 CLI 和诊断流。"""

from collections.abc import Sequence
from pathlib import Path
import sys
from typing import TextIO

from interpreter.errors import ErrorCode, WyjError, format_diagnostic
from interpreter.interpreter import Interpreter
from interpreter.lexer import Lexer
from interpreter.parser import Parser
from interpreter.source import read_source
from interpreter.static_checker import StaticChecker


def main(
    argv: Sequence[str] | None = None,
    *,
    stdin: TextIO | None = None,
    stdout: TextIO | None = None,
    stderr: TextIO | None = None,
) -> int:
    """接收一个文件路径并运行脚本；普通用户错误写入 stderr 并返回 1。"""
    args = sys.argv[1:] if argv is None else argv
    stdin = sys.stdin if stdin is None else stdin
    stdout = sys.stdout if stdout is None else stdout
    stderr = sys.stderr if stderr is None else stderr

    try:
        if len(args) != 1:
            raise WyjError(ErrorCode.SOURCE, "usage: python3 main.py path/to/script.wyj")
        source = read_source(Path(args[0]))
        program = Parser(Lexer(source).tokenize()).parse()
        # 整份程序完成静态检查后才交给运行时，避免错误前有脚本输出。
        StaticChecker().check(program)
        Interpreter(stdin=stdin, stdout=stdout).run(program)
    except WyjError as error:
        print(format_diagnostic(error), file=stderr)
        return 1
    except MemoryError:
        print(format_diagnostic(WyjError(ErrorCode.RESOURCE, "host memory exhausted")), file=stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
