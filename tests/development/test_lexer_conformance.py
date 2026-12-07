"""从字节到 Token 核对 LANGUAGE.md §2–3、§13 与 §16 的词法契约。"""

from codecs import BOM_UTF8
import unittest
from unittest.mock import patch

from interpreter.errors import ErrorCode, WyjError, format_diagnostic
from interpreter.lexer import Lexer
from interpreter.source import normalize_source
from interpreter.source_positions import SourcePosition
from interpreter.tokens import TokenKind


def _lexer(data: bytes) -> Lexer:
    """让集成用例走与未来 CLI 相同的规范化及 Lexer 入口。"""
    return Lexer(normalize_source(data, "conformance.wyj"))


class LexerConformanceTests(unittest.TestCase):
    """验证完整输出、错误时的终止位置和宿主转换异常边界。"""

    def test_spec_example_has_complete_token_stream_and_exact_ranges(self):
        tokens = _lexer(BOM_UTF8 + b"let total := 1 + 2.5 # comment").tokenize()
        self.assertEqual(
            [
                (token.kind.name, token.lexeme, token.value,
                 token.span.start.column, token.span.end.column)
                for token in tokens
            ],
            [
                ("LET", "let", None, 1, 4),
                ("IDENT", "total", "total", 5, 10),
                ("ASSIGN", ":=", None, 11, 13),
                ("INTEGER", "1", 1, 14, 15),
                ("PLUS", "+", None, 16, 17),
                ("FLOAT", "2.5", 2.5, 18, 21),
                ("NEWLINE", "", None, 31, 31),
                ("EOF", "", None, 31, 31),
            ],
        )

    def test_multiline_lex_error_reports_first_unconsumed_invalid_character(self):
        data = 'print("中🙂")\r\n\t; ='.encode()
        with self.assertRaises(WyjError) as caught:
            _lexer(data).tokenize()
        error = caught.exception
        self.assertEqual(error.code, ErrorCode.LEX)
        self.assertEqual(error.span.start, SourcePosition(13, 2, 2))
        self.assertEqual(error.span.end, SourcePosition(14, 2, 3))
        self.assertEqual(
            format_diagnostic(error),
            "conformance.wyj:2:2: LexError [E_LEX]: unexpected character ';'",
        )

    def test_second_starting_bom_is_not_ignored(self):
        with self.assertRaises(WyjError) as caught:
            _lexer(BOM_UTF8 * 2 + b"let x := 1").tokenize()
        self.assertEqual(caught.exception.code, ErrorCode.LEX)
        self.assertEqual(caught.exception.span.start, SourcePosition(0, 1, 1))
        self.assertEqual(caught.exception.span.end, SourcePosition(1, 1, 2))

    def test_deep_delimiters_and_long_comment_are_consumed_to_eof(self):
        depth = 2048
        source = "[" * depth + "\n42\n" + "]" * depth + " # " + "注" * 4096
        tokens = _lexer(source.encode()).tokenize()
        self.assertEqual(
            [token.kind for token in tokens],
            [TokenKind.LBRACKET] * depth + [TokenKind.INTEGER]
            + [TokenKind.RBRACKET] * depth + [TokenKind.NEWLINE, TokenKind.EOF],
        )
        self.assertEqual(tokens[depth].value, 42)
        self.assertEqual(tokens[-1].span.start, SourcePosition(len(source), 3, depth + 4100))

    def test_numeric_conversion_memory_error_is_mapped_to_resource_diagnostic(self):
        # 在宿主转换处注入异常，验证 §4.2 的错误映射而无需耗尽测试环境内存。
        for converter, data in (("int", b"123"), ("float", b"1.2")):
            with self.subTest(converter=converter):
                with patch(
                    f"interpreter.lexer.{converter}", create=True, side_effect=MemoryError
                ), self.assertRaises(WyjError) as caught:
                    _lexer(data).tokenize()
                self.assertEqual(caught.exception.code, ErrorCode.RESOURCE)
                self.assertIsInstance(caught.exception.__cause__, MemoryError)
                self.assertEqual(caught.exception.span.start, SourcePosition(0, 1, 1))
                self.assertEqual(caught.exception.span.end, SourcePosition(3, 1, 4))

    def test_lexer_leaves_jump_context_to_later_layers(self):
        tokens = _lexer(b"break\nreturn").tokenize()
        self.assertEqual([token.kind.name for token in tokens],
                         ["BREAK", "NEWLINE", "RETURN", "NEWLINE", "EOF"])
