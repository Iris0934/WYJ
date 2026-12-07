"""实测 LANGUAGE.md §9.4–9.5、§10、§12 的函数和控制转移语法。"""

import unittest

from interpreter import ast_nodes as ast
from interpreter.errors import ErrorCode, WyjError
from interpreter.lexer import Lexer
from interpreter.parser import Parser
from interpreter.source import normalize_source


def _parse(text: str) -> ast.Program:
    """使用 Lexer 保留的逻辑行解析完整函数样例。"""
    source = normalize_source(text.encode(), "functions.wyj")
    return Parser(Lexer(source).tokenize()).parse()


class FunctionAndJumpTests(unittest.TestCase):
    """区分 Parser 的语法接受和后续静态上下文约束。"""

    def test_accepts_forward_call_empty_params_and_bare_return(self):
        call, definition = _parse("f()\nfn f() do\nreturn\nend").items
        self.assertIsInstance(call, ast.CallStatement)
        self.assertIsInstance(definition, ast.FunctionDef)
        self.assertEqual((call.call.name.text, definition.name.text), ("f", "f"))
        self.assertEqual(definition.parameters, [])
        self.assertEqual((definition.span.start.line, definition.span.end.line), (2, 4))
        returned, = definition.body.statements
        self.assertIsInstance(returned, ast.Return)
        self.assertIsNone(returned.value)

    def test_multiline_parameters_and_recursive_call(self):
        definition, = _parse("fn f(\n  a, b\n) do\n return f(a - 1, b)\nend").items
        self.assertEqual([parameter.text for parameter in definition.parameters], ["a", "b"])
        self.assertEqual([parameter.span.start.column for parameter in definition.parameters], [3, 6])
        returned, = definition.body.statements
        self.assertEqual(returned.value.name.text, "f")
        self.assertEqual(returned.value.arguments[0].operator.lexeme, "-")
        self.assertEqual(returned.value.arguments[1].text, "b")

    def test_empty_body_and_return_inside_nested_loop(self):
        empty, function = _parse(
            "fn empty() do\nend\nfn f(x) do\nwhile true do\nrepeat 2 times do\n"
            "return x\nend\nend\nend"
        ).items
        self.assertEqual(empty.body.statements, [])
        loop, = function.body.statements
        repeat, = loop.body.statements
        returned, = repeat.body.statements
        self.assertEqual(returned.value.text, "x")

    def test_preserves_repeated_parameters_for_static_check(self):
        function, = _parse("fn f(x,x) do\nend").items
        self.assertEqual([name.text for name in function.parameters], ["x", "x"])
        self.assertEqual([name.span.start.column for name in function.parameters], [6, 8])

    def test_break_continue_and_top_level_return_are_parsed_as_jumps(self):
        brk, cont, ret = _parse("break\ncontinue\nreturn 1+2").items
        self.assertIsInstance(brk, ast.Break)
        self.assertIsInstance(cont, ast.Continue)
        self.assertIsInstance(ret, ast.Return)
        self.assertEqual(ret.value.operator.lexeme, "+")
        self.assertEqual((ret.span.start.line, ret.span.end.column), (3, 11))

    def test_rejects_function_definitions_inside_any_block(self):
        cases = (
            "fn f() do\nfn g() do\nend\nend",
            "when true do\nfn f() do\nend\nend",
            "while true do\nfn f() do\nend\nend",
        )
        for text in cases:
            with self.subTest(text=text):
                with self.assertRaises(WyjError) as caught:
                    _parse(text)
                self.assertEqual(caught.exception.code, ErrorCode.SYNTAX)
                self.assertEqual(caught.exception.span.start.line, 2)

    def test_rejects_trailing_parameter_comma_bad_parameters_and_missing_end(self):
        for text in ("fn f(x,) do\nend", "fn f(1) do\nend", "fn f(x,,y) do\nend",
                     "fn f() do\nreturn", "fn f()\ndo\nend", "fn f() do\nend f()"):
            with self.subTest(text=text):
                with self.assertRaises(WyjError) as caught:
                    _parse(text)
                self.assertEqual(caught.exception.code, ErrorCode.SYNTAX)

    def test_rejects_arguments_on_jumps_and_invalid_return_expression(self):
        for text in ("break 1", "continue x", "break()", "return 1,2", "return +1"):
            with self.subTest(text=text):
                with self.assertRaises(WyjError) as caught:
                    _parse(text)
                self.assertEqual(caught.exception.code, ErrorCode.SYNTAX)
