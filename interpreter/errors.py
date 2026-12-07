"""定义 WYJ 用户诊断及其显示格式（LANGUAGE.md §13.2）。

错误可引用源码区间。格式化只返回文本，由调用方决定写入哪个流。
"""

from enum import StrEnum

from .source_positions import SourceSpan


class ErrorCode(StrEnum):
    """提供便于测试和接入 CLI 的稳定错误代码。"""

    SOURCE = "E_SOURCE"
    LEX = "E_LEX"
    SYNTAX = "E_SYNTAX"
    STATIC = "E_STATIC"
    NAME = "E_NAME"
    ARITY = "E_ARITY"
    TYPE = "E_TYPE"
    INDEX = "E_INDEX"
    FIELD = "E_FIELD"
    ZERO = "E_ZERO"
    CONVERT = "E_CONVERT"
    RANGE = "E_RANGE"
    INPUT = "E_INPUT"
    OUTPUT = "E_OUTPUT"
    RESOURCE = "E_RESOURCE"
    UNSUPPORTED = "E_UNSUPPORTED"


_CATEGORIES = {
    ErrorCode.SOURCE: "SourceError",
    ErrorCode.LEX: "LexError",
    ErrorCode.SYNTAX: "SyntaxError",
    ErrorCode.STATIC: "StaticError",
    ErrorCode.NAME: "RuntimeError",
    ErrorCode.ARITY: "RuntimeError",
    ErrorCode.TYPE: "RuntimeError",
    ErrorCode.INDEX: "RuntimeError",
    ErrorCode.FIELD: "RuntimeError",
    ErrorCode.ZERO: "RuntimeError",
    ErrorCode.CONVERT: "RuntimeError",
    ErrorCode.RANGE: "RuntimeError",
    ErrorCode.INPUT: "RuntimeError",
    ErrorCode.OUTPUT: "RuntimeError",
    ErrorCode.RESOURCE: "ResourceError",
    ErrorCode.UNSUPPORTED: "RuntimeError",
}


class WyjError(Exception):
    """保存错误代码、可读原因及可选源码区间。"""

    def __init__(
        self, code: ErrorCode, message: str, span: SourceSpan | None = None
    ) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.span = span


def format_diagnostic(error: WyjError) -> str:
    """按 §13.2 格式化一条诊断，仅在位置可用时添加定位前缀。"""
    description = f"{_CATEGORIES[error.code]} [{error.code}]: {error.message}"
    if error.span is None:
        return description
    start = error.span.start
    return f"{error.span.filename}:{start.line}:{start.column}: {description}"
