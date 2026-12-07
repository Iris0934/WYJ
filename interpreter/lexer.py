"""从规范化的 SourceText 扫描 Token，参照 LANGUAGE.md §3。

此处维护物理行列和字符游标。源文件 I/O 由 source 模块处理。
"""

from math import isfinite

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

_STRING_ESCAPES = {
    "n": "\n",
    "r": "\r",
    "t": "\t",
    '"': '"',
    "\\": "\\",
}

_BRACKET_PAIRS = {"(": ")", "[": "]", "{": "}"}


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
        """生成完整 Token 流，以 EOF 结束，词法或括号错误抛出 WyjError。"""
        self._reset()
        tokens: list[Token] = []
        brackets: list[Token] = []
        while (char := self._peek()):
            if char in " \t":
                self._advance()
                continue
            if char == "\n":
                start = self._position()
                self._advance()
                # 按 §2.2 和 §3.3 保留物理位置，只有栈空时产生逻辑边界。
                if not brackets:
                    tokens.append(self._token(TokenKind.NEWLINE, start))
                continue
            if char == "#":
                self._skip_comment()
                continue

            start = self._position()
            if char == '"':
                token = self._scan_string(start)
            elif _is_name_start(char):
                token = self._scan_name(start)
            elif _is_digit(char):
                token = self._scan_number(start)
            else:
                token = self._scan_symbol(start)
                self._track_brackets(token, brackets)
            tokens.append(token)

        if brackets:
            opening = brackets[-1]
            expected = _BRACKET_PAIRS[opening.lexeme]
            raise WyjError(
                ErrorCode.SYNTAX,
                f"unclosed bracket {opening.lexeme!r}; expected {expected!r}",
                opening.span,
            )
        end = self._position()
        # 非空逻辑行缺少末尾 LF 时才补边界，补出的 Token 不移动源码位置。
        if tokens and tokens[-1].kind is not TokenKind.NEWLINE:
            tokens.append(self._token(TokenKind.NEWLINE, end))
        tokens.append(self._token(TokenKind.EOF, end))
        return tokens

    def _skip_comment(self) -> None:
        """跳过行注释，保留 LF 供主扫描循环决定是否生成 NEWLINE。"""
        while self._peek() not in ("", "\n"):
            self._advance()

    def _track_brackets(self, token: Token, brackets: list[Token]) -> None:
        """记录开括号并检查类型配对，§3.3 的配对失败归语法错误。"""
        char = token.lexeme
        if char in _BRACKET_PAIRS:
            brackets.append(token)
        elif char in _BRACKET_PAIRS.values():
            if not brackets:
                raise WyjError(ErrorCode.SYNTAX, f"unexpected bracket {char!r}", token.span)
            expected = _BRACKET_PAIRS[brackets[-1].lexeme]
            if char != expected:
                raise WyjError(
                    ErrorCode.SYNTAX, f"expected {expected!r}, got {char!r}", token.span
                )
            brackets.pop()

    def _scan_string(self, start: SourcePosition) -> Token:
        """按 §3.2–3.4 保留词素并解码值，双引号内字符独立于外层扫描。"""
        if self._source.text.startswith('"""', self._offset):
            for _ in range(3):
                self._advance()
            raise WyjError(
                ErrorCode.LEX, "triple-quoted strings are not supported", self._span(start)
            )
        self._advance()
        parts = []
        while (char := self._peek()) not in ("", "\n"):
            if char == '"':
                self._advance()
                return self._token(TokenKind.STRING, start, "".join(parts))
            if char == "\\":
                parts.append(self._scan_escape(self._position()))
            else:
                parts.append(self._advance())

        message = "newline in string literal" if char == "\n" else "unterminated string literal"
        raise WyjError(ErrorCode.LEX, message, self._span(start))

    def _scan_escape(self, start: SourcePosition) -> str:
        """只识别 §3.4 的五种转义，错误从反斜杠开始定位。"""
        self._advance()
        char = self._peek()
        if char in ("", "\n"):
            raise WyjError(ErrorCode.LEX, "incomplete string escape", self._span(start))
        self._advance()
        replacement = _STRING_ESCAPES.get(char)
        if replacement is None:
            raise WyjError(
                ErrorCode.LEX, f"unknown string escape: {char!r}", self._span(start)
            )
        return replacement

    def _scan_name(self, start: SourcePosition) -> Token:
        """读完名称后判断关键字，保留词的前缀可以出现在普通标识符中。"""
        self._advance()
        while _is_name_start(char := self._peek()) or _is_digit(char):
            self._advance()
        name = self._source.text[start.offset:self._offset]
        kind = _KEYWORDS.get(name, TokenKind.IDENT)
        return self._token(kind, start, name if kind is TokenKind.IDENT else None)

    def _scan_number(self, start: SourcePosition) -> Token:
        """按 §3.2–3.3 消费十进制数字，再按 §4.2 检查转换结果。"""
        self._scan_digits()
        floating = False
        # 只有点后紧跟 ASCII 数字时才消费小数点，确保字段访问保留点号。
        if self._peek() == "." and _is_digit(self._peek(1)):
            floating = True
            self._advance()
            self._scan_digits()
        if self._peek() in ("e", "E"):
            floating = True
            self._advance()
            if self._peek() in ("+", "-"):
                self._advance()
            if not _is_digit(self._peek()):
                raise WyjError(
                    ErrorCode.LEX, "exponent requires a digit", self._span(start)
                )
            self._scan_digits()
        if _is_name_start(self._peek()):
            self._advance()
            raise WyjError(ErrorCode.LEX, "invalid numeric suffix", self._span(start))

        lexeme = self._source.text[start.offset:self._offset]
        try:
            value = float(lexeme) if floating else int(lexeme, 10)
        except MemoryError as error:
            raise WyjError(
                ErrorCode.RESOURCE,
                "insufficient memory to convert numeric literal",
                self._span(start),
            ) from error
        except ValueError as error:
            # 整数拼写已确认，int 的 ValueError 来自宿主十进制转换限制。
            # 合法浮点拼写不应出现 ValueError；保留异常供定位内部缺陷。
            if floating:
                raise
            raise WyjError(
                ErrorCode.RESOURCE,
                "integer literal exceeds conversion limit",
                self._span(start),
            ) from error
        if floating and not isfinite(value):
            raise WyjError(ErrorCode.LEX, "non-finite float literal", self._span(start))
        kind = TokenKind.FLOAT if floating else TokenKind.INTEGER
        return self._token(kind, start, value)

    def _scan_digits(self) -> None:
        """消费连续的 ASCII 十进制数字。"""
        while _is_digit(self._peek()):
            self._advance()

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
