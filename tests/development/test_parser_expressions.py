"""用实际 Lexer/Parser 验证 LANGUAGE.md §6 和 §12 的表达式树。"""

import unittest

from interpreter import ast_nodes as ast
from interpreter.errors import ErrorCode, WyjError
from interpreter.lexer import Lexer
from interpreter.parser import Parser
from interpreter.source import normalize_source


def _parse(text: str) -> ast.Expr:
    """解析一条完整表达式逻辑行。"""
    source = normalize_source(text.encode(), "expr.wyj")
    return Parser(Lexer(source).tokenize()).parse_expression()


def _shape(expr: ast.Expr):
    """取出运算结构，位置和类型由其他断言核对。"""
    if isinstance(expr, ast.Binary):
        return expr.operator.lexeme, _shape(expr.left), _shape(expr.right)
    if isinstance(expr, ast.Unary):
        return expr.operator.lexeme, _shape(expr.operand)
    if isinstance(expr, ast.Group):
        return "group", _shape(expr.expression)
    if isinstance(expr, ast.Name):
        return "name", expr.text
    if isinstance(expr, ast.Literal):
        return expr.value
    raise TypeError(type(expr))


class ExpressionTests(unittest.TestCase):
    """断言每一优先级层构造的 AST 和语法错误位置。"""

    def test_multiplication_binds_more_tightly_than_addition(self):
        tree = _parse("1+2*3")
        self.assertEqual(_shape(tree), ("+", 1, ("*", 2, 3)))
        self.assertEqual(tree.operator.span.start.column, 2)
        self.assertEqual(tree.right.operator.span.start.column, 4)

    def test_group_overrides_precedence_and_retains_parenthesis_range(self):
        tree = _parse("(\n1+2\n)*3")
        self.assertEqual(_shape(tree), ("*", ("group", ("+", 1, 2)), 3))
        self.assertEqual((tree.left.span.start.line, tree.left.span.end.line), (1, 3))
        self.assertEqual(tree.left.span.end.column, 2)

    def test_same_level_binary_operators_associate_left(self):
        self.assertEqual(_shape(_parse("10-3-2")), ("-", ("-", 10, 3), 2))
        self.assertEqual(_shape(_parse("20/2//2%3")), ("%", ("//", ("/", 20, 2), 2), 3))
        self.assertEqual(_shape(_parse("a or b or c")),
                         ("or", ("or", ("name", "a"), ("name", "b")), ("name", "c")))

    def test_unary_minus_recurses_and_precedes_multiplication(self):
        self.assertEqual(_shape(_parse("--2*3")), ("*", ("-", ("-", 2)), 3))
        self.assertEqual(_shape(_parse("--2")), ("-", ("-", 2)))

    def test_not_binds_outside_comparison_and_can_recur(self):
        self.assertEqual(_shape(_parse("not 1==2")), ("not", ("==", 1, 2)))
        self.assertEqual(_shape(_parse("not not true")), ("not", ("not", True)))
        self.assertEqual(_shape(_parse("1<2 and 2<3")), ("and", ("<", 1, 2), ("<", 2, 3)))

    def test_and_binds_more_tightly_than_or(self):
        self.assertEqual(_shape(_parse("true or false and false")), ("or", True, ("and", False, False)))

    def test_scalar_types_and_name_are_preserved(self):
        for text, value in (("42", 42), ("1.5", 1.5), ('"中"', "中"),
                            ("true", True), ("false", False), ("null", None)):
            with self.subTest(text=text):
                expr = _parse(text)
                self.assertIsInstance(expr, ast.Literal)
                self.assertEqual(expr.value, value)
                self.assertIs(type(expr.value), type(value))
        self.assertEqual(_shape(_parse("name")), ("name", "name"))

    def test_rejects_unsupported_prefix_chain_and_missing_operands(self):
        for source, column in (("+2", 1), ("1<2<3", 4), ("1+", 3), ("()", 2),
                               ("(1 2)", 4), ("not", 4), ("1<", 3)):
            with self.subTest(source=source):
                with self.assertRaises(WyjError) as caught:
                    _parse(source)
                self.assertEqual(caught.exception.code, ErrorCode.SYNTAX)
                self.assertEqual(caught.exception.span.start.column, column)

    def test_expression_entry_rejects_trailing_input_and_accepts_blank_lines(self):
        self.assertEqual(_shape(_parse("\n1\n\n")), 1)
        for text, line, column in (("1 2", 1, 3), ("1\n2", 2, 1), ("x := 1", 1, 3)):
            with self.subTest(text=text):
                with self.assertRaises(WyjError) as caught:
                    _parse(text)
                self.assertEqual(caught.exception.code, ErrorCode.SYNTAX)
                self.assertEqual(
                    (caught.exception.span.start.line, caught.exception.span.start.column),
                    (line, column),
                )
