"""沿 AST 执行 WYJ 表达式，遵循 LANGUAGE.md §4、§6 的运算规则。

名称通过 Environment 查找，Token 提供运算符类别和诊断位置。
"""

from operator import add, floordiv, mod, mul, sub, truediv

from . import ast_nodes as ast
from .environment import Environment
from .errors import ErrorCode, WyjError
from .tokens import Token, TokenKind
from .values import Value, is_number, type_name, validate_value


_ARITHMETIC = {
    TokenKind.PLUS: add,
    TokenKind.MINUS: sub,
    TokenKind.STAR: mul,
    TokenKind.SLASH: truediv,
    TokenKind.FLOOR_DIV: floordiv,
    TokenKind.PERCENT: mod,
}
_INTEGER_ONLY = (TokenKind.FLOOR_DIV, TokenKind.PERCENT)
_DIVISION = (TokenKind.SLASH, *_INTEGER_ONLY)


def _arithmetic(operator: Token, left: Value, right: Value) -> Value:
    """在两个操作数求值后执行算术，按 §6.2–6.4 约束类型及范围。"""
    kind = operator.kind
    if kind is TokenKind.PLUS and type(left) is str and type(right) is str:
        return left + right
    if kind in _INTEGER_ONLY:
        valid = type(left) is int and type(right) is int
    else:
        valid = is_number(left) and is_number(right)
    if not valid:
        raise WyjError(
            ErrorCode.TYPE,
            f"operator {operator.lexeme!r} does not accept {type_name(left)} and {type_name(right)}",
            operator.span,
        )
    if kind in _DIVISION and right == 0:
        raise WyjError(ErrorCode.ZERO, "division by zero", operator.span)
    try:
        # 遵循 §6.4 的宿主混合运算，不预先把纯整数操作数转成 Float。
        result = _ARITHMETIC[kind](left, right)
    except OverflowError as error:
        raise WyjError(ErrorCode.RANGE, "float arithmetic overflow", operator.span) from error
    return validate_value(result, operator.span)


class Interpreter:
    """通过 AST 求值，在运行边界把宿主资源异常映射为 WYJ 诊断。"""

    def _evaluate(self, expr: ast.Expr, env: Environment) -> Value:
        """在指定环境求值；语言诊断向调用者传播。"""
        try:
            return self._evaluate_node(expr, env)
        except (MemoryError, RecursionError) as error:
            raise WyjError(
                ErrorCode.RESOURCE, "expression exceeds host resources", expr.span
            ) from error

    def _evaluate_node(self, expr: ast.Expr, env: Environment) -> Value:
        """按 AST 节点分派，子表达式在实际需要时求值。"""
        match expr:
            case ast.Literal(value=value):
                return validate_value(value, expr.span)
            case ast.Name(text=name):
                return env.lookup(name, expr.span)
            case ast.Group(expression=inner):
                return self._evaluate(inner, env)
            case ast.Unary(operator=operator, operand=operand) if operator.kind is TokenKind.MINUS:
                value = self._evaluate(operand, env)
                if not is_number(value):
                    raise WyjError(
                        ErrorCode.TYPE, f"unary '-' does not accept {type_name(value)}", operator.span
                    )
                return -value
            case ast.Binary():
                return self._evaluate_binary(expr, env)
            case _:
                raise TypeError(f"unsupported expression node: {type(expr).__name__}")

    def _evaluate_binary(self, expr: ast.Binary, env: Environment) -> Value:
        """用显式栈处理左结合链，保持 §6.3 的左、右、运算顺序。"""
        pending: list[ast.Binary] = []
        node: ast.Expr = expr
        while isinstance(node, ast.Binary):
            pending.append(node)
            node = node.left
        left = self._evaluate(node, env)
        for binary in reversed(pending):
            left = self._evaluate_infix(binary, left, env)
        return left

    def _evaluate_infix(self, expr: ast.Binary, left: Value, env: Environment) -> Value:
        """左侧已求值，普通二元运算在右侧求值成功后才检查类型。"""
        right = self._evaluate(expr.right, env)
        return _arithmetic(expr.operator, left, right)
