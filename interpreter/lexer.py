"""从规范化的 SourceText 扫描 Token，参照 LANGUAGE.md §3。

此处维护物理行列和字符游标。源文件 I/O 由 source 模块处理。
"""

from .errors import ErrorCode, WyjError
from .source import SourceText
from .source_positions import SourcePosition, SourceSpan
from .tokens import Token, TokenKind


class Lexer:
    """扫描已规范化的源码，每次 tokenize 都从源码起点开始。"""

    def __init__(self, source: SourceText) -> None:
        self._source = source
        self._reset()

    def tokenize(self) -> list[Token]:
        """扫描当前支持的空白输入，其他字符给出未实现的词法诊断。"""
        self._reset()
        while (char := self._peek()):
            start = self._position()
            self._advance()
            if char not in " \t":
                raise WyjError(
                    ErrorCode.LEX,
                    f"scanner does not yet support {char!r}",
                    self._span(start),
                )
        return [self._token(TokenKind.EOF, self._position())]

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
