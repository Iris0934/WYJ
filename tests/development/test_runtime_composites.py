"""用 WYJ 源表达式验证 LANGUAGE.md §7–8 的构造和链式读取。"""

from io import StringIO
import unittest

from interpreter.environment import Environment
from interpreter.errors import ErrorCode, WyjError
from interpreter.interpreter import Interpreter
from interpreter.lexer import Lexer
from interpreter.parser import Parser
from interpreter.source import normalize_source


class CompositeRuntimeTests(unittest.TestCase):
    """确认复合值共享与访问失败顺序。"""

    def setUp(self):
        self.runtime = Interpreter(stdin=StringIO(), stdout=StringIO())
        self.env = Environment()

    def evaluate(self, text):
        source = normalize_source(text.encode(), "composites.wyj")
        expr = Parser(Lexer(source).tokenize()).parse_expression()
        return self.runtime._evaluate(expr, self.env)

    def assert_error(self, text, code, column):
        with self.assertRaises(WyjError) as error:
            self.evaluate(text)
        self.assertIs(error.exception.code, code)
        self.assertEqual(error.exception.span.start.column, column)

    def test_empty_mixed_and_nested_containers(self):
        self.assertEqual(self.evaluate("[]"), [])
        self.assertEqual(self.evaluate("record {}"), {})
        self.assertEqual(
            self.evaluate('[1, "你好", false, null, [2.0,], record {print: 7,},]'),
            [1, "你好", False, None, [2.0], {"print": 7}],
        )
        self.assertIsNone(self.evaluate("record {a: [record {b: null}]}.a[0].b"))

    def test_each_evaluation_creates_a_new_container(self):
        self.assertIs(self.evaluate("[1] == [1]"), False)
        self.assertIs(self.evaluate("record {a: 1} == record {a: 1}"), False)

    def test_construction_and_access_retain_shared_reference(self):
        original = [1]
        self.env.define("x", original)
        self.assertIs(self.evaluate("record {items: [x]}.items[0]"), original)
        self.assertIs(self.evaluate("[x][0] == x"), True)

    def test_array_index_rejects_wrong_types_and_positions(self):
        for text in ("[1][-1]", "[1][1]", "[][0]", "[1][999999999999999999999999]"):
            with self.subTest(text=text):
                column = 3 if text.startswith("[]") else 4
                self.assert_error(text, ErrorCode.INDEX, column)
        for text in ("[1][0.0]", "[1][false]", "[1][null]", '"abc"[0]', 'record {x: 1}["x"]'):
            with self.subTest(text=text):
                self.assert_error(text, ErrorCode.TYPE, text.rindex("[") + 1)

    def test_unknown_field_and_non_record_receiver(self):
        self.assert_error("record {}.missing", ErrorCode.FIELD, 11)
        self.assert_error("5.foo", ErrorCode.TYPE, 2)
        self.assert_error("[1].foo", ErrorCode.TYPE, 4)
        self.assert_error("[1]+[2]", ErrorCode.TYPE, 4)

    def test_failures_expose_construction_and_access_order(self):
        self.assert_error("[first, second]", ErrorCode.NAME, 2)
        self.assert_error("record {a: first, b: second}", ErrorCode.NAME, 12)
        self.assert_error("missing[never]", ErrorCode.NAME, 1)
        self.assert_error("[1][2][never]", ErrorCode.INDEX, 4)
        self.assert_error('record {other: 1}.unknown[never]', ErrorCode.FIELD, 19)
