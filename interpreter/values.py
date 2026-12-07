"""集中定义 LANGUAGE.md §4、§6.2 的七类运行时值。

复合值保存宿主对象引用。类型检查只看当前值，允许共享和循环引用。
数值边界通过 errors 模块报告带位置的范围错误。
"""

from math import isfinite
from typing import TypeGuard

from .errors import ErrorCode, WyjError
from .source_positions import SourceSpan


type Value = int | float | str | bool | None | list[Value] | dict[str, Value]

_TYPE_NAMES = {
    int: "Integer",
    float: "Float",
    str: "String",
    bool: "Boolean",
    type(None): "Null",
    list: "Array",
    dict: "Record",
}


def type_name(value: object) -> str:
    """返回 WYJ 类型名。宿主函数等内部对象违反值接口时抛出 TypeError。"""
    name = _TYPE_NAMES.get(type(value))
    if name is None:
        raise TypeError(f"unsupported runtime value: {type(value).__name__}")
    return name


def is_number(value: Value) -> TypeGuard[int | float]:
    """按 §4.2 精确识别数值，排除继承宿主 int 的 bool。"""
    return type(value) in (int, float)


def require_boolean(value: Value, span: SourceSpan, context: str) -> bool:
    """返回严格的 Boolean；调用者只传入实际求值的操作数。"""
    if type(value) is not bool:
        raise WyjError(ErrorCode.TYPE, f"{context} requires Boolean, got {type_name(value)}", span)
    return value


def require_array(value: Value, span: SourceSpan, context: str) -> list[Value]:
    """要求 Array，以统一数组下标与内置操作的容器检查。"""
    if type(value) is not list:
        raise WyjError(ErrorCode.TYPE, f"{context} requires Array, got {type_name(value)}", span)
    return value


def check_array_index(array: list[Value], index: Value, span: SourceSpan) -> int:
    """按 §7.1 检查下标的精确类型和当前范围，避免宿主负下标语义。"""
    if type(index) is not int:
        raise WyjError(
            ErrorCode.TYPE, f"array index requires Integer, got {type_name(index)}", span
        )
    if not 0 <= index < len(array):
        raise WyjError(ErrorCode.INDEX, "array index out of bounds", span)
    return index


def validate_value(value: Value, span: SourceSpan | None = None) -> Value:
    """验证运行时值及 Float 有限性，返回原值供后续传递。"""
    type_name(value)
    if type(value) is float and not isfinite(value):
        raise WyjError(ErrorCode.RANGE, "non-finite float value", span)
    return value
