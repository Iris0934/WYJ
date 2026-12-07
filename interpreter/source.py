"""读取字节并把 WYJ 源文件规范化为词法器使用的文本。

按 LANGUAGE.md §2.1 处理 UTF-8、BOM 和换行。非法文件内容在进入
Lexer 前以源文件诊断报告。
"""

from codecs import BOM_UTF8
from dataclasses import dataclass
from pathlib import Path
import re

from .errors import ErrorCode, WyjError
from .source_positions import SourcePosition, SourceSpan


@dataclass(frozen=True, slots=True)
class SourceText:
    """携带诊断用文件名及已经规范化的源码文本。"""

    filename: str
    text: str


def read_source(path: Path) -> SourceText:
    """读取路径指向的字节，读取失败或源文本非法时抛出 WyjError。"""
    filename = str(path)
    try:
        data = path.read_bytes()
    except (OSError, ValueError) as error:
        raise WyjError(
            ErrorCode.SOURCE, f"cannot read source file {filename!r}: {error}"
        ) from error
    return normalize_source(data, filename)


def normalize_source(data: bytes, filename: str) -> SourceText:
    """严格解码 UTF-8，移除一个开头 BOM，并将 CRLF 统一为 LF。"""
    # 仅去除第一个 BOM。其余同码点字符继续遵守所在位置的词法规则。
    data = data.removeprefix(BOM_UTF8)
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError as error:
        prefix = data[:error.start].decode("utf-8").replace("\r\n", "\n")
        span = _source_span(filename, prefix, len(prefix), 0)
        raise WyjError(ErrorCode.SOURCE, "invalid UTF-8 encoding", span) from error

    text = text.replace("\r\n", "\n")
    invalid = re.search(r"[\r\x00]", text)
    if invalid is not None:
        message = (
            "isolated CR is not allowed" if invalid[0] == "\r" else "NUL is not allowed"
        )
        span = _source_span(filename, text, invalid.start(), 1)
        raise WyjError(ErrorCode.SOURCE, message, span)
    return SourceText(filename, text)


def _source_span(filename: str, text: str, offset: int, width: int) -> SourceSpan:
    """按规范化的 LF 计算源错误位置，非法字节处用空区间。"""
    line = text.count("\n", 0, offset) + 1
    column = offset - text.rfind("\n", 0, offset)
    start = SourcePosition(offset, line, column)
    end = SourcePosition(offset + width, line, column + width)
    return SourceSpan(filename, start, end)
