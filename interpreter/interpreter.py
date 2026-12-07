"""沿已检查的 AST 执行基础 WYJ 脚本，遵循 LANGUAGE.md §4–11。

变量通过 Environment 查找，内置调用通过共享签名和处理表分派。
"""

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from operator import add, floordiv, ge, gt, le, lt, mod, mul, sub, truediv
from typing import TextIO

from . import ast_nodes as ast
from .builtin_functions import BUILTIN_FUNCTIONS
from .builtin_signatures import BUILTIN_ARITIES
from .environment import Environment
from .errors import ErrorCode, WyjError
from .source_positions import SourceSpan
from .tokens import Token, TokenKind
from .values import (
    Value,
    check_array_index,
    is_number,
    require_array,
    require_boolean,
    type_name,
    validate_value,
)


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
_ORDERING = {TokenKind.LT: lt, TokenKind.LE: le, TokenKind.GT: gt, TokenKind.GE: ge}

type AccessSuffix = ast.IndexAccess | ast.FieldAccess
type AccessLocation = tuple[list[Value], int] | tuple[dict[str, Value], str]
type CapturedTarget = Callable[[Value], None]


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


def _equal(left: Value, right: Value) -> bool:
    """按 §4.1 和 §6 判断相等，复合对象只比较身份，允许有环引用。"""
    if is_number(left) and is_number(right):
        return left == right
    if type(left) is not type(right):
        return False
    if type(left) in (list, dict):
        return left is right
    return left == right


def _compare(operator: Token, left: Value, right: Value) -> bool:
    """有序比较只接受数值，保留混合比较中的整数精度。"""
    kind = operator.kind
    if kind is TokenKind.EQ:
        return _equal(left, right)
    if kind is TokenKind.NE:
        return not _equal(left, right)
    if not (is_number(left) and is_number(right)):
        raise WyjError(
            ErrorCode.TYPE,
            f"operator {operator.lexeme!r} requires numeric operands",
            operator.span,
        )
    return _ORDERING[kind](left, right)


class _BreakLoop(Exception):
    """表示退出最近循环的内部跳转，不是用户诊断。"""


class _ContinueLoop(Exception):
    """表示跳过最近循环当前轮剩余语句的内部跳转。"""


class _ReturnFromCall(Exception):
    """携带返回值，穿过分支与循环，直达本次函数调用边界。"""

    def __init__(self, value: Value) -> None:
        super().__init__()
        self.value = value


@dataclass(slots=True)
class _RunContext:
    """保存一次脚本运行的全局环境与预注册的用户函数。"""

    global_env: Environment
    functions: dict[str, ast.FunctionDef]


class Interpreter:
    """持有注入的 I/O，每次 run 创建独立的全局环境和函数表。"""

    def __init__(self, *, stdin: TextIO, stdout: TextIO) -> None:
        self._stdin = stdin
        self._stdout = stdout
        self._context: _RunContext | None = None

    def run(self, program: ast.Program) -> None:
        """注册已通过静态检查的顶层函数，再按源码顺序执行语句。"""
        env = Environment()
        functions = {
            item.name.text: item for item in program.items if isinstance(item, ast.FunctionDef)
        }
        previous = self._context
        self._context = _RunContext(env, functions)
        try:
            for item in program.items:
                if isinstance(item, ast.FunctionDef):
                    continue
                try:
                    self._execute(item, env)
                except (MemoryError, RecursionError) as error:
                    raise WyjError(
                        ErrorCode.RESOURCE, "statement exceeds host resources", item.span
                    ) from error
        finally:
            # 无论成功还是诊断退出，都释放本次运行持有的环境和函数表。
            self._context = previous

    def _execute(self, stmt: ast.Stmt, env: Environment) -> None:
        """执行一条语句，在初始化成功或目标可写后才更新绑定或对象。"""
        match stmt:
            case ast.Declaration(name=name, initializer=initializer):
                # §5.2 规定旧绑定在初始化期间仍可读，失败也保留原绑定。
                value = self._evaluate(initializer, env)
                env.define(name.text, value)
            case ast.Assignment(target=target, value=expr):
                write = self._capture_target(target, env)
                write(self._evaluate(expr, env))
            case ast.CallStatement(call=call):
                self._evaluate(call, env)
            case ast.When():
                self._execute_when(stmt, env)
            case ast.While():
                self._execute_while(stmt, env)
            case ast.Repeat():
                self._execute_repeat(stmt, env)
            case ast.Break():
                raise _BreakLoop()
            case ast.Continue():
                raise _ContinueLoop()
            case ast.Return(value=expr):
                value = None if expr is None else self._evaluate(expr, env)
                raise _ReturnFromCall(value)
            case _:
                raise TypeError(f"unsupported statement node: {type(stmt).__name__}")

    def _execute_block(self, block: ast.Block, env: Environment) -> None:
        """顺序执行块内语句，沿用当前环境（§5.2、§9.5）。"""
        for stmt in block.statements:
            self._execute(stmt, env)

    def _execute_when(self, stmt: ast.When, env: Environment) -> None:
        """按 §9.1 查找首个成立分支，只执行选中的语句块。"""
        for branch in stmt.branches:
            value = self._evaluate(branch.condition, env)
            if require_boolean(value, branch.condition.span, "when condition"):
                self._execute_block(branch.body, env)
                return
        if stmt.otherwise is not None:
            self._execute_block(stmt.otherwise, env)

    def _execute_while(self, stmt: ast.While, env: Environment) -> None:
        """每轮之前重新求值和检查 Boolean 条件（§9.2、§9.5）。"""
        condition = stmt.condition
        while require_boolean(self._evaluate(condition, env), condition.span, "while condition"):
            if not self._execute_iteration(stmt.body, env):
                break

    def _execute_repeat(self, stmt: ast.Repeat, env: Environment) -> None:
        """进入时固定非负 Integer 次数，循环体沿用当前环境（§9.3）。"""
        count = self._evaluate(stmt.count, env)
        if type(count) is not int:
            raise WyjError(ErrorCode.TYPE, "repeat count requires Integer", stmt.count.span)
        if count < 0:
            raise WyjError(ErrorCode.RANGE, "repeat count cannot be negative", stmt.count.span)
        for _ in range(count):
            if not self._execute_iteration(stmt.body, env):
                break

    def _execute_iteration(self, body: ast.Block, env: Environment) -> bool:
        """只接住本轮循环跳转；True 表示继续循环的下一轮检查。"""
        try:
            self._execute_block(body, env)
        except _BreakLoop:
            return False
        except _ContinueLoop:
            # continue 后 while 重算条件，repeat 则继续消耗下一轮。
            pass
        return True

    def _capture_target(self, target: ast.AssignmentTarget, env: Environment) -> CapturedTarget:
        """按 §5.4 检查并捕获左值，返回只对该位置写入的函数。"""
        name = target.name
        if not target.suffixes:
            binding_env = env.resolve(name.text, name.span)
            return lambda value: binding_env.define(name.text, value)

        base = env.lookup(name.text, name.span)
        parent = self._read_access(base, target.suffixes[:-1], env)
        last = target.suffixes[-1]
        container, key = self._access_location(parent, last, env)

        def write(value: Value) -> None:
            # 右侧可能重绑定名称或缩短数组。只复查原容器的下标，
            # 不回头读取名称，也不再次执行目标里的下标表达式。
            if type(container) is list:
                check_array_index(container, key, last.span)
            container[key] = value

        return write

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
            case ast.Unary(operator=operator, operand=operand):
                value = self._evaluate(operand, env)
                if operator.kind is TokenKind.NOT:
                    return not require_boolean(value, operator.span, "'not'")
                if not is_number(value):
                    raise WyjError(
                        ErrorCode.TYPE, f"unary '-' does not accept {type_name(value)}", operator.span
                    )
                return -value
            case ast.Binary():
                return self._evaluate_binary(expr, env)
            case ast.ArrayLiteral(elements=elements):
                return [self._evaluate(element, env) for element in elements]
            case ast.RecordLiteral(fields=fields):
                # 静态检查已拒绝同名字段。列表顺序就是 §8.1 的初始化顺序。
                return {field.name.text: self._evaluate(field.value, env) for field in fields}
            case ast.Access(base=base, suffixes=suffixes):
                return self._read_access(self._evaluate(base, env), suffixes, env)
            case ast.Call(name=name, arguments=arguments):
                return self._call(name.text, arguments, env, expr.span)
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
        """左侧已求值；逻辑运算决定是否需要右侧，普通二元总是求右侧。"""
        operator = expr.operator
        kind = operator.kind
        if kind in (TokenKind.AND, TokenKind.OR):
            context = repr(operator.lexeme)
            left_bool = require_boolean(left, operator.span, context)
            # §6 的逻辑运算在短路时跳过右侧的求值和类型检查。
            if (kind is TokenKind.AND and not left_bool) or (kind is TokenKind.OR and left_bool):
                return left_bool
            right = self._evaluate(expr.right, env)
            return require_boolean(right, operator.span, context)
        right = self._evaluate(expr.right, env)
        if kind in (TokenKind.EQ, TokenKind.NE) or kind in _ORDERING:
            return _compare(operator, left, right)
        return _arithmetic(operator, left, right)

    def _read_access(
        self, base: Value, suffixes: Sequence[AccessSuffix], env: Environment
    ) -> Value:
        """按源码顺序读取后缀，下一次访问直接使用上一次读到的值。"""
        value = base
        for suffix in suffixes:
            container, key = self._access_location(value, suffix, env)
            value = container[key]
        return value

    def _access_location(
        self, container: Value, suffix: AccessSuffix, env: Environment
    ) -> AccessLocation:
        """定位一个已存在的数组元素或记录字段，保留原容器引用。"""
        if isinstance(suffix, ast.IndexAccess):
            # 容器由调用方先求值；只在到达此后缀时求下标（§6.3）。
            index = self._evaluate(suffix.index, env)
            array = require_array(container, suffix.span, "index access")
            return array, check_array_index(array, index, suffix.span)
        name = suffix.name.text
        if type(container) is not dict:
            raise WyjError(
                ErrorCode.TYPE,
                f"field access requires Record, got {type_name(container)}",
                suffix.span,
            )
        if name not in container:
            raise WyjError(ErrorCode.FIELD, f"unknown record field {name!r}", suffix.name.span)
        return container, name

    def _call(
        self, name: str, arguments: Sequence[ast.Expr], env: Environment, span: SourceSpan
    ) -> Value:
        """按 §10.1 查找函数、检查元数，然后在调用者环境从左到右求实参。"""
        arity = BUILTIN_ARITIES.get(name)
        context = self._context
        function = None
        if arity is None:
            function = context.functions.get(name) if context is not None else None
            if function is None:
                raise WyjError(ErrorCode.NAME, f"undefined function {name!r}", span)
            arity = len(function.parameters)
        if len(arguments) != arity:
            raise WyjError(
                ErrorCode.ARITY,
                f"{name!r} expects {arity} argument(s), got {len(arguments)}",
                span,
            )
        if function is not None:
            args = [self._evaluate(argument, env) for argument in arguments]
            return self._call_user(function, args, context.global_env)

        handler = BUILTIN_FUNCTIONS.get(name)
        if handler is None:
            raise WyjError(
                ErrorCode.UNSUPPORTED, f"builtin {name!r} is not supported in phase 04", span
            )
        args = [self._evaluate(argument, env) for argument in arguments]
        return handler(args, self._stdin, self._stdout, span)

    def _call_user(
        self, function: ast.FunctionDef, args: Sequence[Value], global_env: Environment
    ) -> Value:
        """用全局父环境建立局部绑定，仅在本次调用边界处理 return（§10）。"""
        # 局部环境作为参数传递，调用者的环境无需切换或在异常后重建。
        local = Environment(global_env)
        for parameter, value in zip(function.parameters, args, strict=True):
            local.define(parameter.text, value)
        try:
            self._execute_block(function.body, local)
        except _ReturnFromCall as signal:
            return signal.value
        return None
