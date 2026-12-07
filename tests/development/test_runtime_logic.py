"""用 WYJ 源表达式验证 LANGUAGE.md §6 的比较与短路规则。"""

from io import StringIO
import unittest

from interpreter.environment import Environment
from interpreter.errors import ErrorCode, WyjError
from interpreter.interpreter import Interpreter
from interpreter.lexer import Lexer
from interpreter.parser import Parser
from interpreter.source import normalize_source


class LogicTests(unittest.TestCase):
    """覆盖精确比较、身份、短路行为和布尔类型门禁。"""

    def setUp(self):
        self.runtime = Interpreter(stdin=StringIO(), stdout=StringIO())
        self.env = Environment()

    def evaluate(self, text):
        source = normalize_source(text.encode(), "logic.wyj")
        expr = Parser(Lexer(source).tokenize()).parse_expression()
        return self.runtime._evaluate(expr, self.env)

    def test_six_comparisons_return_boolean(self):
        for text, expected in (
            ("5 == 5.0", True), ("3 != 2", True), ("1 < 2", True),
            ("2 <= 2.0", True), ("3 > 4", False), ("5 >= 4", True),
            ("-0.0 == 0", True), ("0.1 + 0.2 == 0.3", False),
        ):
            with self.subTest(text=text):
                self.assertIs(self.evaluate(text), expected)

    def test_large_integer_comparison_does_not_round_integer(self):
        self.assertIs(self.evaluate("9007199254740993 == 9007199254740992.0"), False)
        self.assertIs(self.evaluate("9007199254740993 > 9007199254740992.0"), True)
        self.env.define("huge", 10**400)
        self.assertIs(self.evaluate("1e308 < huge"), True)

    def test_scalar_equality_has_no_implicit_conversion(self):
        for text, expected in (
            ("true == 1", False), ("true != 1.0", True), ("false == 0", False),
            ("null == null", True), ("null == false", False), ('"1" == 1', False),
            ('"你好" == "你好"', True), ("true == true", True),
        ):
            with self.subTest(text=text):
                self.assertIs(self.evaluate(text), expected)

    def test_array_and_record_equality_uses_identity_even_for_cycles(self):
        for first, other in (([], []), ({}, {})):
            with self.subTest(kind=type(first).__name__):
                if type(first) is list:
                    first.append(first)
                    other.append(other)
                else:
                    first["self"] = first
                    other["self"] = other
                self.env.define("a", first)
                self.env.define("alias", first)
                self.env.define("other", other)
                self.assertIs(self.evaluate("a == alias"), True)
                self.assertIs(self.evaluate("a != other"), True)
                self.assertIs(self.evaluate("a == null"), False)

    def test_short_circuit_skips_value_and_type_checks(self):
        for text, expected in (
            ("false and missing", False), ("true or missing", True), ("true or 3", True),
            ("false and (1 / 0 == 0)", False), ("true or false and missing", True),
            ("not 1 == 2", True), ("not not true", True), ("true and false", False),
            ("false or true", True),
        ):
            with self.subTest(text=text):
                self.assertIs(self.evaluate(text), expected)

    def test_require_boolean_on_executed_operands_and_numeric_ordering(self):
        for text in ("false or 3", "true and 3", "not 1", "3 or missing", '"a" < "b"', "true < 2"):
            with self.subTest(text=text):
                with self.assertRaises(WyjError) as error:
                    self.evaluate(text)
                self.assertIs(error.exception.code, ErrorCode.TYPE)

    def test_executed_right_side_propagates_dynamic_error(self):
        for text in ("true and missing", "false or missing", '"a" < missing'):
            with self.subTest(text=text):
                with self.assertRaises(WyjError) as error:
                    self.evaluate(text)
                self.assertIs(error.exception.code, ErrorCode.NAME)

    def test_explicit_float_tolerance(self):
        self.env.define("error", self.evaluate("(0.1 + 0.2) - 0.3"))
        self.assertIs(self.evaluate("error > -0.000001 and error < 0.000001"), True)
