"""用实际 WYJ 表达式验证 LANGUAGE.md §4.2、§6–6.4 的算术。"""

import math
from io import StringIO
import unittest
from unittest.mock import patch

from interpreter.environment import Environment
from interpreter.errors import ErrorCode, WyjError
from interpreter.interpreter import Interpreter
from interpreter.lexer import Lexer
from interpreter.parser import Parser
from interpreter.source import normalize_source


class ArithmeticTests(unittest.TestCase):
    """验证算术值、类型、诊断和求值边界。"""

    def setUp(self):
        self.runtime = Interpreter(stdin=StringIO(), stdout=StringIO())
        self.env = Environment()

    def evaluate(self, text):
        source = normalize_source(text.encode(), "arithmetic.wyj")
        expr = Parser(Lexer(source).tokenize()).parse_expression()
        return self.runtime._evaluate(expr, self.env)

    def assert_error(self, text, code, column):
        with self.assertRaises(WyjError) as error:
            self.evaluate(text)
        self.assertIs(error.exception.code, code)
        self.assertEqual(error.exception.span.filename, "arithmetic.wyj")
        self.assertEqual(error.exception.span.start.column, column)

    def test_precedence_grouping_left_association_and_unary(self):
        for text, expected in (
            ("1+2*3", 7), ("(1+2)*3", 9), ("10-3-2", 5),
            ("24//4//2", 3), ("--2", 2), ("-2.5", -2.5),
        ):
            with self.subTest(text=text):
                actual = self.evaluate(text)
                self.assertEqual(actual, expected)
                self.assertIs(type(actual), type(expected))

    def test_scalar_literals_and_variable_read(self):
        self.env.define("n", 8)
        self.assertEqual(self.evaluate("n - 3"), 5)
        self.assertIsNone(self.evaluate("null"))
        self.assertIs(self.evaluate("true"), True)
        self.assertEqual(self.evaluate('"你好" + " WYJ"'), "你好 WYJ")

    def test_big_integer_and_mixed_arithmetic(self):
        self.assertEqual(self.evaluate(f"{10**100} * {10**100}"), 10**200)
        for text, expected in (("5+2.5", 7.5), ("5-2.5", 2.5), ("5*0.5", 2.5)):
            with self.subTest(text=text):
                actual = self.evaluate(text)
                self.assertEqual(actual, expected)
                self.assertIs(type(actual), float)

    def test_division_types_floor_and_remainder_sign(self):
        for text, expected in (
            ("5/2", 2.5), ("4/2", 2.0), ("4.0/2", 2.0), ("-7//3", -3),
            ("7//-3", -3), ("-7%3", 2), ("7%-3", -2), ("6%-3", 0),
        ):
            with self.subTest(text=text):
                actual = self.evaluate(text)
                self.assertEqual(actual, expected)
                self.assertIs(type(actual), type(expected))

    def test_types_are_checked_before_operating(self):
        for text, column in (
            ("true+1", 5), ("2.0//1", 4), ("5%2.0", 2), ('"a"+1', 4),
            ('"a"*2', 4), ("false//0", 6), ("-true", 1),
        ):
            with self.subTest(text=text):
                self.assert_error(text, ErrorCode.TYPE, column)

    def test_zero_and_overflow_report_operator(self):
        for text, column in (("1/0", 2), ("1/-0.0", 2), ("9//0", 2), ("1%0", 2)):
            with self.subTest(text=text):
                self.assert_error(text, ErrorCode.ZERO, column)
        self.assert_error("1e308 * 10.0", ErrorCode.RANGE, 7)
        self.env.define("huge", 10**400)
        self.assert_error("huge + 1.0", ErrorCode.RANGE, 6)
        self.assert_error("huge / 1", ErrorCode.RANGE, 6)
        self.assertEqual(self.evaluate("huge / huge"), 1.0)

    def test_rounding_underflow_and_negative_zero(self):
        self.assertTrue(math.isclose(self.evaluate("0.1 + 0.2"), 0.3, abs_tol=1e-15, rel_tol=0))
        self.assertEqual(self.evaluate("1e-300 * 1e-300"), 0.0)
        self.assertEqual(math.copysign(1.0, self.evaluate("-0.0")), -1.0)

    def test_operand_evaluation_precedes_type_checks(self):
        self.assert_error("missing_left + missing_right", ErrorCode.NAME, 1)
        self.assert_error("true + missing_right", ErrorCode.NAME, 8)

    def test_host_resource_error_has_wyj_location(self):
        with patch.object(self.env, "lookup", side_effect=MemoryError):
            self.assert_error("n + 1", ErrorCode.RESOURCE, 1)

    def test_long_left_associative_chain_uses_explicit_stack(self):
        self.assertEqual(self.evaluate("+".join(["1"] * 4096)), 4096)
