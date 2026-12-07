"""以递归下降方式消费 Lexer Token，构造 LANGUAGE.md §12 的 AST。

语法错误在意外 Token 上用源区间报告；静态上下文由独立检查器处理。
"""

from collections.abc import Callable, Sequence

from . import ast_nodes as ast
from .errors import ErrorCode, WyjError
from .source_positions import SourceSpan
from .tokens import Token, TokenKind


_COMPARISONS = (
    TokenKind.EQ, TokenKind.NE, TokenKind.LT, TokenKind.LE, TokenKind.GT, TokenKind.GE,
)
_KEYWORD_VALUES = {TokenKind.TRUE: True, TokenKind.FALSE: False, TokenKind.NULL: None}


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

    def parse(self) -> ast.Program:
        """按 §12 解析程序，逐条消费逻辑行并验证尾部唯一 EOF。"""
        return self._parse_from_start(self._program)

    def parse_expression(self) -> ast.Expr:
        """为开发检查解析单个逻辑行表达式，含两侧空行并完整消费 EOF。"""
        return self._parse_from_start(self._expression_line)

    def _parse_from_start[T](self, read: Callable[[], T]) -> T:
        """重置入口的游标，按 §13.2 映射宿主递归资源上限。"""
        self._index = 0
        try:
            return read()
        except RecursionError as error:
            raise WyjError(
                ErrorCode.RESOURCE, "parser nesting exceeds host recursion limit", self._peek().span
            ) from error

    def _program(self) -> ast.Program:
        """消费 program 产生式，复合语句也需要终止逻辑行。"""
        start = self._peek().span
        items: list[ast.Stmt | ast.FunctionDef] = []
        self._skip_newlines()
        while self._peek().kind is not TokenKind.EOF:
            items.append(self._top_item())
            self._finish_line()
        end = self._expect(TokenKind.EOF).span
        return ast.Program(items, span=_cover(start, end))

    def _expression_line(self) -> ast.Expr:
        """验证表达式的行终止与 EOF，拒绝多余输入。"""
        self._skip_newlines()
        expression = self._expression()
        self._expect(TokenKind.NEWLINE, "end of the expression line")
        self._skip_newlines()
        self._expect(TokenKind.EOF)
        return expression

    def _skip_newlines(self) -> None:
        """在产生式允许空行的边界消费连续 NEWLINE。"""
        while self._match(TokenKind.NEWLINE) is not None:
            pass

    def _finish_line(self) -> None:
        """要求当前语句有逻辑行结束符，再跳过可选空行。"""
        self._expect(TokenKind.NEWLINE, "end of the statement line")
        self._skip_newlines()

    def _top_item(self) -> ast.FunctionDef | ast.Stmt:
        """仅顶层入口接受 fn，普通语句及块内入口不支持函数定义。"""
        keyword = self._match(TokenKind.FN)
        if keyword is None:
            return self._statement()
        name = self._read_name("a function name after fn")
        self._expect(TokenKind.LPAREN, "'(' after the function name")
        parameters, _ = self._comma_list(self._read_name, TokenKind.RPAREN)
        body, end = self._closed_block()
        return ast.FunctionDef(name, parameters, body, span=_cover(keyword.span, end.span))

    def _statement(self) -> ast.Stmt:
        """按 §12 选择语句产生式，标识符起始由后继 Token 分流。"""
        if (keyword := self._match(TokenKind.LET)) is not None:
            name = self._read_name("a variable name after let")
            self._expect(TokenKind.ASSIGN, "':=' after the variable name")
            initializer = self._expression()
            return ast.Declaration(name, initializer, span=_cover(keyword.span, initializer.span))
        if (keyword := self._match(TokenKind.WHEN)) is not None:
            return self._when(keyword)
        if (keyword := self._match(TokenKind.WHILE)) is not None:
            condition = self._expression()
            body, end = self._closed_block()
            return ast.While(condition, body, span=_cover(keyword.span, end.span))
        if (keyword := self._match(TokenKind.REPEAT)) is not None:
            count = self._expression()
            self._expect(TokenKind.TIMES, "'times' after the repeat count")
            body, end = self._closed_block()
            return ast.Repeat(count, body, span=_cover(keyword.span, end.span))
        if (keyword := self._match(TokenKind.RETURN)) is not None:
            return self._return_statement(keyword)
        if (keyword := self._match(TokenKind.BREAK)) is not None:
            return ast.Break(span=keyword.span)
        if (keyword := self._match(TokenKind.CONTINUE)) is not None:
            return ast.Continue(span=keyword.span)

        name = self._read_name("a statement")
        if self._peek().kind is TokenKind.LPAREN:
            call = self._call(name)
            return ast.CallStatement(call, span=call.span)

        suffixes = self._access_suffixes()
        target_end = suffixes[-1].span if suffixes else name.span
        target = ast.AssignmentTarget(name, suffixes, span=_cover(name.span, target_end))
        self._expect(TokenKind.ASSIGN, "':=' after the assignment target")
        value = self._expression()
        return ast.Assignment(target, value, span=_cover(name.span, value.span))

    def _return_statement(self, keyword: Token) -> ast.Return:
        """逻辑行结束时允许裸 return，合法出现的位置交静态检查。"""
        if self._peek().kind is TokenKind.NEWLINE:
            return ast.Return(None, span=keyword.span)
        value = self._expression()
        return ast.Return(value, span=_cover(keyword.span, value.span))

    def _when(self, keyword: Token) -> ast.When:
        """解析有序分支，otherwise when 与独立 otherwise 共用外层 end。"""
        branches = [self._conditional_branch(keyword)]
        otherwise = None
        while (next_branch := self._match(TokenKind.OTHERWISE)) is not None:
            if self._match(TokenKind.WHEN) is not None:
                branches.append(self._conditional_branch(next_branch))
            else:
                self._finish_line()
                otherwise = self._block(TokenKind.END)
                break
        end = self._expect(TokenKind.END, "'end' for the when statement")
        return ast.When(branches, otherwise, span=_cover(keyword.span, end.span))

    def _conditional_branch(self, keyword: Token) -> ast.ConditionalBranch:
        """分支块可在下一分支或整个 when 的结束处停止。"""
        condition = self._expression()
        self._start_block()
        body = self._block(TokenKind.OTHERWISE, TokenKind.END)
        return ast.ConditionalBranch(condition, body, span=_cover(keyword.span, body.span))

    def _start_block(self) -> None:
        """按 §2.2 要求 do 后结束逻辑行。"""
        self._expect(TokenKind.DO, "'do' before the block")
        self._finish_line()

    def _closed_block(self) -> tuple[ast.Block, Token]:
        """解析由 do 和 end 包围的块，适用于只允许 end 的构造。"""
        self._start_block()
        body = self._block(TokenKind.END)
        return body, self._expect(TokenKind.END, "'end' for the block")

    def _block(self, *terminators: TokenKind) -> ast.Block:
        """只停在当前构造允许的边界，结束符由该构造的外层方法消费。"""
        statements: list[ast.Stmt] = []
        while (kind := self._peek().kind) not in terminators:
            if kind in (TokenKind.EOF, TokenKind.OTHERWISE, TokenKind.END):
                expected = " or ".join(repr(item.name.lower()) for item in terminators)
                raise self._expected(expected)
            statements.append(self._statement())
            self._finish_line()
        if statements:
            span = _cover(statements[0].span, statements[-1].span)
        else:
            boundary = self._peek().span
            span = SourceSpan(boundary.filename, boundary.start, boundary.start)
        return ast.Block(statements, span=span)

    def _expression(self) -> ast.Expr:
        """从 §12 优先级最低的 or 层进入，紧绑定的运算先在内层构树。"""
        return self._left_associative(self._and_expr, TokenKind.OR)

    def _and_expr(self) -> ast.Expr:
        return self._left_associative(self._not_expr, TokenKind.AND)

    def _not_expr(self) -> ast.Expr:
        """递归接收多个 not，比较作为更紧绑定的操作数。"""
        operator = self._match(TokenKind.NOT)
        if operator is None:
            return self._comparison()
        operand = self._not_expr()
        return ast.Unary(operator, operand, span=_cover(operator.span, operand.span))

    def _comparison(self) -> ast.Expr:
        """比较层只匹配一个比较符，指向非法链式比较的下一个运算符。"""
        left = self._additive()
        operator = self._match(*_COMPARISONS)
        if operator is None:
            return left
        right = self._additive()
        if self._peek().kind in _COMPARISONS:
            raise self._expected("a single comparison")
        return ast.Binary(left, operator, right, span=_cover(left.span, right.span))

    def _additive(self) -> ast.Expr:
        return self._left_associative(self._multiplicative, TokenKind.PLUS, TokenKind.MINUS)

    def _multiplicative(self) -> ast.Expr:
        return self._left_associative(
            self._unary, TokenKind.STAR, TokenKind.SLASH, TokenKind.FLOOR_DIV, TokenKind.PERCENT
        )

    def _left_associative(
        self, operand: Callable[[], ast.Expr], *operators: TokenKind
    ) -> ast.Expr:
        """用已构造的树作为下一次左操作数，使同层运算从左往右结合。"""
        result = operand()
        while (operator := self._match(*operators)) is not None:
            right = operand()
            result = ast.Binary(result, operator, right, span=_cover(result.span, right.span))
        return result

    def _unary(self) -> ast.Expr:
        """一元负号向右递归。访问后缀在其操作数内，比负号结合更紧。"""
        operator = self._match(TokenKind.MINUS)
        if operator is None:
            return self._postfix()
        operand = self._unary()
        return ast.Unary(operator, operand, span=_cover(operator.span, operand.span))

    def _postfix(self) -> ast.Expr:
        """保留基础值，以及附加于它的有序下标和字段访问。"""
        base = self._primary()
        suffixes = self._access_suffixes()
        if not suffixes:
            return base
        return ast.Access(base, suffixes, span=_cover(base.span, suffixes[-1].span))

    def _access_suffixes(self) -> list[ast.IndexAccess | ast.FieldAccess]:
        """按 §12 消费访问序列，供表达式与后续赋值目标共用。"""
        suffixes: list[ast.IndexAccess | ast.FieldAccess] = []
        while (prefix := self._match(TokenKind.LBRACKET, TokenKind.DOT)) is not None:
            if prefix.kind is TokenKind.LBRACKET:
                index = self._expression()
                close = self._expect(TokenKind.RBRACKET, "']'")
                suffixes.append(ast.IndexAccess(index, span=_cover(prefix.span, close.span)))
            else:
                name = self._read_name("a field name")
                suffixes.append(ast.FieldAccess(name, span=_cover(prefix.span, name.span)))
        return suffixes

    def _primary(self) -> ast.Expr:
        """解析标量、括号、容器字面量和仅由名称发起的调用。"""
        token = self._peek()
        if token.kind in _KEYWORD_VALUES:
            self._advance()
            return ast.Literal(_KEYWORD_VALUES[token.kind], span=token.span)
        if token.kind in (TokenKind.INTEGER, TokenKind.FLOAT, TokenKind.STRING):
            self._advance()
            return ast.Literal(token.value, span=token.span)
        if token.kind is TokenKind.IDENT:
            name = self._read_name()
            if self._peek().kind is TokenKind.LPAREN:
                return self._call(name)
            return name
        if self._match(TokenKind.LPAREN) is not None:
            expression = self._expression()
            close = self._expect(TokenKind.RPAREN, "')'")
            return ast.Group(expression, span=_cover(token.span, close.span))
        if self._match(TokenKind.LBRACKET) is not None:
            elements, close = self._comma_list(self._expression, TokenKind.RBRACKET, allow_trailing=True)
            return ast.ArrayLiteral(elements, span=_cover(token.span, close.span))
        if self._match(TokenKind.RECORD) is not None:
            self._expect(TokenKind.LBRACE, "'{' after record")
            fields, close = self._comma_list(self._record_field, TokenKind.RBRACE, allow_trailing=True)
            return ast.RecordLiteral(fields, span=_cover(token.span, close.span))
        raise self._expected("an expression")

    def _read_name(self, description: str = "a name") -> ast.Name:
        """保存 IDENT 的文本及区间，保留内置名称给静态检查决定。"""
        token = self._expect(TokenKind.IDENT, description)
        return ast.Name(token.lexeme, span=token.span)

    def _record_field(self) -> ast.RecordField:
        """解析单个字段，保留重复字段供后续检查，避免覆盖前一项。"""
        name = self._read_name("a record field name")
        self._expect(TokenKind.COLON, "':' after record field name")
        value = self._expression()
        return ast.RecordField(name, value, span=_cover(name.span, value.span))

    def _call(self, name: ast.Name) -> ast.Call:
        """仅接受名称作为调用起点，调用的括号不属于通用访问后缀。"""
        self._expect(TokenKind.LPAREN, "'('")
        arguments, close = self._comma_list(self._expression, TokenKind.RPAREN)
        return ast.Call(name, arguments, span=_cover(name.span, close.span))

    def _comma_list[T](
        self, read_item: Callable[[], T], closing: TokenKind, *, allow_trailing: bool = False
    ) -> tuple[list[T], Token]:
        """读取可为空的逗号列表并消费闭合符。

        按 §12，只有数组和记录可在逗号后立即结束；函数实参及形参都要再消费一项。
        """
        items: list[T] = []
        if (close := self._match(closing)) is not None:
            return items, close
        while True:
            items.append(read_item())
            if (close := self._match(closing)) is not None:
                return items, close
            self._expect(TokenKind.COMMA, f"a comma or {closing.name}")
            if allow_trailing and (close := self._match(closing)) is not None:
                return items, close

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
