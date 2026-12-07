"""集中定义 LANGUAGE.md §11 的内置名称与固定参数数量。

静态检查读取保留名称，未来运行层复用同一参数数量表。模块不持有
运行时实现或 I/O。
"""

from collections.abc import Mapping
from types import MappingProxyType


BUILTIN_ARITIES: Mapping[str, int] = MappingProxyType(
    {
        "print": 1,
        "str": 1,
        "len": 1,
        "append": 2,
        "remove_at": 2,
        "contains": 2,
        "int": 1,
        "float": 1,
        "is_int": 1,
        "is_float": 1,
        "round": 2,
        "input": 1,
    }
)
