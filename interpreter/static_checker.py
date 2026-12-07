"""按 LANGUAGE.md §13.1 检查完整 AST 的结构与上下文。

依赖 AST、诊断和内置签名。检查器遍历所有语法子树，不创建变量环境、
调用函数或求表达式的值。
"""

from collections.abc import Sequence

from . import ast_nodes as ast
from .builtin_signatures import BUILTIN_ARITIES
from .errors import ErrorCode, WyjError


def _check_binding(name: ast.Name) -> None:
    """拒绝将内置名称用于变量声明、名称赋值及函数或形参绑定。"""
    if name.text in BUILTIN_ARITIES:
        raise WyjError(ErrorCode.STATIC, f"reserved builtin name {name.text!r}", name.span)


def _check_unique(name: ast.Name, seen: set[str], category: str) -> None:
    """遇到重名时定位第二次声明，否则登记该名称。"""
    if name.text in seen:
        raise WyjError(ErrorCode.STATIC, f"duplicate {category} {name.text!r}", name.span)
    seen.add(name.text)


class StaticChecker:
    """执行前检查 AST，任何非法结构都会抛出带位置的 WyjError。"""

    def check(self, program: ast.Program) -> None:
        """遍历所有语句和表达式，即使所在分支或函数永远不执行。"""
        functions: set[str] = set()
        # 栈保存每项所在的函数和循环上下文。显式栈也能遍历 Parser
        # 用循环构建的长左结合树，不消耗同样深度的宿主调用栈。
        pending: list[tuple[ast.Node, bool, int]] = [(program, False, 0)]
        while pending:
            node, in_function, loop_depth = pending.pop()
            children: Sequence[ast.Node]
            match node:
                case ast.Program(items=items):
                    children = items
                case ast.FunctionDef(name=name, parameters=parameters, body=body):
                    _check_binding(name)
                    _check_unique(name, functions, "function")
                    seen_parameters: set[str] = set()
                    for parameter in parameters:
                        _check_binding(parameter)
                        _check_unique(parameter, seen_parameters, "parameter")
                    pending.append((body, True, 0))
                    continue
                case ast.Block(statements=statements):
                    children = statements
                case ast.Declaration(name=name, initializer=initializer):
                    _check_binding(name)
                    children = (initializer,)
                case ast.Assignment(target=target, value=value):
                    # 只有直接写入名称涉及保留名绑定。访问后缀中的
                    # 字段名可与内置函数重名，下标表达式仍需检查。
                    if not target.suffixes:
                        _check_binding(target.name)
                    children = (target, value)
                case ast.AssignmentTarget(suffixes=suffixes):
                    children = suffixes
                case ast.CallStatement(call=call):
                    children = (call,)
                case ast.When(branches=branches, otherwise=otherwise):
                    children = branches if otherwise is None else (*branches, otherwise)
                case ast.ConditionalBranch(condition=condition, body=body):
                    children = (condition, body)
                case ast.While(condition=header, body=body) | ast.Repeat(count=header, body=body):
                    pending.append((body, in_function, loop_depth + 1))
                    children = (header,)
                case ast.Return(value=value):
                    if not in_function:
                        raise WyjError(ErrorCode.STATIC, "return outside a function", node.span)
                    children = () if value is None else (value,)
                case ast.Break() | ast.Continue():
                    if loop_depth == 0:
                        jump = type(node).__name__.lower()
                        raise WyjError(ErrorCode.STATIC, f"{jump} outside a loop", node.span)
                    children = ()
                case ast.RecordLiteral(fields=fields):
                    seen_fields: set[str] = set()
                    for field in fields:
                        _check_unique(field.name, seen_fields, "record field")
                    children = fields
                case ast.RecordField(value=value):
                    children = (value,)
                case ast.Group(expression=expression) | ast.Unary(operand=expression):
                    children = (expression,)
                case ast.Binary(left=left, right=right):
                    children = (left, right)
                case ast.Call(arguments=arguments):
                    children = arguments
                case ast.ArrayLiteral(elements=elements):
                    children = elements
                case ast.Access(base=base, suffixes=suffixes):
                    children = (base, *suffixes)
                case ast.IndexAccess(index=index):
                    children = (index,)
                case ast.Name() | ast.Literal() | ast.FieldAccess():
                    children = ()
                case _:
                    raise TypeError(f"unsupported AST node: {type(node).__name__}")
            # 后进先出，逆序压入以按源码顺序访问同一节点的子项。
            pending.extend((child, in_function, loop_depth) for child in reversed(children))
