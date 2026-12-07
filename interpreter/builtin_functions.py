"""实现 LANGUAGE.md §11 的内置函数。

处理函数接收已求值的参数、标准流和调用位置。参数数量由运行层
使用 builtin_signatures 检查，模块内只检查值及执行契约。
"""

from collections.abc import Callable, Mapping, Sequence
from math import isfinite
import re
from types import MappingProxyType
from typing import TextIO

from .errors import ErrorCode, WyjError
from .source_positions import SourceSpan
from .values import Value, check_array_index, is_number, require_array, type_name, validate_value


type BuiltinFunction = Callable[[Sequence[Value], TextIO, TextIO, SourceSpan], Value]


_SIGNED_INTEGER = r"[+-]?[0-9]+"
_INTEGER_TEXT = re.compile(_SIGNED_INTEGER)
_FLOAT_TEXT = re.compile(_SIGNED_INTEGER + r"(?:\.[0-9]+)?(?:[eE][+-]?[0-9]+)?")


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


def _write_stdout(stdout: TextIO, text: str, span: SourceSpan, *, flush: bool = False) -> None:
    """写入标准输出，并将写入或刷新的宿主错误定位到调用处。"""
    try:
        stdout.write(text)
        if flush:
            stdout.flush()
    except (OSError, ValueError) as error:
        raise WyjError(ErrorCode.OUTPUT, "cannot write to stdout", span) from error


def _print(args: Sequence[Value], _stdin: TextIO, stdout: TextIO, span: SourceSpan) -> None:
    """格式化成功后输出原文及一个 LF，返回 WYJ Null。"""
    _write_stdout(stdout, _format_scalar(args[0], span) + "\n", span)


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


def _input(args: Sequence[Value], stdin: TextIO, stdout: TextIO, span: SourceSpan) -> str:
    """先显示提示并刷新，再读取一行，按 §11.2 保留其他首尾字符。"""
    prompt = _require_string(args[0], span, "input prompt")
    _write_stdout(stdout, prompt, span, flush=True)
    try:
        line = stdin.readline()
    except (OSError, ValueError) as error:
        raise WyjError(ErrorCode.INPUT, "cannot read from stdin", span) from error
    if line == "":
        raise WyjError(ErrorCode.INPUT, "end of input", span)
    # 只去掉一组 CRLF 或 LF。空行和没有行结束符的最后一行都有效。
    return line[:-2] if line.endswith("\r\n") else line.removesuffix("\n")


def _int(args: Sequence[Value], _stdin: TextIO, _stdout: TextIO, span: SourceSpan) -> int:
    """接受数值及有符号 ASCII 十进制整数字符串（§11.3）。"""
    value = args[0]
    if is_number(value):
        return int(value)  # 对 Float 向零截断。
    if type(value) is not str:
        raise WyjError(ErrorCode.TYPE, f"int requires a number or String, got {type_name(value)}", span)
    text = value.strip()
    if _INTEGER_TEXT.fullmatch(text) is None:
        raise WyjError(ErrorCode.CONVERT, "invalid integer text", span)
    try:
        return int(text)
    except ValueError as error:
        # 词形已合法，宿主仍可能因十进制转换安全上限拒绝。
        raise WyjError(
            ErrorCode.RESOURCE, "integer exceeds decimal conversion limit", span
        ) from error


def _float_from_text(text: str) -> float | None:
    """先验证 §11.3 的 ASCII 文本形式，再转换；调用方处理有限性。"""
    text = text.strip()
    if _FLOAT_TEXT.fullmatch(text) is None:
        return None
    return float(text)


def _float(args: Sequence[Value], _stdin: TextIO, _stdout: TextIO, span: SourceSpan) -> float:
    """转换数值或合法文本，浮点溢出及非有限结果报告 E_RANGE。"""
    value = args[0]
    try:
        if type(value) is str:
            result = _float_from_text(value)
            if result is None:
                raise WyjError(ErrorCode.CONVERT, "invalid float text", span)
        elif is_number(value):
            result = float(value)
        else:
            raise WyjError(
                ErrorCode.TYPE, f"float requires a number or String, got {type_name(value)}", span
            )
    except OverflowError as error:
        raise WyjError(ErrorCode.RANGE, "float conversion overflow", span) from error
    validate_value(result, span)
    return result


def _is_int(args: Sequence[Value], _stdin: TextIO, _stdout: TextIO, span: SourceSpan) -> bool:
    """只检查整数文本语法，不执行受长度上限约束的宿主转换。"""
    text = _require_string(args[0], span, "is_int")
    return _INTEGER_TEXT.fullmatch(text.strip()) is not None


def _is_float(args: Sequence[Value], _stdin: TextIO, _stdout: TextIO, span: SourceSpan) -> bool:
    """匹配和 float 相同的文本规则，并确认转换结果有限。"""
    text = _require_string(args[0], span, "is_float")
    result = _float_from_text(text)
    return result is not None and isfinite(result)


def _round(args: Sequence[Value], _stdin: TextIO, _stdout: TextIO, span: SourceSpan) -> int | float:
    """按 §11.3 使用中点取偶和二进制浮点规则，保留原数值类型。"""
    value, digits = args
    if not is_number(value):
        raise WyjError(ErrorCode.TYPE, f"round requires a number, got {type_name(value)}", span)
    if type(digits) is not int:
        raise WyjError(ErrorCode.TYPE, "round digits requires Integer", span)
    if digits < 0:
        raise WyjError(ErrorCode.RANGE, "round digits cannot be negative", span)
    try:
        result = round(value, digits)
    except OverflowError as error:
        raise WyjError(ErrorCode.RANGE, "round result overflow", span) from error
    validate_value(result, span)
    return result


BUILTIN_FUNCTIONS: Mapping[str, BuiltinFunction] = MappingProxyType(
    {
        "print": _print,
        "str": _str,
        "len": _len,
        "append": _append,
        "remove_at": _remove_at,
        "contains": _contains,
        "input": _input,
        "int": _int,
        "float": _float,
        "is_int": _is_int,
        "is_float": _is_float,
        "round": _round,
    }
)
