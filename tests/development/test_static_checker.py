"""从完整 Token 流和 AST 验证 LANGUAGE.md §13.1 的静态检查边界。"""

import unittest

from interpreter.builtin_signatures import BUILTIN_ARITIES
from interpreter.errors import ErrorCode, WyjError, format_diagnostic
from interpreter.lexer import Lexer
from interpreter.parser import Parser
from interpreter.source import normalize_source
from interpreter.static_checker import StaticChecker


def _program(text: str):
    """先完成词法和语法分析，再把完整 AST 传给静态检查。"""
    source = normalize_source(text.encode(), "static.wyj")
    return Parser(Lexer(source).tokenize()).parse()


class StaticCheckerTests(unittest.TestCase):
    """核对静态拒绝、动态延期和源位置契约。"""

    def check_rejection(self, source: str, message: str) -> WyjError:
        """断言 Parser 已通过，由 StaticChecker 报告指定结构错误。"""
        program = _program(source)
        with self.assertRaises(WyjError) as caught:
            StaticChecker().check(program)
        error = caught.exception
        self.assertEqual(error.code, ErrorCode.STATIC)
        self.assertIn(message, error.message)
        return error

    def test_rejects_dead_branch_break_even_after_an_earlier_statement(self):
        error = self.check_rejection('print("start")\nwhen false do\n  break\nend',
                                     "break outside a loop")
        self.assertEqual(format_diagnostic(error),
                         "static.wyj:3:3: StaticError [E_STATIC]: break outside a loop")

    def test_checks_zero_iterations_and_uncalled_functions(self):
        self.check_rejection("repeat 0 times do\n let append := 0\nend", "reserved builtin")
        error = self.check_rejection("fn never() do\n  continue\nend", "continue outside a loop")
        self.assertEqual((error.span.start.line, error.span.start.column), (2, 3))

    def test_rejects_top_level_return_even_inside_a_loop_and_branch(self):
        for text in ("return", "return missing", "while true do\nreturn 1\nend",
                     "when true do\n otherwise\n return\nend"):
            with self.subTest(text=text):
                self.check_rejection(text, "return outside a function")

    def test_loop_depth_ends_with_the_loop_and_is_local_to_each_function(self):
        for text in ("while true do\nbreak\nend\ncontinue",
                     "fn f() do\nwhile true do\nbreak\nend\ncontinue\nend",
                     "fn f() do\nwhile true do\nbreak\nend\nend\nfn g() do\nbreak\nend"):
            with self.subTest(text=text):
                self.check_rejection(text, "outside a loop")

    def test_accepts_jump_positions_and_function_returns(self):
        source = (
            "repeat 0 times do\nwhen false do\nbreak\notherwise\ncontinue\nend\nend\n"
            "fn f(x) do\nwhile x do\ncontinue\nreturn 1\nend\nreturn\nend"
        )
        self.assertIsNone(StaticChecker().check(_program(source)))

    def test_duplicate_function_and_parameter_point_to_second_spelling(self):
        function = self.check_rejection("fn f() do\nend\nfn f() do\nend", "duplicate function")
        self.assertEqual((function.span.start.line, function.span.start.column), (3, 4))
        parameter = self.check_rejection("fn f(x,x) do\nend", "duplicate parameter")
        self.assertEqual((parameter.span.start.line, parameter.span.start.column), (1, 8))

    def test_duplicate_fields_are_checked_through_expression_subtrees(self):
        cases = (
            "let x := false and record {a:1,a:2}",
            "let x := [(not record {a:1,a:2})]",
            "unknown(record {a:1,a:2})",
            "a[record {a:1,a:2}].x := 0",
            "let x := (record {a:1,a:2}).a",
            "fn f() do\nreturn record {a:1,a:2}\nend",
            "when record {a:1,a:2} do\nend",
            "repeat record {a:1,a:2} times do\nend",
        )
        for text in cases:
            with self.subTest(text=text):
                self.check_rejection(text, "duplicate record field 'a'")
        error = self.check_rejection("let r:=record {x:1, x:2}", "duplicate record field")
        self.assertEqual(error.span.start.column, 21)

    def test_reserved_builtin_names_in_all_binding_positions(self):
        bindings = ("let print := 2", "print := 2", "fn int() do\nend",
                    "fn f(round) do\nend")
        for text in bindings:
            with self.subTest(text=text):
                self.check_rejection(text, "reserved builtin name")

    def test_builtin_metadata_covers_exact_spec_fixed_arities(self):
        expected = {
            "print": 1, "str": 1, "len": 1, "append": 2, "remove_at": 2, "contains": 2,
            "int": 1, "float": 1, "is_int": 1, "is_float": 1, "round": 2, "input": 1,
        }
        self.assertEqual(dict(BUILTIN_ARITIES), expected)
        for name in expected:
            with self.subTest(name=name):
                self.check_rejection(f"let {name} := 0", f"reserved builtin name {name!r}")

    def test_allows_builtin_field_name_and_separate_function_namespace(self):
        source = ("let r := record {print:2}\nr.print:=2\nprint(r.print)\n"
                  "let f := 1\nlet f := 2\nfn f(x) do\nend\nfn g(x) do\nend")
        self.assertIsNone(StaticChecker().check(_program(source)))

    def test_does_not_resolve_dynamic_names_arities_types_indices_or_values(self):
        source = (
            "let x := false and missing\nunknown(1, 2)\nprint()\n"
            "fn f(x) do\nreturn 1/0\nend\nf()\n"
            "let y := array[99].unknown_field\nlet z := contains(2, true)\n"
            "when 1 do\nmissing := 0\nend\nrepeat false times do\nend"
        )
        self.assertIsNone(StaticChecker().check(_program(source)))

    def test_handles_long_left_associative_tree_without_recursive_checker(self):
        source = "let x := " + "+".join(["1"] * 4096)
        self.assertIsNone(StaticChecker().check(_program(source)))

    def test_reusing_checker_starts_with_fresh_function_set(self):
        ast = _program("fn f() do\nend")
        checker = StaticChecker()
        self.assertIsNone(checker.check(ast))
        self.assertIsNone(checker.check(ast))
