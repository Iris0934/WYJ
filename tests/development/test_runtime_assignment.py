"""用已检查的 WYJ AST 验证 LANGUAGE.md §5.2、§5.4、§7–8 的写入。"""

from io import StringIO
import unittest
from unittest.mock import patch

from interpreter import ast_nodes as ast
from interpreter.environment import Environment
from interpreter.errors import ErrorCode, WyjError
from interpreter.interpreter import Interpreter
from interpreter.lexer import Lexer
from interpreter.parser import Parser
from interpreter.source import normalize_source
from interpreter.source_positions import SourcePosition, SourceSpan
from interpreter.static_checker import StaticChecker


class AssignmentTests(unittest.TestCase):
    """覆盖写入、共享、捕获以及失败时保留已有副作用。"""

    def setUp(self):
        self.runtime = Interpreter(stdin=StringIO(), stdout=StringIO())
        self.env = Environment()

    def execute(self, text, env=None):
        source = normalize_source(text.encode(), "assignment.wyj")
        program = Parser(Lexer(source).tokenize()).parse()
        StaticChecker().check(program)
        scope = self.env if env is None else env
        for stmt in program.items:
            self.runtime._execute(stmt, scope)

    def lookup(self, name, env=None):
        start = SourcePosition(0, 1, 1)
        scope = self.env if env is None else env
        return scope.lookup(name, SourceSpan("assignment.wyj", start, start))

    def assert_error(self, text, code, column):
        with self.assertRaises(WyjError) as error:
            self.execute(text)
        self.assertIs(error.exception.code, code)
        self.assertEqual(error.exception.span.start.column, column)

    def test_declaration_initializes_before_rebinding_and_can_change_type(self):
        self.execute("let x := 1\nlet x := x + 1")
        self.assertEqual(self.lookup("x"), 2)
        self.assert_error("let x := missing", ErrorCode.NAME, 10)
        self.assertEqual(self.lookup("x"), 2)
        self.execute('x := "new"\nlet x := null')
        self.assertIsNone(self.lookup("x"))
        self.assert_error("let fresh := fresh", ErrorCode.NAME, 14)
        with self.assertRaises(WyjError):
            self.lookup("fresh")

    def test_current_declaration_and_nearest_binding_assignment(self):
        local = Environment(self.env)
        self.execute("let x := 1")
        self.execute("x := x + 1", local)
        self.execute("let x := x + 10\nx := x + 1", local)
        self.assertEqual(self.lookup("x"), 2)
        self.assertEqual(self.lookup("x", local), 13)

    def test_nested_updates_are_visible_through_shared_aliases(self):
        self.execute(
            "let a := [record {field: [1], print: null}]\nlet b := a\n"
            "b[0].field[0] := 9\nb[0].print := true"
        )
        self.assertIs(self.lookup("a"), self.lookup("b"))
        self.assertEqual(self.lookup("a"), [{"field": [9], "print": True}])
        self.execute('b[0].field := "changed"\nb := []')
        self.assertEqual(self.lookup("a"), [{"field": "changed", "print": True}])
        self.assertEqual(self.lookup("b"), [])

    def test_bad_target_errors_precede_rhs_and_preserve_container(self):
        self.execute('let a := [1]\nlet r := record {x: 1}\nlet s := "hello"')
        for text, code, column in (
            ("unknown := missing", ErrorCode.NAME, 1),
            ("a[1] := missing", ErrorCode.INDEX, 2),
            ("a[-1] := missing", ErrorCode.INDEX, 2),
            ("a[0.0] := missing", ErrorCode.TYPE, 2),
            ("a[false] := missing", ErrorCode.TYPE, 2),
            ("r.new := missing", ErrorCode.FIELD, 3),
            ('r["x"] := missing', ErrorCode.TYPE, 2),
            ("s[0] := missing", ErrorCode.TYPE, 2),
        ):
            with self.subTest(text=text):
                self.assert_error(text, code, column)
        self.assertEqual(self.lookup("a"), [1])
        self.assertEqual(self.lookup("r"), {"x": 1})

    def test_captures_original_container_and_evaluates_index_once(self):
        original = [10]
        self.env.define("a", original)
        evaluate = self.runtime._evaluate
        order = []

        def evaluate_with_effect(expr, env):
            # 在模块边界模拟求值结果和副作用，真实用户函数留阶段五。
            if isinstance(expr, ast.Name):
                order.append(expr.text)
                if expr.text == "index":
                    return 0
                if expr.text == "rhs":
                    env.define("a", [50])
                    return 99
            return evaluate(expr, env)

        with patch.object(self.runtime, "_evaluate", side_effect=evaluate_with_effect):
            self.execute("a[index] := rhs")
        self.assertEqual(order, ["index", "rhs"])
        self.assertEqual(original, [99])
        self.assertEqual(self.lookup("a"), [50])

    def test_rechecks_original_array_length_and_keeps_rhs_side_effect(self):
        original = [10, 20]
        self.env.define("a", original)
        self.env.define("alias", original)
        evaluate = self.runtime._evaluate

        def evaluate_with_shrink(expr, env):
            if isinstance(expr, ast.Name) and expr.text == "rhs":
                original.pop()
                env.define("a", [80, 90])
                return 99
            return evaluate(expr, env)

        with patch.object(self.runtime, "_evaluate", side_effect=evaluate_with_shrink):
            self.assert_error("a[1] := rhs", ErrorCode.INDEX, 2)
        self.assertEqual(self.lookup("alias"), [10])
        self.assertEqual(self.lookup("a"), [80, 90])
