"""保存规范化源码中的位置与区间，供 Token 和诊断共享。

偏移以 Unicode 码点计，行列符合 LANGUAGE.md §3.5。本模块只描述位置。
"""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class SourcePosition:
    """记录零起始偏移和一开始计数的行列。"""

    offset: int
    line: int
    column: int


@dataclass(frozen=True, slots=True)
class SourceSpan:
    """标记文件内左闭右开的范围，空范围可指向输入末尾。"""

    filename: str
    start: SourcePosition
    end: SourcePosition
