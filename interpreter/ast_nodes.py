"""定义 LANGUAGE.md §12 的抽象语法树和源码区间。

Parser 只组装结构。字段、后缀、分支、参数和语句按源码顺序保存，
使静态检查能定位重复项，也使后续运行层能按规范顺序处理。
"""

from __future__ import annotations

from dataclasses import dataclass

from .source_positions import SourceSpan
from .tokens import Token


@dataclass(frozen=True, slots=True, kw_only=True)
class Node:
    """共享 §3.5 的半开源码范围。"""

    span: SourceSpan


class Expr(Node):
    """表达式节点基类。"""

    __slots__ = ()


class Stmt(Node):
    """语句节点基类。"""

    __slots__ = ()


@dataclass(frozen=True, slots=True)
class Program(Node):
    """保存顺序排列的顶层函数定义和普通语句。"""

    items: list[FunctionDef | Stmt]


@dataclass(frozen=True, slots=True)
class Block(Node):
    """保存当前构造拥有的连续语句，允许为空。"""

    statements: list[Stmt]


@dataclass(frozen=True, slots=True)
class Name(Expr):
    """携带标识符文本及位置，可用于读取或语法中的名称位置。"""

    text: str


@dataclass(frozen=True, slots=True)
class Literal(Expr):
    """保存词法转换后的标量或文法规定的 true、false、null。"""

    value: int | float | str | bool | None


@dataclass(frozen=True, slots=True)
class Group(Expr):
    """保留外层圆括号范围与其中的表达式。"""

    expression: Expr


@dataclass(frozen=True, slots=True)
class Unary(Expr):
    """保存一元运算符及其右侧操作数。"""

    operator: Token
    operand: Expr


@dataclass(frozen=True, slots=True)
class Binary(Expr):
    """保存二元运算符位置和依源码顺序排列的操作数。"""

    left: Expr
    operator: Token
    right: Expr


@dataclass(frozen=True, slots=True)
class Call(Expr):
    """表达由 IDENT 发起的调用，内置名与用户函数名用同一节点表示。"""

    name: Name
    arguments: list[Expr]


@dataclass(frozen=True, slots=True)
class ArrayLiteral(Expr):
    """保存数组初始化表达式的源码顺序。"""

    elements: list[Expr]


@dataclass(frozen=True, slots=True)
class RecordField(Node):
    """记录单个字段和初始化表达式，便于定位重复字段。"""

    name: Name
    value: Expr


@dataclass(frozen=True, slots=True)
class RecordLiteral(Expr):
    """保存原始字段列表，包括要在静态检查中拒绝的同名项。"""

    fields: list[RecordField]


@dataclass(frozen=True, slots=True)
class IndexAccess(Node):
    """保存下标访问后缀及下标表达式。"""

    index: Expr


@dataclass(frozen=True, slots=True)
class FieldAccess(Node):
    """保存字段访问后缀和字段名的位置。"""

    name: Name


@dataclass(frozen=True, slots=True)
class Access(Expr):
    """对基础表达式按从左到右的顺序应用访问后缀。"""

    base: Expr
    suffixes: list[IndexAccess | FieldAccess]


@dataclass(frozen=True, slots=True)
class AssignmentTarget(Node):
    """把左值起点限制为名称，后接独立的下标或字段后缀。"""

    name: Name
    suffixes: list[IndexAccess | FieldAccess]


@dataclass(frozen=True, slots=True)
class Declaration(Stmt):
    """保存 let 名称与初始化表达式。"""

    name: Name
    initializer: Expr


@dataclass(frozen=True, slots=True)
class Assignment(Stmt):
    """保存赋值目标和右侧表达式。"""

    target: AssignmentTarget
    value: Expr


@dataclass(frozen=True, slots=True)
class CallStatement(Stmt):
    """表达丢弃返回值的直接名称调用。"""

    call: Call


@dataclass(frozen=True, slots=True)
class ConditionalBranch(Node):
    """保存 when 或 otherwise when 的条件、块和源码范围。"""

    condition: Expr
    body: Block


@dataclass(frozen=True, slots=True)
class When(Stmt):
    """保存有序条件分支和可选的无条件分支。"""

    branches: list[ConditionalBranch]
    otherwise: Block | None


@dataclass(frozen=True, slots=True)
class While(Stmt):
    """保存前置条件与循环体。"""

    condition: Expr
    body: Block


@dataclass(frozen=True, slots=True)
class Repeat(Stmt):
    """保存次数表达式与循环体。"""

    count: Expr
    body: Block


@dataclass(frozen=True, slots=True)
class FunctionDef(Node):
    """保存顶层函数定义，形参按源码顺序保留以便检查重复项。"""

    name: Name
    parameters: list[Name]
    body: Block


@dataclass(frozen=True, slots=True)
class Return(Stmt):
    """返回语句的值表达式可以省略。"""

    value: Expr | None


@dataclass(frozen=True, slots=True)
class Break(Stmt):
    """表示无参数的 break 语句。"""


@dataclass(frozen=True, slots=True)
class Continue(Stmt):
    """表示无参数的 continue 语句。"""
