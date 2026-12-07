"""验证 LANGUAGE.md §2、§3.3 和 §12 的逻辑行与输入结束边界。"""

import unittest

from interpreter.errors import ErrorCode, WyjError
from interpreter.lexer import Lexer
from interpreter.source import normalize_source
from interpreter.source_positions import SourcePosition, SourceSpan
from interpreter.tokens import Token, TokenKind


def _scan(text: str) -> list[Token]:
    """从物理源码中取得含边界标记的完整 Token 流。"""
    return Lexer(normalize_source(text.encode(), "lines.wyj")).tokenize()


class LogicalLineTests(unittest.TestCase):
    """区分物理行与语法分析器消费的逻辑行。"""

    def test_empty_or_comment_only_file_has_no_synthetic_newline(self):
        for source in ("", " \t", "# 中文🙂) ; //", "\t# 注释"):
            position = SourcePosition(len(source), 1, len(source) + 1)
            span = SourceSpan("lines.wyj", position, position)
            with self.subTest(source=source):
                self.assertEqual(_scan(source), [Token(TokenKind.EOF, "", None, span)])

    def test_blank_physical_lines_and_comment_line_endings_are_preserved(self):
        tokens = _scan("\t\n# 你好\n\n")
        self.assertEqual([token.kind.name for token in tokens],
                         ["NEWLINE", "NEWLINE", "NEWLINE", "EOF"])
        self.assertEqual([token.lexeme for token in tokens], ["\n", "\n", "\n", ""])
        self.assertEqual(
            [token.span.start for token in tokens],
            [SourcePosition(1, 1, 2), SourcePosition(6, 2, 5),
             SourcePosition(7, 3, 1), SourcePosition(8, 4, 1)],
        )

    def test_synthetic_newline_uses_eof_position_without_moving_cursor(self):
        source = "let n := 1 # 中文"
        tokens = _scan(source)
        self.assertEqual([token.kind.name for token in tokens],
                         ["LET", "IDENT", "ASSIGN", "INTEGER", "NEWLINE", "EOF"])
        end = SourcePosition(len(source), 1, len(source) + 1)
        self.assertEqual(tokens[-2].span, SourceSpan("lines.wyj", end, end))
        self.assertEqual((tokens[-2].lexeme, tokens[-1].span), ("", tokens[-2].span))

    def test_real_newline_prevents_extra_newline_before_eof(self):
        tokens = _scan("a # comment\n \t# final")
        self.assertEqual([token.kind.name for token in tokens], ["IDENT", "NEWLINE", "EOF"])
        self.assertEqual(tokens[-2].lexeme, "\n")
        self.assertEqual(tokens[-2].span.end, SourcePosition(12, 2, 1))
        self.assertEqual(tokens[-1].span.start.column, 10)

    def test_nested_brackets_suppress_newlines_and_ignore_string_comment_brackets(self):
        source = 'let data := (\n [record {\n n: "([)]", # ]\n }]\n)\nprint(data)'
        tokens = _scan(source)
        self.assertEqual(
            [token.kind.name for token in tokens],
            ["LET", "IDENT", "ASSIGN", "LPAREN", "LBRACKET", "RECORD", "LBRACE",
             "IDENT", "COLON", "STRING", "COMMA", "RBRACE", "RBRACKET", "RPAREN",
             "NEWLINE", "IDENT", "LPAREN", "IDENT", "RPAREN", "NEWLINE", "EOF"],
        )
        self.assertEqual(tokens[9].value, "([)]")
        self.assertEqual((tokens[9].span.start.line, tokens[9].span.start.column), (3, 5))
        self.assertEqual((tokens[14].span.start.line, tokens[14].span.start.column), (5, 2))
        self.assertEqual((tokens[-1].span.start.line, tokens[-1].span.start.column), (6, 12))

    def test_lf_and_crlf_match_and_indentation_changes_only_positions(self):
        source = "let a := (\n  1 +\n\t2\n)\n"
        tokens = _scan(source)
        self.assertEqual(tokens, _scan(source.replace("\n", "\r\n")))
        less_indented = _scan("let a := (\n1 +\n2\n)\n")
        self.assertEqual([(t.kind, t.value) for t in tokens],
                         [(t.kind, t.value) for t in less_indented])
        self.assertEqual(tokens[4].span.start.column, 3)
        self.assertEqual(less_indented[4].span.start.column, 1)

    def test_outside_operator_keeps_line_boundary_for_parser(self):
        tokens = _scan("let value := 1 +\n    2")
        self.assertEqual([token.kind.name for token in tokens],
                         ["LET", "IDENT", "ASSIGN", "INTEGER", "PLUS", "NEWLINE",
                          "INTEGER", "NEWLINE", "EOF"])
        self.assertEqual((tokens[5].span.start.line, tokens[5].span.start.column), (1, 17))
        self.assertEqual((tokens[6].span.start.line, tokens[6].span.start.column), (2, 5))

    def test_bracket_errors_have_syntax_code_and_exact_position(self):
        cases = [
            ("([)]", "expected ']'", 1, 3),
            ("\n\t}", "unexpected bracket", 2, 2),
            ("(\n [# ]", "unclosed bracket '['", 2, 2),
            ("(", "unclosed bracket '('", 1, 1),
        ]
        for source, diagnostic, line, column in cases:
            with self.subTest(source=source), self.assertRaises(WyjError) as caught:
                _scan(source)
            error = caught.exception
            self.assertEqual(error.code, ErrorCode.SYNTAX)
            self.assertIn(diagnostic, error.message)
            self.assertEqual((error.span.start.line, error.span.start.column), (line, column))
