"""从规范化的 SourceText 扫描 Token，参照 LANGUAGE.md §3。

此处维护物理行列和字符游标。源文件 I/O 由 source 模块处理。
"""

from .errors import ErrorCode, WyjError
from .source import SourceText
from .source_positions import SourcePosition, SourceSpan
from .tokens import Token, TokenKind


_KEYWORDS = {
    "let": TokenKind.LET,
    "record": TokenKind.RECORD,
    "true": TokenKind.TRUE,
    "false": TokenKind.FALSE,
    "null": TokenKind.NULL,
    "when": TokenKind.WHEN,
    "otherwise": TokenKind.OTHERWISE,
    "do": TokenKind.DO,
    "end": TokenKind.END,
    "while": TokenKind.WHILE,
    "repeat": TokenKind.REPEAT,
    "times": TokenKind.TIMES,
    "break": TokenKind.BREAK,
    "continue": TokenKind.CONTINUE,
    "fn": TokenKind.FN,
    "return": TokenKind.RETURN,
    "and": TokenKind.AND,
    "or": TokenKind.OR,
    "not": TokenKind.NOT,
}

_TWO_CHAR_SYMBOLS = {
    ":=": TokenKind.ASSIGN,
    "==": TokenKind.EQ,
    "!=": TokenKind.NE,
    "<=": TokenKind.LE,
    ">=": TokenKind.GE,
    "//": TokenKind.FLOOR_DIV,
}

_ONE_CHAR_SYMBOLS = {
    "<": TokenKind.LT,
    ">": TokenKind.GT,
    "+": TokenKind.PLUS,
    "-": TokenKind.MINUS,
    "*": TokenKind.STAR,
    "/": TokenKind.SLASH,
    "%": TokenKind.PERCENT,
    "(": TokenKind.LPAREN,
    ")": TokenKind.RPAREN,
    "[": TokenKind.LBRACKET,
    "]": TokenKind.RBRACKET,
    "{": TokenKind.LBRACE,
    "}": TokenKind.RBRACE,
    ",": TokenKind.COMMA,
    ":": TokenKind.COLON,
    ".": TokenKind.DOT,
}


def _is_name_start(char: str) -> bool:
    """按 §3.1 限制名称首字符，避免宿主 Unicode 字母规则扩大文法。"""
    return "a" <= char <= "z" or "A" <= char <= "Z" or char == "_"


def _is_digit(char: str) -> bool:
    """仅识别 ASCII 十进制数字。"""
    return "0" <= char <= "9"


class Lexer:
    """扫描已规范化的源码，每次 tokenize 都从源码起点开始。"""

    def __init__(self, source: SourceText) -> None:
        self._source = source
        self._reset()

    def tokenize(self) -> list[Token]:
        """扫描空白、名称与符号，后续卡将增加字面量和逻辑行。"""
        self._reset()
        tokens = []
        while (char := self._peek()):
            start = self._position()
            if char in " \t":
                self._advance()
            elif _is_name_start(char):
                tokens.append(self._scan_name(start))
            else:
                tokens.append(self._scan_symbol(start))
        tokens.append(self._token(TokenKind.EOF, self._position()))
        return tokens

    def _scan_name(self, start: SourcePosition) -> Token:
        """读完名称后判断关键字，保留词的前缀可以出现在普通标识符中。"""
        self._advance()
        while _is_name_start(char := self._peek()) or _is_digit(char):
            self._advance()
        name = self._source.text[start.offset:self._offset]
        kind = _KEYWORDS.get(name, TokenKind.IDENT)
        return self._token(kind, start, name if kind is TokenKind.IDENT else None)

    def _scan_symbol(self, start: SourcePosition) -> Token:
        """按 §3.2 先尝试双字符拼写，非法字符以其范围报错。"""
        char = self._advance()
        kind = _TWO_CHAR_SYMBOLS.get(char + self._peek())
        if kind is not None:
            self._advance()
        else:
            kind = _ONE_CHAR_SYMBOLS.get(char)
            if kind is None:
                raise WyjError(
                    ErrorCode.LEX, f"unexpected character {char!r}", self._span(start)
                )
        return self._token(kind, start)

    def _reset(self) -> None:
        """回到源码首字符，清除上一次扫描的位置。"""
        self._offset = 0
        self._line = 1
        self._column = 1

    def _peek(self, ahead: int = 0) -> str:
        """查看当前或后续字符而不推进游标，末尾返回空字符串。"""
        index = self._offset + ahead
        text = self._source.text
        return text[index] if index < len(text) else ""

    def _advance(self) -> str:
        """消费一个 Unicode 码点，LF 换行，制表符仅推进一列。"""
        char = self._peek()
        if char:
            self._offset += 1
            if char == "\n":
                self._line += 1
                self._column = 1
            else:
                self._column += 1
        return char

    def _position(self) -> SourcePosition:
        """在下一个待读字符的位置创建快照。"""
        return SourcePosition(self._offset, self._line, self._column)

    def _span(self, start: SourcePosition) -> SourceSpan:
        """以当前游标作为区间的右边界。"""
        return SourceSpan(self._source.filename, start, self._position())

    def _token(
        self,
        kind: TokenKind,
        start: SourcePosition,
        value: int | float | str | None = None,
    ) -> Token:
        """用实际消费的源码片段和位置构造 Token。"""
        lexeme = self._source.text[start.offset:self._offset]
        return Token(kind, lexeme, value, self._span(start))
