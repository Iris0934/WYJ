"""保存 LANGUAGE.md §5.1–5.3 的变量绑定。

顶层环境没有父环境；函数局部环境的父环境由调用方直接设为全局。
本模块只管理变量，不负责求初始化表达式或查找函数。
"""

from __future__ import annotations

from .errors import ErrorCode, WyjError
from .source_positions import SourceSpan
from .values import Value, validate_value


class Environment:
    """保存一个作用域的绑定，并按当前、全局的顺序查找。"""

    def __init__(self, parent: Environment | None = None) -> None:
        self._parent = parent
        self._bindings: dict[str, Value] = {}

    def define(self, name: str, value: Value) -> None:
        """在当前作用域绑定已求出的值，允许同名和动态类型重绑定。"""
        self._bindings[name] = validate_value(value)

    def resolve(self, name: str, span: SourceSpan) -> Environment:
        """返回已有绑定所属环境；不存在则在名称处报告 E_NAME。"""
        # Null 同样占用绑定，因此以键是否存在决定查找结果。
        if name in self._bindings:
            return self
        if self._parent is not None and name in self._parent._bindings:
            return self._parent
        raise WyjError(ErrorCode.NAME, f"undefined variable {name!r}", span)

    def lookup(self, name: str, span: SourceSpan) -> Value:
        """从已有绑定取得值，保留可变对象的引用。"""
        return self.resolve(name, span)._bindings[name]
