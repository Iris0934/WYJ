"""验证 LANGUAGE.md §3.1–3.4 的 ASCII 名称、保留字和符号。"""

import unittest

from interpreter.errors import ErrorCode, WyjError
from interpreter.lexer import Lexer
from interpreter.source import normalize_source
from interpreter.tokens import TokenKind


def _scan(text: str):
    """通过公开词法接口扫描拼写测试的单行源码。"""
    return Lexer(normalize_source(text.encode(), "names.wyj")).tokenize()


class NameAndSymbolTests(unittest.TestCase):
    """从规范独立写出名称与符号的预期。"""

    def test_names_scan_before_classifying_keywords(self):
        tokens = _scan("letter\t_x1 Let true True None print len")
        words = ["letter", "_x1", "Let", "true", "True", "None", "print", "len"]
        self.assertEqual([token.lexeme for token in tokens[:8]], words)
        self.assertEqual(
            [token.kind for token in tokens[:8]],
            [TokenKind.IDENT] * 3 + [TokenKind.TRUE] + [TokenKind.IDENT] * 4,
        )
        self.assertEqual([token.value for token in tokens[:8]], words[:3] + [None] + words[4:])
        self.assertEqual([token.span.start.column for token in tokens[:8]],
                         [1, 8, 12, 16, 21, 26, 31, 37])

    def test_all_keywords_have_distinct_kinds(self):
        words = (
            "let record true false null when otherwise do end while repeat times "
            "break continue fn return and or not"
        )
        tokens = _scan(words)[:19]
        self.assertEqual([token.kind.name for token in tokens],
                         [word.upper() for word in words.split()])
        self.assertTrue(all(token.value is None for token in tokens))

    def test_symbol_scanning_prefers_longest_match(self):
        tokens = _scan(":=:// /==!=< <= > >=")[:10]
        self.assertEqual(
            [(token.kind.name, token.lexeme, token.span.start.column) for token in tokens],
            [
                ("ASSIGN", ":=", 1), ("COLON", ":", 3), ("FLOOR_DIV", "//", 4),
                ("SLASH", "/", 7), ("EQ", "==", 8), ("NE", "!=", 10), ("LT", "<", 12),
                ("LE", "<=", 14), ("GT", ">", 17), ("GE", ">=", 19),
            ],
        )

    def test_remaining_single_character_symbols_are_distinct(self):
        self.assertEqual(
            [(token.kind.name, token.lexeme) for token in _scan("+-*%()[]{},.")[:12]],
            list(zip(
                ["PLUS", "MINUS", "STAR", "PERCENT", "LPAREN", "RPAREN", "LBRACKET",
                 "RBRACKET", "LBRACE", "RBRACE", "COMMA", "DOT"],
                "+-*%()[]{},.",
            )),
        )

    def test_rejects_undefined_symbols_and_non_ascii_names_or_spacing(self):
        for invalid in ("=", "!", ";", "中", "\u00a0", "\u3000"):
            with self.subTest(invalid=invalid), self.assertRaises(WyjError) as caught:
                _scan("ok\t" + invalid)
            error = caught.exception
            self.assertEqual(error.code, ErrorCode.LEX)
            self.assertEqual(error.span.start.column, 4)
            self.assertEqual(error.span.end.column, 5)
