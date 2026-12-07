"""验证 LANGUAGE.md §4、§6.2、§13.2 的值与诊断边界。"""

import unittest

from interpreter.errors import ErrorCode, WyjError, format_diagnostic
from interpreter.source_positions import SourcePosition, SourceSpan
from interpreter.values import is_number, type_name, validate_value


class RuntimeValueTests(unittest.TestCase):
    """隔离验证宿主表示和 WYJ 类型规则。"""

    def test_seven_exact_types(self):
        for value, expected in (
            (10**200, "Integer"), (-0.0, "Float"), ("你好", "String"),
            (True, "Boolean"), (None, "Null"), ([], "Array"), ({}, "Record"),
        ):
            with self.subTest(expected=expected):
                self.assertEqual(type_name(value), expected)
                self.assertIs(validate_value(value), value)

    def test_boolean_is_not_numeric(self):
        self.assertTrue(is_number(0))
        self.assertTrue(is_number(0.0))
        self.assertFalse(is_number(False))
        self.assertFalse(is_number(True))
        self.assertFalse(is_number(None))

    def test_function_is_not_a_value(self):
        with self.assertRaises(TypeError):
            validate_value(len)

    def test_cycle_preserves_identity(self):
        value = []
        value.append({"cycle": value})
        self.assertIs(validate_value(value), value)
        self.assertIs(value[0]["cycle"], value)

    def test_non_finite_value_has_range_diagnostic(self):
        start = SourcePosition(10, 2, 4)
        span = SourceSpan("probe.wyj", start, start)
        for value in (float("nan"), float("inf"), float("-inf")):
            with self.subTest(value=value):
                with self.assertRaises(WyjError) as error:
                    validate_value(value, span)
                self.assertIs(error.exception.code, ErrorCode.RANGE)
                self.assertIs(error.exception.span, span)
                self.assertEqual(
                    format_diagnostic(error.exception),
                    "probe.wyj:2:4: RuntimeError [E_RANGE]: non-finite float value",
                )

    def test_preserves_error_categories(self):
        for code, category in (
            (ErrorCode.SOURCE, "SourceError"), (ErrorCode.LEX, "LexError"),
            (ErrorCode.SYNTAX, "SyntaxError"), (ErrorCode.STATIC, "StaticError"),
            (ErrorCode.RESOURCE, "ResourceError"), (ErrorCode.TYPE, "RuntimeError"),
        ):
            with self.subTest(code=code):
                self.assertEqual(
                    format_diagnostic(WyjError(code, "example")),
                    f"{category} [{code}]: example",
                )
