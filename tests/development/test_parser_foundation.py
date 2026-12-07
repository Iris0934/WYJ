"""核对 AST 的源码区间及 LANGUAGE.md §12 的 Parser 游标基础。"""

import unittest

from interpreter import ast_nodes as ast
from interpreter.errors import ErrorCode, WyjError, format_diagnostic
from interpreter.lexer import Lexer
from interpreter.parser import Parser
from interpreter.source import normalize_source
from interpreter.source_positions import SourcePosition, SourceSpan
from interpreter.tokens import TokenKind


def _tokens(text: str):
    """使用真实 Lexer 构造 Parser 输入。"""
    return Lexer(normalize_source(text.encode(), "parser.wyj")).tokenize()


def _span(start: int, end: int) -> SourceSpan:
    """构造一行内已知的半开源码区间。"""
    return SourceSpan("parser.wyj", SourcePosition(start, 1, start + 1),
                      SourcePosition(end, 1, end + 1))


class AstFoundationTests(unittest.TestCase):
    """直接核对节点的结构契约，阶段内的解析测试另行执行。"""

    def test_record_retains_order_duplicates_and_field_locations(self):
        a = ast.Name("x", span=_span(8, 9))
        b = ast.Name("x", span=_span(14, 15))
        one = ast.Literal(1, span=_span(11, 12))
        two = ast.Literal(2, span=_span(17, 18))
        record = ast.RecordLiteral([
            ast.RecordField(a, one, span=_span(8, 12)),
            ast.RecordField(b, two, span=_span(14, 18)),
        ], span=_span(0, 19))
        self.assertEqual((record.span.start.column, record.span.end.column), (1, 20))
        self.assertEqual([(f.name.text, f.value.value) for f in record.fields], [("x", 1), ("x", 2)])
        self.assertEqual([f.name.span.start.column for f in record.fields], [9, 15])

    def test_target_separates_root_name_and_ordered_suffixes(self):
        root = ast.Name("a", span=_span(0, 1))
        index = ast.IndexAccess(ast.Literal(0, span=_span(2, 3)), span=_span(1, 4))
        field = ast.FieldAccess(ast.Name("x", span=_span(5, 6)), span=_span(4, 6))
        target = ast.AssignmentTarget(root, [index, field], span=_span(0, 6))
        self.assertIs(target.name, root)
        self.assertEqual(target.suffixes, [index, field])
        self.assertEqual(target.span.end.column, 7)

    def test_function_parameters_and_branches_keep_their_source_order(self):
        name = ast.Name("f", span=_span(3, 4))
        params = [ast.Name("b", span=_span(5, 6)), ast.Name("a", span=_span(8, 9))]
        body = ast.Block([], span=_span(13, 13))
        fn = ast.FunctionDef(name, params, body, span=_span(0, 16))
        first = ast.ConditionalBranch(ast.Literal(False, span=_span(1, 2)), body, span=_span(0, 2))
        second = ast.ConditionalBranch(ast.Literal(True, span=_span(4, 5)), body, span=_span(3, 5))
        when = ast.When([first, second], None, span=_span(0, 8))
        self.assertEqual([parameter.text for parameter in fn.parameters], ["b", "a"])
        self.assertEqual(when.branches, [first, second])


class CursorTests(unittest.TestCase):
    """覆盖前瞻、失败不推进和 EOF 边界。"""

    def test_match_and_peek_preserve_order_without_overconsuming(self):
        parser = Parser(_tokens("x"))
        self.assertIs(parser._peek(1).kind, TokenKind.NEWLINE)
        self.assertIsNone(parser._match(TokenKind.LET))
        self.assertEqual(parser._expect(TokenKind.IDENT).lexeme, "x")
        self.assertIs(parser._advance().kind, TokenKind.NEWLINE)
        self.assertIs(parser._advance().kind, TokenKind.EOF)
        self.assertIs(parser._peek(3).kind, TokenKind.EOF)
        self.assertIs(parser._advance().kind, TokenKind.EOF)

    def test_missing_eof_and_early_eof_are_rejected_at_the_boundary(self):
        stream = _tokens("x")
        for invalid, position in ((stream[:-1], _span(1, 1)), ([stream[-1], *stream], stream[-1].span)):
            with self.subTest(invalid=invalid):
                with self.assertRaises(WyjError) as caught:
                    Parser(invalid)
                self.assertEqual(caught.exception.code, ErrorCode.SYNTAX)
                self.assertEqual(caught.exception.span, position)
        with self.assertRaises(WyjError):
            Parser([])

    def test_unexpected_token_and_eof_report_precise_positions(self):
        source = Parser(_tokens("x"))
        with self.assertRaises(WyjError) as caught:
            source._expect(TokenKind.LET)
        self.assertEqual(caught.exception.span, _span(0, 1))
        self.assertEqual(format_diagnostic(caught.exception),
                         "parser.wyj:1:1: SyntaxError [E_SYNTAX]: expected LET, found 'x'")
        with self.assertRaises(WyjError) as eof:
            Parser(_tokens(""))._expect(TokenKind.IDENT, "a name")
        self.assertEqual(eof.exception.span, _span(0, 0))
        self.assertIn("end of input", eof.exception.message)

    def test_parse_empty_input_and_blank_lines(self):
        for source in ("", "\n# none\n"):
            with self.subTest(source=source):
                tokens = _tokens(source)
                program = Parser(tokens).parse()
                self.assertEqual(program.items, [])
                self.assertEqual(program.span.start, tokens[0].span.start)
                self.assertEqual(program.span.end, tokens[-1].span.end)
