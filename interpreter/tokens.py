"""定义 Lexer 输出的 Token 类型和值，参照 LANGUAGE.md §3.3。

Token 保存规范化源文本的片段及位置，使下游可定位诊断。
"""

from dataclasses import dataclass
from enum import Enum, auto

from .source_positions import SourceSpan


class TokenKind(Enum):
    """词法类别，布尔及空值字面量随后按各自的关键字类别表达。"""

    IDENT = auto()
    INTEGER = auto()
    FLOAT = auto()
    STRING = auto()
    NEWLINE = auto()
    EOF = auto()


@dataclass(frozen=True, slots=True)
class Token:
    """保存类别、源码片段、可选值与源码区间。"""

    kind: TokenKind
    lexeme: str
    value: int | float | str | None
    span: SourceSpan
