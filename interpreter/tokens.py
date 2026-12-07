"""定义 Lexer 输出的 Token 类型和值，参照 LANGUAGE.md §3.3。

Token 保存规范化源文本的片段及位置，使下游可定位诊断。
"""

from dataclasses import dataclass
from enum import Enum, auto

from .source_positions import SourceSpan


class TokenKind(Enum):
    """区分字面量、名称、保留字、符号与逻辑行边界。"""

    IDENT = auto()
    INTEGER = auto()
    FLOAT = auto()
    STRING = auto()
    NEWLINE = auto()
    EOF = auto()

    LET = auto()
    RECORD = auto()
    TRUE = auto()
    FALSE = auto()
    NULL = auto()
    WHEN = auto()
    OTHERWISE = auto()
    DO = auto()
    END = auto()
    WHILE = auto()
    REPEAT = auto()
    TIMES = auto()
    BREAK = auto()
    CONTINUE = auto()
    FN = auto()
    RETURN = auto()
    AND = auto()
    OR = auto()
    NOT = auto()

    ASSIGN = auto()
    EQ = auto()
    NE = auto()
    LT = auto()
    LE = auto()
    GT = auto()
    GE = auto()
    PLUS = auto()
    MINUS = auto()
    STAR = auto()
    SLASH = auto()
    FLOOR_DIV = auto()
    PERCENT = auto()
    LPAREN = auto()
    RPAREN = auto()
    LBRACKET = auto()
    RBRACKET = auto()
    LBRACE = auto()
    RBRACE = auto()
    COMMA = auto()
    COLON = auto()
    DOT = auto()


@dataclass(frozen=True, slots=True)
class Token:
    """保存类别、源码片段、可选值与源码区间。"""

    kind: TokenKind
    lexeme: str
    value: int | float | str | None
    span: SourceSpan
