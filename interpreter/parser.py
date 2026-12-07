"""以递归下降方式消费 Lexer Token，构造 LANGUAGE.md §12 的 AST。

语法错误在意外 Token 上用源区间报告；静态上下文由独立检查器处理。
"""

from collections.abc import Sequence

from .ast_nodes import Program
from .errors import ErrorCode, WyjError
from .source_positions import SourceSpan
from .tokens import Token, TokenKind


def _cover(first: SourceSpan, last: SourceSpan) -> SourceSpan:
    """合并同一源码中按顺序排列的首尾区间。"""
    return SourceSpan(first.filename, first.start, last.end)


class Parser:
    """从具有唯一末尾 EOF 的 Lexer Token 序列创建语法分析器。"""

    def __init__(self, tokens: Sequence[Token]) -> None:
        self._tokens = tuple(tokens)
        self._index = 0

        # EOF 是窥看和终止的共同哨兵。拒绝位于序列内部的 EOF，
        # 防止调用方传入的不完整序列掩盖后续 Token。
        for token in self._tokens[:-1]:
            if token.kind is TokenKind.EOF:
                raise WyjError(ErrorCode.SYNTAX, "unexpected EOF before end of token stream", token.span)
        if not self._tokens or self._tokens[-1].kind is not TokenKind.EOF:
            last = self._tokens[-1].span if self._tokens else None
            end = SourceSpan(last.filename, last.end, last.end) if last is not None else None
            raise WyjError(ErrorCode.SYNTAX, "token stream is missing EOF", end)

    def parse(self) -> Program:
        """从头解析空程序与空行，普通语句由后续任务卡接入。"""
        self._index = 0
        start = self._peek().span
        while self._match(TokenKind.NEWLINE) is not None:
            pass
        end = self._expect(TokenKind.EOF).span
        return Program([], span=_cover(start, end))

    def _peek(self, ahead: int = 0) -> Token:
        """查看当前位置或后续 Token，越过已消费的 EOF 时仍返回末尾哨兵。"""
        index = min(self._index + ahead, len(self._tokens) - 1)
        return self._tokens[index]

    def _advance(self) -> Token:
        """消费当前 Token，EOF 消费一次后游标停在序列末尾。"""
        token = self._peek()
        if self._index < len(self._tokens):
            self._index += 1
        return token

    def _match(self, *kinds: TokenKind) -> Token | None:
        """只在类别匹配时推进游标，供可选和重复产生式使用。"""
        if self._peek().kind in kinds:
            return self._advance()
        return None

    def _expect(self, kind: TokenKind, description: str | None = None) -> Token:
        """消费必需的 Token，在意外符号或 EOF 的位置报告语法错误。"""
        token = self._match(kind)
        if token is None:
            raise self._expected(description or kind.name)
        return token

    def _expected(self, description: str) -> WyjError:
        """用下一 Token 的拼写及区间构造诊断。"""
        token = self._peek()
        actual = {
            TokenKind.EOF: "end of input",
            TokenKind.NEWLINE: "end of line",
        }.get(token.kind, repr(token.lexeme))
        return WyjError(
            ErrorCode.SYNTAX, f"expected {description}, found {actual}", token.span
        )
