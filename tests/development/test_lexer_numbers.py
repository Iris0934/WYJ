"""核对 LANGUAGE.md §3.2–3.4 与 §4.2 的数字和转换边界。"""

import sys
import unittest

from interpreter.errors import ErrorCode, WyjError
from interpreter.lexer import Lexer
from interpreter.source import normalize_source
from interpreter.tokens import TokenKind


def _scan(text: str):
    """由公开 Lexer 接口扫描数字测试输入。"""
    return Lexer(normalize_source(text.encode(), "number.wyj")).tokenize()


class NumberTests(unittest.TestCase):
    """验证数值、类别、半开区间和错误，不依赖实现的字符表。"""

    def test_integers_and_floats_preserve_lexeme_and_type(self):
        cases = [
            ("0", TokenKind.INTEGER, 0), ("007", TokenKind.INTEGER, 7),
            ("01.25", TokenKind.FLOAT, 1.25), ("1e3", TokenKind.FLOAT, 1000.0),
            ("2.5E-4", TokenKind.FLOAT, 0.00025), ("2E+4", TokenKind.FLOAT, 20000.0),
            ("1e-9999", TokenKind.FLOAT, 0.0),
        ]
        for text, kind, value in cases:
            with self.subTest(text=text):
                number = _scan("\t" + text)[0]
                self.assertEqual((number.kind, number.lexeme, number.value), (kind, text, value))
                self.assertIs(type(number.value), type(value))
                self.assertEqual(
                    (number.span.start.column, number.span.end.column), (2, len(text) + 2)
                )

    def test_minus_and_dot_boundaries_are_separate_tokens(self):
        cases = [
            ("-3.5", [("MINUS", "-"), ("FLOAT", "3.5")]),
            (".5", [("DOT", "."), ("INTEGER", "5")]),
            ("5.", [("INTEGER", "5"), ("DOT", ".")]),
            ("5.foo", [("INTEGER", "5"), ("DOT", "."), ("IDENT", "foo")]),
            ("r.score", [("IDENT", "r"), ("DOT", "."), ("IDENT", "score")]),
            ("1e2+3", [("FLOAT", "1e2"), ("PLUS", "+"), ("INTEGER", "3")]),
        ]
        for text, expected in cases:
            with self.subTest(text=text):
                tokens = _scan(text)
                self.assertEqual(
                    [(token.kind.name, token.lexeme) for token in tokens[:len(expected)]],
                    expected,
                )

    def test_invalid_exponents_suffix_and_nonfinite_literals(self):
        cases = [
            ("1e", "exponent"), ("1e+", "exponent"), ("1e-", "exponent"),
            ("1e+ ", "exponent"), ("1e9999", "non-finite"),
            ("12abc", "suffix"), ("0x10", "suffix"), ("1_000", "suffix"),
            ("1.2q", "suffix"), ("1e2a", "suffix"),
        ]
        for text, message in cases:
            with self.subTest(text=text), self.assertRaises(WyjError) as caught:
                _scan(" " + text)
            self.assertEqual(caught.exception.code, ErrorCode.LEX)
            self.assertIn(message, caught.exception.message)
            self.assertEqual(caught.exception.span.start.column, 2)

    def test_non_ascii_digit_does_not_extend_literal(self):
        with self.assertRaises(WyjError) as caught:
            _scan("1２")
        self.assertEqual(caught.exception.code, ErrorCode.LEX)
        self.assertEqual(caught.exception.span.start.column, 2)

    def test_integer_host_limit_is_reported_as_resource_error(self):
        limit = sys.int_info.str_digits_check_threshold
        original = sys.get_int_max_str_digits()
        self.addCleanup(sys.set_int_max_str_digits, original)
        sys.set_int_max_str_digits(limit)
        self.assertEqual(_scan("9" * limit)[0].value, 10**limit - 1)
        with self.assertRaises(WyjError) as caught:
            _scan("9" * (limit + 1))
        self.assertEqual(caught.exception.code, ErrorCode.RESOURCE)
        self.assertEqual(caught.exception.span.start.column, 1)
        self.assertEqual(caught.exception.span.end.column, limit + 2)

    def test_special_spellings_remain_identifiers(self):
        tokens = _scan("NaN nan inf True None")[:5]
        self.assertEqual([token.kind for token in tokens], [TokenKind.IDENT] * 5)
        self.assertEqual([token.value for token in tokens], ["NaN", "nan", "inf", "True", "None"])
