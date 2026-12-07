"""用 Lexer 和 Parser 的正式入口检查阶段边界及宿主资源诊断。"""

import unittest

from interpreter.errors import ErrorCode, WyjError
from interpreter.lexer import Lexer
from interpreter.parser import Parser
from interpreter.source import normalize_source


def _parser(data: bytes) -> Parser:
    """在与后续 CLI 一致的顺序中读取、扫描并建立 Parser。"""
    return Parser(Lexer(normalize_source(data, "conformance.wyj")).tokenize())


class ParserBoundaryTests(unittest.TestCase):
    """验证 §12 的推进边界及 §13.2 的错误归属。"""

    def test_source_lexical_and_syntax_errors_are_distinct(self):
        samples = (
            (b"let x := \xff", ErrorCode.SOURCE),
            (b"let x := @", ErrorCode.LEX),
            (b"let x + 1", ErrorCode.SYNTAX),
            (b"let x := ([)]", ErrorCode.SYNTAX),
        )
        for data, code in samples:
            with self.subTest(data=data):
                with self.assertRaises(WyjError) as caught:
                    _parser(data).parse()
                self.assertEqual(caught.exception.code, code)
                self.assertEqual(caught.exception.span.start.line, 1)

    def test_parser_converts_host_recursion_limit_at_public_entries(self):
        # 源码结构合法，使用深括号实际触发宿主的递归限制。
        expression = b"(" * 2048 + b"1" + b")" * 2048
        for method, data in (("parse", b"let x := " + expression),
                             ("parse_expression", expression)):
            with self.subTest(method=method):
                parser = _parser(data)
                with self.assertRaises(WyjError) as caught:
                    getattr(parser, method)()
                self.assertEqual(caught.exception.code, ErrorCode.RESOURCE)
                self.assertIsInstance(caught.exception.__cause__, RecursionError)
                self.assertEqual(caught.exception.span.start.line, 1)
                self.assertGreater(caught.exception.span.start.column, 1)

    def test_parser_can_retry_same_token_stream_without_losing_its_start(self):
        parser = _parser(b"let x := 1\nprint(x)")
        first = parser.parse()
        self.assertEqual(len(first.items), 2)
        self.assertEqual(first, parser.parse())
