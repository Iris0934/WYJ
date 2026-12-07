"""实测 LANGUAGE.md §2.2、§9、§12 的分支、循环和块边界。"""

import unittest

from interpreter import ast_nodes as ast
from interpreter.errors import ErrorCode, WyjError
from interpreter.lexer import Lexer
from interpreter.parser import Parser
from interpreter.source import normalize_source


def _parse(text: str) -> ast.Program:
    """从真实 Token 流解析控制结构。"""
    source = normalize_source(text.encode(), "blocks.wyj")
    return Parser(Lexer(source).tokenize()).parse()


class BlockTests(unittest.TestCase):
    """检查有序分支、空块、停止符归属及行结束要求。"""

    def test_multiple_branches_and_otherwise_preserve_order(self):
        source = (
            'when x < 1 do\n  print("a")\n  print("b")\n'
            'otherwise when x < 2 do\n  print("c")\n'
            'otherwise when x < 3 do\n  print("d")\n'
            'otherwise\n  print("e")\nend'
        )
        node, = _parse(source).items
        self.assertEqual([branch.condition.right.value for branch in node.branches], [1, 2, 3])
        self.assertEqual([item.call.arguments[0].value for item in node.branches[0].body.statements],
                         ["a", "b"])
        self.assertEqual(node.otherwise.statements[0].call.arguments[0].value, "e")
        self.assertEqual((node.span.start.line, node.span.end.line), (1, 10))

    def test_empty_and_blank_blocks_are_legal(self):
        source = "when true do\n\notherwise when false do\notherwise\n\nend\nwhile true do\nend\nrepeat 0 times do\nend"
        when, loop, repeat = _parse(source).items
        for block in (when.branches[0].body, when.branches[1].body, when.otherwise,
                      loop.body, repeat.body):
            self.assertEqual(block.statements, [])
            self.assertEqual(block.span.start, block.span.end)

    def test_nested_loops_and_branch_leave_following_statement_intact(self):
        source = (
            "while n > 0 do\n  repeat n times do\n    when true do\n"
            "      print(n)\n    end\n  end\nend\nprint(0)"
        )
        loop, trailing = _parse(source).items
        self.assertIsInstance(loop, ast.While)
        repeat, = loop.body.statements
        self.assertIsInstance(repeat, ast.Repeat)
        self.assertEqual(repeat.count.text, "n")
        when, = repeat.body.statements
        self.assertIsInstance(when, ast.When)
        self.assertEqual(trailing.call.arguments[0].value, 0)

    def test_when_after_standalone_otherwise_is_nested_with_own_end(self):
        node, = _parse("when false do\notherwise\n  when true do\n  end\nend").items
        self.assertEqual(len(node.branches), 1)
        self.assertIsInstance(node.otherwise.statements[0], ast.When)
        with self.assertRaises(WyjError) as caught:
            _parse("when false do\notherwise\nwhen true do\nend")
        self.assertEqual(caught.exception.code, ErrorCode.SYNTAX)
        self.assertIn("end of input", caught.exception.message)

    def test_rejects_missing_do_times_end_or_excess_end(self):
        for text in ("when true\nend", "while true\nend", "repeat 1 do\nend",
                     "repeat 1 times\nend", "while true do\n", "when true do\n",
                     "repeat 1 times do\nend\nend"):
            with self.subTest(text=text):
                with self.assertRaises(WyjError) as caught:
                    _parse(text)
                self.assertEqual(caught.exception.code, ErrorCode.SYNTAX)

    def test_rejects_unowned_or_repeated_otherwise(self):
        for text in ("otherwise\n", "when true do\notherwise\notherwise\nend",
                     "while true do\notherwise\nend", "repeat 1 times do\notherwise\nend",
                     "when true do\nwhile true do\notherwise\nend\nend"):
            with self.subTest(text=text):
                with self.assertRaises(WyjError) as caught:
                    _parse(text)
                self.assertEqual(caught.exception.code, ErrorCode.SYNTAX)
                self.assertEqual(caught.exception.span.start.column, 1)

    def test_requires_logical_line_after_do_otherwise_and_end(self):
        for text in ("when true do print(1)\nend", "when true do\notherwise print(1)\nend",
                     "when true do\nend print(1)", "repeat 3 times do print(0)\nend"):
            with self.subTest(text=text):
                with self.assertRaises(WyjError) as caught:
                    _parse(text)
                self.assertEqual(caught.exception.code, ErrorCode.SYNTAX)
                self.assertIn("end of the statement line", caught.exception.message)

    def test_lexer_comments_and_continued_condition_respect_block_headers(self):
        statement, = _parse("when (\ntrue\n) do # hdr\notherwise # alt\nend # final").items
        self.assertIsInstance(statement.branches[0].condition, ast.Group)
        self.assertEqual(statement.otherwise.statements, [])
