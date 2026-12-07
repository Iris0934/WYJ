"""验证 LANGUAGE.md §3.2–3.5 对字符串的拼写、值和源码位置的要求。"""

import unittest

from interpreter.errors import ErrorCode, WyjError
from interpreter.lexer import Lexer
from interpreter.source import normalize_source
from interpreter.source_positions import SourcePosition
from interpreter.tokens import TokenKind


def _scan(text: str):
    """按实际源码字节调用词法入口。"""
    return Lexer(normalize_source(text.encode(), "string.wyj")).tokenize()


class StringTests(unittest.TestCase):
    """独立验证字符串内容，边界和外层扫描互不干扰。"""

    def test_empty_unicode_and_symbols_are_literal_content(self):
        for text in ("", "中文🙂", "a#b", "([)] {// := != }", "\u00a0\u2028"):
            with self.subTest(text=text):
                lexeme = '"' + text + '"'
                token = _scan(lexeme)[0]
                self.assertEqual(token.kind, TokenKind.STRING)
                self.assertEqual((token.lexeme, token.value), (lexeme, text))

    def test_all_five_escapes_are_decoded_and_spelling_is_preserved(self):
        lexeme = r'"\n\r\t\"\\ "'
        token = _scan(lexeme)[0]
        self.assertEqual(token.lexeme, lexeme)
        self.assertEqual(token.value, '\n\r\t"\\ ')

    def test_rejects_unknown_escape_and_keeps_escape_position(self):
        with self.assertRaises(WyjError) as caught:
            _scan(r' "中\q"')
        self.assertEqual(caught.exception.code, ErrorCode.LEX)
        self.assertIn("unknown string escape", caught.exception.message)
        self.assertEqual(caught.exception.span.start, SourcePosition(3, 1, 4))
        self.assertEqual(caught.exception.span.end, SourcePosition(5, 1, 6))

    def test_rejects_unclosed_string_physical_newline_or_dangling_escape(self):
        cases = [
            ('"a', "unterminated", 1, 3), ('"a\r\nb"', "newline", 1, 3),
            ('"a' + "\\", "incomplete", 3, 4), ('"a\\\nb"', "incomplete", 3, 4),
        ]
        for source, message, start, end in cases:
            with self.subTest(source=source), self.assertRaises(WyjError) as caught:
                _scan(source)
            self.assertEqual(caught.exception.code, ErrorCode.LEX)
            self.assertIn(message, caught.exception.message)
            self.assertEqual(caught.exception.span.start.column, start)
            self.assertEqual(caught.exception.span.end.column, end)

    def test_unsupported_string_delimiters_or_escapes_are_rejected(self):
        for source in ("'abc'", '"""abc"""', r'"\u4e2d"'):
            with self.subTest(source=source), self.assertRaises(WyjError) as caught:
                _scan(source)
            self.assertEqual(caught.exception.code, ErrorCode.LEX)

    def test_raw_prefix_has_no_effect_on_token_value(self):
        tokens = _scan(r'r"\n"')
        self.assertEqual((tokens[0].kind, tokens[0].value), (TokenKind.IDENT, "r"))
        self.assertEqual((tokens[1].kind, tokens[1].value), (TokenKind.STRING, "\n"))

    def test_columns_after_unicode_and_escapes_use_source_codepoints(self):
        text = '\t"中🙂\\n"\t+ x'
        string, plus, name = _scan(text)[:3]
        self.assertEqual(string.span.start, SourcePosition(1, 1, 2))
        self.assertEqual(string.span.end, SourcePosition(7, 1, 8))
        self.assertEqual(plus.span.start, SourcePosition(8, 1, 9))
        self.assertEqual(name.span.start, SourcePosition(10, 1, 11))
