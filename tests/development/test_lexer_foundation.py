"""验证 LANGUAGE.md §2.1、§3.5 与 §13.2 所要求的扫描基础。"""

from codecs import BOM_UTF8
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from interpreter.errors import ErrorCode, WyjError, format_diagnostic
from interpreter.lexer import Lexer
from interpreter.source import normalize_source, read_source
from interpreter.source_positions import SourcePosition, SourceSpan
from interpreter.tokens import Token, TokenKind


class SourceTests(unittest.TestCase):
    """按实际输入字节验证规范化及源诊断。"""

    def test_normalizes_single_bom_and_crlf(self):
        data = BOM_UTF8 + "中\r\n\t文\n".encode()
        self.assertEqual(normalize_source(data, "code.wyj").text, "中\n\t文\n")

    def test_retains_second_bom_as_source_character(self):
        self.assertEqual(normalize_source(BOM_UTF8 * 2, "bom.wyj").text, "\ufeff")
        self.assertEqual(normalize_source(b"", "empty.wyj").text, "")

    def test_invalid_utf8_has_normalized_position(self):
        data = BOM_UTF8 + "中\r\n\t文".encode() + b"\xff"
        with self.assertRaises(WyjError) as caught:
            normalize_source(data, "bad.wyj")
        error = caught.exception
        self.assertEqual(error.code, ErrorCode.SOURCE)
        self.assertEqual(error.span.start, SourcePosition(4, 2, 3))
        self.assertEqual(error.span.start, error.span.end)
        self.assertEqual(
            format_diagnostic(error),
            "bad.wyj:2:3: SourceError [E_SOURCE]: invalid UTF-8 encoding",
        )

    def test_isolated_cr_and_nul_are_source_errors_even_in_comments_or_strings(self):
        for data, char_name, offset in ((b"# x\r", "CR", 3), (b'"x\x00"', "NUL", 2)):
            with self.subTest(data=data), self.assertRaises(WyjError) as caught:
                normalize_source(data, "bad.wyj")
            self.assertEqual(caught.exception.code, ErrorCode.SOURCE)
            self.assertIn(char_name, caught.exception.message)
            self.assertEqual(
                caught.exception.span,
                SourceSpan(
                    "bad.wyj",
                    SourcePosition(offset, 1, offset + 1),
                    SourcePosition(offset + 1, 1, offset + 2),
                ),
            )

    def test_reads_path_as_bytes_and_maps_missing_file(self):
        with TemporaryDirectory() as directory:
            path = Path(directory, "example.txt")
            path.write_bytes(BOM_UTF8 + b" \r\n")
            self.assertEqual(read_source(path).text, " \n")
            path = path.with_name("missing.wyj")
            with self.assertRaises(WyjError) as caught:
                read_source(path)
            self.assertEqual(caught.exception.code, ErrorCode.SOURCE)
            self.assertIn(str(path), caught.exception.message)


class CursorTests(unittest.TestCase):
    """用 Unicode 码点检查游标和 Token 区间。"""

    def test_peek_does_not_move_and_advance_counts_physical_positions(self):
        lexer = Lexer(normalize_source("\t中🙂\r\nZ".encode(), "code.wyj"))
        self.assertEqual(lexer._peek(2), "🙂")
        self.assertEqual(lexer._position(), SourcePosition(0, 1, 1))
        for char, position in [
            ("\t", SourcePosition(1, 1, 2)),
            ("中", SourcePosition(2, 1, 3)),
            ("🙂", SourcePosition(3, 1, 4)),
            ("\n", SourcePosition(4, 2, 1)),
            ("Z", SourcePosition(5, 2, 2)),
            ("", SourcePosition(5, 2, 2)),
        ]:
            with self.subTest(char=char):
                self.assertEqual(lexer._advance(), char)
                self.assertEqual(lexer._position(), position)

    def test_empty_and_whitespace_have_exact_eof_position(self):
        for text in ("", " \t"):
            position = SourcePosition(len(text), 1, len(text) + 1)
            lexer = Lexer(normalize_source(text.encode(), "empty.wyj"))
            span = SourceSpan("empty.wyj", position, position)
            expected = [Token(TokenKind.EOF, "", None, span)]
            with self.subTest(text=text):
                self.assertEqual(lexer.tokenize(), expected)
                self.assertEqual(lexer.tokenize(), expected)

    def test_unrecognized_character_produces_classified_diagnostic(self):
        lexer = Lexer(normalize_source(b"\t;", "bad.wyj"))
        with self.assertRaises(WyjError) as caught:
            lexer.tokenize()
        self.assertEqual(caught.exception.code, ErrorCode.LEX)
        self.assertEqual(caught.exception.span.start, SourcePosition(1, 1, 2))
        self.assertEqual(caught.exception.span.end, SourcePosition(2, 1, 3))
