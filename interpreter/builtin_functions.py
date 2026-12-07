"""实现 LANGUAGE.md §11 的内置函数。

处理函数接收已求值的参数、标准流和调用位置。参数数量由运行层
使用 builtin_signatures 检查，模块内只检查值及执行契约。
"""

from collections.abc import Callable, Mapping, Sequence
from types import MappingProxyType
from typing import TextIO

from .errors import ErrorCode, WyjError
from .source_positions import SourceSpan
from .values import Value, check_array_index, require_array, type_name


type BuiltinFunction = Callable[[Sequence[Value], TextIO, TextIO, SourceSpan], Value]


def _format_scalar(value: Value, span: SourceSpan) -> str:
    """按 §11.2 统一 print/str 标量格式，禁止递归显示对象。"""
    if type(value) is bool:
        return "true" if value else "false"
    if value is None:
        return "null"
    if type(value) is int:
        try:
            return str(value)
        except ValueError as error:
            # 数值仍可参与任意精度运算；宿主限制只约束十进制文本转换。
            raise WyjError(
                ErrorCode.RESOURCE, "integer exceeds decimal conversion limit", span
            ) from error
    if type(value) in (float, str):
        return str(value)
    raise WyjError(ErrorCode.TYPE, f"cannot format {type_name(value)} as a scalar", span)


def _print(args: Sequence[Value], _stdin: TextIO, stdout: TextIO, span: SourceSpan) -> None:
    """格式化成功后输出原文及一个 LF，返回 WYJ Null。"""
    line = _format_scalar(args[0], span) + "\n"
    try:
        stdout.write(line)
    except (OSError, UnicodeError) as error:
        raise WyjError(ErrorCode.OUTPUT, "cannot write to stdout", span) from error


def _str(args: Sequence[Value], _stdin: TextIO, _stdout: TextIO, span: SourceSpan) -> str:
    """返回共享的标量格式，不写入 stdout。"""
    return _format_scalar(args[0], span)


def _len(args: Sequence[Value], _stdin: TextIO, _stdout: TextIO, span: SourceSpan) -> int:
    """返回数组元素数或字符串的 Unicode 码点数。"""
    value = args[0]
    if type(value) not in (str, list):
        raise WyjError(ErrorCode.TYPE, f"len requires Array or String, got {type_name(value)}", span)
    return len(value)


def _append(args: Sequence[Value], _stdin: TextIO, _stdout: TextIO, span: SourceSpan) -> None:
    """原地追加一项，保留参数引用并返回 WYJ Null。"""
    array = require_array(args[0], span, "append")
    array.append(args[1])


def _remove_at(args: Sequence[Value], _stdin: TextIO, _stdout: TextIO, span: SourceSpan) -> Value:
    """检查下标后原地移除元素，返回被移除的旧值。"""
    array = require_array(args[0], span, "remove_at")
    return array.pop(check_array_index(array, args[1], span))


def _require_string(value: Value, span: SourceSpan, context: str) -> str:
    """按 §11.1 要求真正的 String，不触发宿主隐式转换。"""
    if type(value) is not str:
        raise WyjError(ErrorCode.TYPE, f"{context} requires String, got {type_name(value)}", span)
    return value


def _contains(args: Sequence[Value], _stdin: TextIO, _stdout: TextIO, span: SourceSpan) -> bool:
    """按 §11.4 匹配精确连续子串，空子串总是匹配。"""
    text = _require_string(args[0], span, "contains text")
    part = _require_string(args[1], span, "contains part")
    return part in text


BUILTIN_FUNCTIONS: Mapping[str, BuiltinFunction] = MappingProxyType(
    {
        "print": _print,
        "str": _str,
        "len": _len,
        "append": _append,
        "remove_at": _remove_at,
        "contains": _contains,
    }
)
