"""验证 LANGUAGE.md §2.2、§5.4 和 §12 的基础语句与行边界。"""

import unittest

from interpreter import ast_nodes as ast
from interpreter.errors import ErrorCode, WyjError
from interpreter.lexer import Lexer
from interpreter.parser import Parser
from interpreter.source import normalize_source


def _parser(text: str) -> Parser:
    """通过真实词法入口构造完整语句或表达式的 Parser。"""
    source = normalize_source(text.encode(), "statements.wyj")
    return Parser(Lexer(source).tokenize())


class StatementTests(unittest.TestCase):
    """检查语句分流、目标范围和阶段二移交的语法拒绝。"""

    def test_parse_empty_and_ordered_statements_across_logical_lines(self):
        self.assertEqual(_parser("# comment").parse().items, [])
        program = _parser('\nlet x := 1 # first\n\nprint(x)\nx := 3').parse()
        declaration, call, assignment = program.items
        self.assertIsInstance(declaration, ast.Declaration)
        self.assertEqual((declaration.name.text, declaration.initializer.value), ("x", 1))
        self.assertEqual((call.call.name.text, call.call.arguments[0].text), ("print", "x"))
        self.assertEqual((assignment.target.name.text, assignment.value.value), ("x", 3))
        self.assertEqual([stmt.span.start.line for stmt in program.items], [2, 4, 5])
        self.assertEqual((program.span.end.line, program.span.end.column), (5, 7))

    def test_assignment_target_retains_index_and_field_source_positions(self):
        assignment, = _parser("a[0].x := 3").parse().items
        target = assignment.target
        self.assertEqual(target.name.text, "a")
        index, field = target.suffixes
        self.assertEqual((index.index.value, field.name.text), (0, "x"))
        self.assertEqual((target.span.start.column, target.span.end.column), (1, 7))
        self.assertEqual(assignment.value.span.start.column, 11)

    def test_keeps_direct_call_statement_distinct_from_call_result_access(self):
        direct, bound = _parser("print(1)\nlet x := f()[0]").parse().items
        self.assertIsInstance(direct, ast.CallStatement)
        self.assertIsInstance(bound.initializer, ast.Access)
        self.assertIsInstance(bound.initializer.base, ast.Call)

    def test_rejects_illegal_targets_and_noncall_expression_statements(self):
        for text in ("f()[0]:=1", "(x):=1", "x+y:=1", "f()[0]", "f().x",
                     "[1]", "x", "1+2", "r.f()", "let := 1"):
            with self.subTest(text=text):
                with self.assertRaises(WyjError) as caught:
                    _parser(text).parse()
                self.assertEqual(caught.exception.code, ErrorCode.SYNTAX)

    def test_rejects_chained_assignment_same_line_statements_and_invalid_tail(self):
        for text in ("x:=y:=1", "let x:=a:=1", "let x:=1 print(x)", "print(1) print(2)",
                     "let a:=1\n42"):
            with self.subTest(text=text):
                with self.assertRaises(WyjError) as caught:
                    _parser(text).parse()
                self.assertEqual(caught.exception.code, ErrorCode.SYNTAX)

    def test_l04_rejects_operator_followed_by_newline_outside_brackets(self):
        with self.assertRaises(WyjError) as caught:
            _parser("let value := 1 +\n    2").parse()
        error = caught.exception
        self.assertEqual(error.code, ErrorCode.SYNTAX)
        self.assertEqual((error.span.start.line, error.span.start.column), (1, 17))
        self.assertIn("end of line", error.message)

    def test_parenthesized_multiline_operator_remains_legal(self):
        declaration, = _parser("let value := (\n    1 +\n    2\n)").parse().items
        group = declaration.initializer
        self.assertIsInstance(group, ast.Group)
        self.assertEqual(group.expression.operator.lexeme, "+")
        self.assertEqual((group.span.start.line, group.span.end.line), (1, 4))

    def test_rejects_leading_and_trailing_dot_numbers_at_syntax_layer(self):
        for text in (".5", "5."):
            with self.subTest(text=text):
                with self.assertRaises(WyjError) as expression:
                    _parser(text).parse_expression()
                with self.assertRaises(WyjError) as statement:
                    _parser("let x := " + text).parse()
                self.assertEqual(expression.exception.code, ErrorCode.SYNTAX)
                self.assertEqual(statement.exception.code, ErrorCode.SYNTAX)
        declaration, = _parser("let x := 5.foo").parse().items
        self.assertEqual(declaration.initializer.suffixes[0].name.text, "foo")
