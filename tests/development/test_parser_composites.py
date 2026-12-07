"""核对 LANGUAGE.md §7–8、§10 与 §12 的复合表达式。"""

import unittest

from interpreter import ast_nodes as ast
from interpreter.errors import ErrorCode, WyjError
from interpreter.lexer import Lexer
from interpreter.parser import Parser
from interpreter.source import normalize_source


def _parse(text: str) -> ast.Expr:
    """从源码构造完整的独立表达式。"""
    source = normalize_source(text.encode(), "composite.wyj")
    return Parser(Lexer(source).tokenize()).parse_expression()


class CompositeTests(unittest.TestCase):
    """验证容器、名称调用和有序访问的结构及边界。"""

    def test_empty_array_record_and_call(self):
        self.assertEqual(_parse("[]").elements, [])
        self.assertEqual(_parse("record {}").fields, [])
        call = _parse("f()")
        self.assertIsInstance(call, ast.Call)
        self.assertEqual((call.name.text, call.arguments), ("f", []))

    def test_nested_multiline_literals_and_optional_trailing_commas(self):
        expr = _parse('[1,\n record {values: [2, 3,], label: "中",},\n]')
        self.assertIsInstance(expr, ast.ArrayLiteral)
        self.assertEqual(expr.elements[0].value, 1)
        record = expr.elements[1]
        self.assertEqual([field.name.text for field in record.fields], ["values", "label"])
        self.assertEqual([item.value for item in record.fields[0].value.elements], [2, 3])
        self.assertEqual(record.fields[1].value.value, "中")
        self.assertEqual((expr.span.end.line, expr.span.end.column), (3, 2))

    def test_record_preserves_builtin_field_names_and_duplicates(self):
        fields = _parse("record {print:2, x:1, print:3}").fields
        self.assertEqual([(field.name.text, field.value.value) for field in fields],
                         [("print", 2), ("x", 1), ("print", 3)])
        self.assertEqual([field.name.span.start.column for field in fields], [9, 18, 23])

    def test_call_results_allow_an_ordered_access_chain(self):
        tree = _parse("f()[0].x")
        self.assertIsInstance(tree, ast.Access)
        self.assertIsInstance(tree.base, ast.Call)
        index, field = tree.suffixes
        self.assertEqual(tree.base.name.text, "f")
        self.assertEqual(index.index.value, 0)
        self.assertEqual(field.name.text, "x")
        self.assertEqual((index.span.start.column, index.span.end.column), (4, 7))
        self.assertEqual((field.span.start.column, tree.span.end.column), (7, 9))

    def test_access_precedes_unary_and_arguments_preserve_expression_order(self):
        tree = _parse("-f(10-3-2,\n record {x:3})[i+1]")
        self.assertIsInstance(tree, ast.Unary)
        self.assertIsInstance(tree.operand, ast.Access)
        self.assertEqual(tree.operand.base.arguments[0].left.right.value, 3)
        self.assertEqual(tree.operand.base.arguments[1].fields[0].name.text, "x")
        self.assertIsInstance(tree.operand.suffixes[0].index, ast.Binary)

    def test_rejects_empty_items_illegal_fields_and_argument_trailing_comma(self):
        cases = ("[1,,2]", "[,]", "f(1,)", "f(,)", "{x:1}",
                 'record {"x":1}', "record {when:1}", "record {,}", "record {x:1,,}")
        for text in cases:
            with self.subTest(text=text):
                with self.assertRaises(WyjError) as caught:
                    _parse(text)
                self.assertEqual(caught.exception.code, ErrorCode.SYNTAX)

    def test_rejects_non_name_or_repeated_call(self):
        for text, column in (("f()()", 4), ("r.f()", 4), ("(f)(1)", 4), ("f()[0]()", 7)):
            with self.subTest(text=text):
                with self.assertRaises(WyjError) as caught:
                    _parse(text)
                self.assertEqual(caught.exception.code, ErrorCode.SYNTAX)
                self.assertEqual(caught.exception.span.start.column, column)

    def test_rejects_incomplete_or_unsupported_access(self):
        for text in ("a[]", "a[0,1]", "a.", "a.when"):
            with self.subTest(text=text):
                with self.assertRaises(WyjError) as caught:
                    _parse(text)
                self.assertEqual(caught.exception.code, ErrorCode.SYNTAX)
