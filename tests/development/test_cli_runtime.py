"""用独立 WYJ 文件及 CLI 进程验证 LANGUAGE.md §2.3、§4–8、§11、§13。"""

from io import StringIO
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from interpreter.builtin_functions import BUILTIN_FUNCTIONS
from interpreter.builtin_signatures import BUILTIN_ARITIES
from interpreter.errors import ErrorCode, WyjError
from interpreter.interpreter import Interpreter
from interpreter.lexer import Lexer
from interpreter.parser import Parser
from interpreter.source import normalize_source
from interpreter.static_checker import StaticChecker
from main import main


ROOT = Path(__file__).resolve().parents[2]


class CliRuntimeTests(unittest.TestCase):
    """按原始字节检查完整解释执行的输出、诊断和退出状态。"""

    def invoke(self, *args, stdin_data=None):
        return subprocess.run(
            [sys.executable, "-B", str(ROOT / "main.py"), *args],
            cwd=ROOT,
            stdin=subprocess.DEVNULL if stdin_data is None else None,
            input=stdin_data,
            capture_output=True,
            timeout=5,
        )

    def run_script(self, source, suffix=".wyj", *, stdin_data=None):
        data = source.encode("utf-8") if isinstance(source, str) else source
        with TemporaryDirectory() as temp:
            script = Path(temp) / f"source with spaces{suffix}"
            script.write_bytes(data)
            return self.invoke(str(script), stdin_data=stdin_data)

    def assert_success(self, result, stdout=""):
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, stdout.encode("utf-8"))
        self.assertEqual(result.stderr, b"")

    def assert_error(self, result, code, stdout="", location=None):
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, stdout.encode("utf-8"))
        stderr = result.stderr.decode("utf-8")
        self.assertIn(f"[{code}]", stderr)
        self.assertNotIn("Traceback", stderr)
        if location is not None:
            self.assertIn(location, stderr)

    def assert_diagnostic(self, result, line, column, diagnostic, stdout=""):
        """逐项验证一条诊断及流边界，路径前缀由临时源文件产生。"""
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertEqual(result.stdout, stdout.encode("utf-8"))
        prefix, marker, actual = result.stderr.decode("utf-8").partition("source with spaces.wyj:")
        self.assertEqual(marker, "source with spaces.wyj:")
        self.assertTrue(Path(prefix).is_absolute(), prefix)
        self.assertEqual(actual, f"{line}:{column}: {diagnostic}\n")

    def test_real_example_runs_full_pipeline(self):
        result = self.invoke(str(ROOT / "examples" / "phase_04_basics.wyj"))
        self.assert_success(result, "7\n小王 的平均分：90.0\n90\nfalse\n")

    def test_empty_comment_only_no_final_lf_and_crlf(self):
        self.assert_success(self.run_script(""))
        self.assert_success(self.run_script("# only a comment"))
        for code in (b"let x := 2\nprint(x)", b"  let x := 2\r\n\tprint(x)"):
            with self.subTest(code=code):
                self.assert_success(self.run_script(code), "2\n")

    def test_cli_accepts_standard_and_other_extensions(self):
        for suffix in (".wyj", ".txt"):
            with self.subTest(suffix=suffix):
                self.assert_success(self.run_script("print(7)", suffix), "7\n")

    def test_cli_reports_argument_file_and_encoding_errors(self):
        self.assert_error(self.invoke(), "E_SOURCE")
        self.assert_error(self.invoke("first.wyj", "second.wyj"), "E_SOURCE")
        with TemporaryDirectory() as temp:
            self.assert_error(self.invoke(str(Path(temp) / "missing.wyj")), "E_SOURCE")
        self.assert_error(self.run_script(b'print(1)\n\xff'), "E_SOURCE", location=":2:1:")

    def test_full_frontend_rejects_before_any_script_output(self):
        for tail, code in (
            ("let x := 1 +\n2", "E_SYNTAX"), (".5", "E_SYNTAX"), ("5.", "E_SYNTAX"),
            ("let x := 1;", "E_LEX"), ("let print := 7", "E_STATIC"),
            ("when false do\n    break\nend", "E_STATIC"),
        ):
            with self.subTest(tail=tail):
                self.assert_error(self.run_script('print("start")\n' + tail), code)

    def test_runtime_error_keeps_prior_output_and_location(self):
        result = self.run_script('print("start")\nlet n := 7 / 0\nprint("later")')
        self.assert_error(result, "E_ZERO", "start\n", ":2:12:")
        self.assert_error(self.run_script("let value := 5.foo"), "E_TYPE", location=":1:15:")

    def test_print_and_str_share_exact_scalar_formats(self):
        script = (
            'print(" 你好 ")\nprint("")\nprint("a\\nb")\nprint(4/2)\nprint(-0.0)\n'
            "print(true)\nprint(false)\nprint(null)\nprint(print(42))\n"
            'print(str(-7)+"|"+str(2.0)+"|"+str(false)+"|"+str(null)+"|"+str("字"))'
        )
        self.assert_success(
            self.run_script(script), " 你好 \n\na\nb\n2.0\n-0.0\ntrue\nfalse\nnull\n42\nnull\n-7|2.0|false|null|字\n"
        )

    def test_len_counts_unicode_codepoints_and_elements(self):
        self.assert_success(self.run_script('print(len("你好é😊"))\nprint(len([null, 1]))'), "5\n2\n")

    def test_append_remove_and_cycles_keep_reference_semantics(self):
        script = (
            "let a := [10,20]\nlet b := a\nprint(append(a,a))\n"
            "print(a[2] == a)\nprint(a == [10,20,a])\nprint(remove_at(b,0))\n"
            "print(a[0])\nprint(len(a))\nprint(remove_at(a,1) == a)"
        )
        self.assert_success(self.run_script(script), "null\ntrue\nfalse\n10\n20\n2\ntrue\n")

    def test_builtins_reject_types_and_invalid_indices(self):
        for script, code in (
            ("print([])", "E_TYPE"), ("print(record {})", "E_TYPE"),
            ("str([])", "E_TYPE"), ("str(record {})", "E_TYPE"), ("len(null)", "E_TYPE"),
            ("len(record {})", "E_TYPE"), ('append("a", 1)', "E_TYPE"),
            ('remove_at("a", 0)', "E_TYPE"), ("remove_at([0], false)", "E_TYPE"),
            ("remove_at([0], 0.0)", "E_TYPE"),
            ("remove_at([0], -1)", "E_INDEX"), ("remove_at([], 0)", "E_INDEX"),
        ):
            with self.subTest(script=script):
                self.assert_error(self.run_script(script), code)

    def test_name_and_arity_checked_before_evaluating_arguments(self):
        for script, code in (
            ("missing(print(1))", "E_NAME"), ("print(print(1), 2)", "E_ARITY"),
            ("print()", "E_ARITY"), ("let thing := 3\nthing(print(1))", "E_NAME"),
        ):
            with self.subTest(script=script):
                self.assert_error(self.run_script(script), code)

    def test_arguments_and_composite_items_execute_left_to_right(self):
        script = (
            "let first := []\nlet second := []\nlet queue := [first, second]\n"
            "append(remove_at(queue, 0), remove_at(queue, 0))\n"
            "print(len(first))\nprint(first[0] == second)\n"
            "let x := [print(1), print(2)]\n"
            "let r := record {a: print(3), b: print(4)}\n"
            "let a := [10, 20]\nprint(remove_at(a, 0) - remove_at(a, 0))"
        )
        self.assert_success(self.run_script(script), "1\ntrue\n1\n2\n3\n4\n-10\n")
        self.assert_error(self.run_script('print(missing + print("right"))'), "E_NAME")
        self.assert_error(self.run_script('print(true + print("right"))'), "E_TYPE", "right\n")

    def test_short_circuit_skips_builtin_side_effects(self):
        script = 'print(false and print("skip"))\nprint(true or missing)\nprint(false or 3)'
        self.assert_error(self.run_script(script), "E_TYPE", "false\ntrue\n")

    def test_assignment_target_is_captured_before_rhs_and_rechecked(self):
        self.assert_success(
            self.run_script("let a := [4]\nlet indices := [0]\na[remove_at(indices, 0)] := 9\nprint(a[0])"),
            "9\n",
        )
        self.assert_error(
            self.run_script('let a := [4]\na[len(a)] := print("skip")'), "E_INDEX"
        )
        self.assert_error(
            self.run_script("let a := [4]\nprint(a[0])\na[0] := remove_at(a, 0)"),
            "E_INDEX", "4\n", ":3:2:",
        )

    def test_phase_05_01_selects_first_match_with_nested_and_empty_blocks(self):
        script = """when false do
    print(missing)
otherwise when true do
    when false do
    otherwise
        print("chosen")
    end
otherwise when missing do
    print("later")
otherwise
    print("fallback")
end
when true do
otherwise
    print(missing)
end
when false do
    print(missing)
end"""
        self.assert_success(self.run_script(script), "chosen\n")

    def test_phase_05_01_block_bindings_use_current_environment(self):
        self.assert_success(
            self.run_script("let n := 1\nwhen true do\n    let n := n + 1\n    let visible := n\nend\nprint(visible)\nprint(n)"),
            "2\n2\n",
        )
        self.assert_error(
            self.run_script("when false do\n    let hidden := 7\nend\nprint(hidden)"),
            "E_NAME", location=":4:7:",
        )

    def test_phase_05_01_checks_conditions_and_validates_whole_program(self):
        self.assert_error(self.run_script("when 1 do\nend"), "E_TYPE", location=":1:6:")
        self.assert_error(
            self.run_script('print("start")\nwhen false do\n    break\nend'),
            "E_STATIC",
        )

    def test_phase_05_02_while_rechecks_after_continue_in_current_scope(self):
        script = """while false do
    print(missing)
end
let i := 0
while i < 3 do
    i := i + 1
    let last := i
    when i == 2 do
        continue
    end
    print(i)
end
print(last)"""
        self.assert_success(self.run_script(script), "1\n3\n3\n")
        script = 'let go := true\nwhile go do\n    go := 0\n    continue\nend'
        self.assert_error(self.run_script(script), "E_TYPE", location=":2:7:")

    def test_phase_05_02_repeat_fixes_count_and_continue_consumes_iteration(self):
        script = """repeat 0 times do
    print(missing)
end
let n := [3]
let iterations := 0
repeat remove_at(n, 0) times do
    iterations := iterations + 1
    append(n, 42)
    let retained := len(n)
    continue
    print(missing)
end
print(iterations)
print(retained)"""
        self.assert_success(self.run_script(script), "3\n3\n")
        script = "let n := 2\nrepeat n times do\n    n := 0\n    print(7)\nend"
        self.assert_success(self.run_script(script), "7\n7\n")

    def test_phase_05_02_nested_transfers_reach_only_the_nearest_loop(self):
        script = """let outer := 0
while outer < 2 do
    outer := outer + 1
    let inner := 0
    repeat 4 times do
        inner := inner + 1
        when inner == 1 do
            continue
        end
        print(outer * 10 + inner)
        break
    end
    let done := false
    while not done do
        done := true
        break
    end
    print(done)
end
repeat 2 times do
    while true do
        break
    end
    print("outer")
end"""
        self.assert_success(self.run_script(script), "12\ntrue\n22\ntrue\nouter\nouter\n")

    def test_phase_05_02_invalid_count_and_dead_jump_fail_at_correct_stage(self):
        for value, code in (("-1", "E_RANGE"), ("2.0", "E_TYPE"), ("true", "E_TYPE")):
            with self.subTest(value=value):
                self.assert_error(self.run_script(f"repeat {value} times do\nend"), code, location=":1:8:")
        self.assert_error(
            self.run_script('print("start")\nwhen false do\n    continue\nend'),
            "E_STATIC",
        )

    def test_phase_05_03_forward_registration_and_separate_names(self):
        script = """let greet := "binding"
print(greet)
print(greet("Alice"))
fn greet(name) do
    print("Hi " + name)
end"""
        self.assert_success(self.run_script(script), "binding\nHi Alice\nnull\n")
        self.assert_error(
            self.run_script("read()\nlet n := 1\nfn read() do\n    print(n)\nend"), "E_NAME"
        )

    def test_phase_05_03_global_parent_and_local_shadowing(self):
        script = """let count := 1
fn update() do
    count := count + 1
end
fn shadow() do
    let count := count + 99
    update()
    print(count)
end
shadow()
print(count)"""
        self.assert_success(self.run_script(script), "100\n2\n")
        script = """fn caller() do
    let local := "hidden"
    callee()
end
fn callee() do
    print(local)
end
caller()"""
        self.assert_error(self.run_script(script), "E_NAME", location=":6:11:")

    def test_phase_05_03_call_checks_names_and_arity_before_side_effects(self):
        before = """fn f(a, b) do
    print(a)
    print(b)
end
fn side() do
    print("argument")
end
"""
        for tail, code in (
            ("missing(side())", "E_NAME"),
            ("f(side())", "E_ARITY"),
            ("f(side(), 1, 2)", "E_ARITY"),
            ("f(missing, side())", "E_NAME"),
        ):
            with self.subTest(tail=tail):
                self.assert_error(self.run_script(before + tail), code)
        self.assert_success(
            self.run_script(before + 'f(print("left"), print("right"))'),
            "left\nright\nnull\nnull\n",
        )

    def test_phase_05_04_forward_return_and_direct_and_mutual_recursion(self):
        script = """print(factorial(5))
fn factorial(n) do
    when n <= 1 do
        return 1
    end
    let partial := factorial(n - 1)
    return n * partial
end
fn even(n) do
    when n == 0 do
        return true
    end
    return odd(n - 1)
end
fn odd(n) do
    when n == 0 do
        return false
    end
    return even(n - 1)
end
print(even(8))
print(odd(8))
print(odd(7))"""
        self.assert_success(self.run_script(script), "120\ntrue\nfalse\ntrue\n")

    def test_phase_05_04_returns_cross_nested_loops_and_stop_one_invocation(self):
        script = """fn search() do
    repeat 2 times do
        while true do
            when true do
                return [9]
            end
        end
    end
    print(missing)
end
fn empty() do
    return
    print(missing)
end
fn caller() do
    repeat 2 times do
        print(search()[0])
        print(empty())
    end
    return 3.5
end
caller()
print(caller())"""
        self.assert_success(self.run_script(script), "9\nnull\n9\nnull\n9\nnull\n9\nnull\n3.5\n")
        bad = 'print("start")\nfn bad() do\n    break\nend\nrepeat 1 times do\n    bad()\nend'
        self.assert_error(self.run_script(bad), "E_STATIC")

    def test_phase_05_04_parameter_rebinding_and_object_sharing(self):
        script = """let n := 1
let a := [1]
let r := record {value: 1}
fn rewrite(n, a, r) do
    n := n + 1
    a[0] := 9
    r.value := 8
    a := [100]
    r := record {value: 200}
    return [n, a, r]
end
let values := rewrite(n, a, r)
print(n)
print(a[0])
print(r.value)
print(values[0])
print(values[1][0])
print(values[2].value)"""
        self.assert_success(self.run_script(script), "1\n9\n8\n2\n100\n200\n")

    def test_phase_05_04_user_function_effects_follow_evaluation_order(self):
        preface = """fn mark(x) do
    print(x)
    return x
end
fn pair(a, b) do
    return a + b
end
"""
        script = """print(mark(1) + mark(2) * mark(3))
let a := [mark(4), mark(5)]
let r := record {left: mark(6), right: mark(7)}
print(pair(mark(8), mark(9)))
print(false and mark(10))
print(true or mark(11))"""
        self.assert_success(
            self.run_script(preface + script),
            "1\n2\n3\n7\n4\n5\n6\n7\n8\n9\n17\nfalse\ntrue\n",
        )
        for tail, code, stdout in (
            ("missing(mark(1))", "E_NAME", ""),
            ("pair(mark(1))", "E_ARITY", ""),
            ("pair(mark(1), 2, 3)", "E_ARITY", ""),
            ("pair(missing, mark(1))", "E_NAME", ""),
            ("print(missing + mark(1))", "E_NAME", ""),
            ("print(true + mark(1))", "E_TYPE", "1\n"),
        ):
            with self.subTest(tail=tail):
                self.assert_error(self.run_script(preface + tail), code, stdout)

    def test_phase_05_04_assignment_captures_target_before_rhs_rebinding(self):
        script = """let a := [10, 20]
let original := a
let i := 0
fn next_index() do
    i := i + 1
    print("index")
    return i - 1
end
fn replace() do
    a := [40, 50]
    print("rhs")
    return 99
end
a[next_index()] := replace()
print(i)
print(original[0])
print(a[0])"""
        self.assert_success(self.run_script(script), "index\nrhs\n1\n99\n40\n")

    def test_phase_05_04_shrinking_captured_array_keeps_effects_then_fails(self):
        script = """let items := [10]
fn index() do
    print("index")
    return 0
end
fn shrink() do
    remove_at(items, 0)
    print("rhs")
    print(len(items))
    return 99
end
items[index()] := shrink()"""
        self.assert_error(self.run_script(script), "E_INDEX", "index\nrhs\n0\n", ":12:6:")
        self.assert_error(self.run_script(script.rsplit("\n", 1)[0] + "\nitems[1] := shrink()"), "E_INDEX")

    def test_phase_05_04_recursion_limit_and_function_error_are_diagnostics(self):
        deep = 'print("start")\nfn deep() do\n    return deep()\nend\nprint(deep())'
        self.assert_error(self.run_script(deep), "E_RESOURCE", "start\n", ":3:12:")
        bad = 'fn fail() do\n    return 1 / 0\nend\nprint("start")\nrepeat 1 times do\n    fail()\nend'
        self.assert_error(self.run_script(bad), "E_ZERO", "start\n", ":2:14:")

    def test_phase_05_05_contains_is_literal_case_sensitive_and_accepts_empty(self):
        script = """print(contains("ABC", "BC"))
print(contains("ABC", "bc"))
print(contains("ABC", "[A]"))
print(contains("文字😊", "字😊"))
print(contains("ABC", ""))
print(contains("", ""))
print(contains("", "x"))"""
        self.assert_success(self.run_script(script), "true\nfalse\nfalse\ntrue\ntrue\ntrue\nfalse\n")

    def test_phase_05_05_array_and_scalar_builtins_use_existing_contracts(self):
        script = """let values := [10, 20]
let alias := values
print(append(alias, values))
print(values[2] == values)
print(remove_at(alias, 0))
print(values[0])
print(len(values))
print(len("é😊"))
print(str(true) + "|" + str(null) + "|" + str(2.0))"""
        self.assert_success(self.run_script(script), "null\ntrue\n10\n20\n2\n3\ntrue|null|2.0\n")

    def test_phase_05_05_fixed_arities_fail_before_arguments_run(self):
        for builtin, args in (
            ("len", ["[]"]), ("append", ["[]", "null"]), ("remove_at", ["[0]", "0"]),
            ("contains", ['"abc"', '"a"']), ("str", ["null"]),
        ):
            for actual in (args[:-1], [*args, 'print("skip")']):
                with self.subTest(builtin=builtin, actual=actual):
                    self.assert_error(
                        self.run_script(f"{builtin}({', '.join(actual)})"), "E_ARITY"
                    )

    def test_phase_05_05_invalid_types_and_indices(self):
        for script, code in (
            ("len(null)", "E_TYPE"), ("append(null, 0)", "E_TYPE"),
            ("remove_at(null, 0)", "E_TYPE"), ("remove_at([0], true)", "E_TYPE"),
            ("remove_at([0], 0.0)", "E_TYPE"), ("remove_at([0], -1)", "E_INDEX"),
            ("remove_at([0], 1)", "E_INDEX"), ('contains([], "")', "E_TYPE"),
            ('contains("", null)', "E_TYPE"), ("str([])", "E_TYPE"), ("str(record {})", "E_TYPE"),
        ):
            with self.subTest(script=script):
                self.assert_error(self.run_script(script), code)

    def test_phase_05_06_dispatch_has_all_twelve_declared_names(self):
        self.assertEqual(len(BUILTIN_ARITIES), 12)
        self.assertEqual(BUILTIN_FUNCTIONS.keys(), BUILTIN_ARITIES.keys())

    def test_phase_05_06_io_and_numeric_builtins_enforce_fixed_arity(self):
        for builtin, args in (
            ("print", ["0"]), ("input", ['"prompt"']), ("int", ["1"]), ("float", ["1"]),
            ("is_int", ['"1"']), ("is_float", ['"1"']), ("round", ["1.5", "0"]),
        ):
            for actual in (args[:-1], [*args, 'print("skip")']):
                with self.subTest(builtin=builtin, actual=actual):
                    self.assert_error(
                        self.run_script(f"{builtin}({', '.join(actual)})"), "E_ARITY"
                    )

    def test_phase_05_06_conversion_values_and_type_dispatch(self):
        script = """print(int(" +007 "))
print(int(-3.99))
print(int(12))
print(float(" -2.5E2 "))
print(float("12"))
print(float(12))
print(float(12.5))
print(float("-1e-9999"))"""
        self.assert_success(self.run_script(script), "7\n-3\n12\n-250.0\n12.0\n12.0\n12.5\n-0.0\n")
        for call in (
            "int(true)", "int([])", "float(null)", "float(false)", "float(record {})",
            "is_int(7)", "is_float(1.0)", "round(false, 0)", 'round("2.5", 0)',
            'input(1)', "print(record {})",
        ):
            with self.subTest(call=call):
                self.assert_error(self.run_script(call), "E_TYPE")

    def test_phase_05_06_numeric_text_boundaries(self):
        rows = (
            ("007", True, True), ("-12", True, True), (" +12 ", True, True),
            ("3.0", False, True), ("1e3", False, True), ("1.5E-2", False, True),
            ("", False, False), ("+", False, False), ("12 3", False, False),
            (".5", False, False), ("5.", False, False), ("1e", False, False),
            ("１２", False, False), ("1_000", False, False), ("nan", False, False),
            ("inf", False, False), ("1e9999", False, False),
        )
        source = "\n".join(
            f'print(is_int("{text}"))\nprint(is_float("{text}"))' for text, _, _ in rows
        )
        stdout = "".join(
            f"{str(integer).lower()}\n{str(floating).lower()}\n" for _, integer, floating in rows
        )
        self.assert_success(self.run_script(source), stdout)

        for builtin, text in (
            ("int", "1.0"), ("int", "1e3"), ("int", "１２"), ("int", "1_000"),
            ("float", ".5"), ("float", "5."), ("float", "nan"), ("float", "inf"),
            ("float", ""), ("float", "１２"), ("float", "1_000"),
        ):
            with self.subTest(builtin=builtin, text=text):
                self.assert_error(self.run_script(f'{builtin}("{text}")'), "E_CONVERT")
        self.assert_error(self.run_script('float("1e9999")'), "E_RANGE")
        self.assert_error(self.run_script("float(" + "9" * 400 + ")"), "E_RANGE")

    def test_phase_05_06_integer_parser_limit_only_affects_conversion(self):
        text = "9" * 5000
        script = f'let text := "{text}"\nprint(is_int(text))\nprint(int(text))'
        self.assert_error(self.run_script(script), "E_RESOURCE", "true\n", ":3:7:")

    def test_phase_05_06_round_preserves_type_and_uses_host_ties_to_even(self):
        script = """print(round(2.5, 0))
print(round(3.5, 0))
print(round(-2.5, 0))
print(round(3.14159, 2))
print(round(2.675, 2))
print(round(42, 5))
print(round(1.25, 999999999999999999999))"""
        self.assert_success(self.run_script(script), "2.0\n4.0\n-2.0\n3.14\n2.67\n42\n1.25\n")
        for digits, code in (("-1", "E_RANGE"), ("1.0", "E_TYPE"), ("true", "E_TYPE")):
            with self.subTest(digits=digits):
                self.assert_error(self.run_script(f"round(2.5, {digits})"), code)

    def test_phase_05_06_input_preserves_lines_and_only_fails_at_true_eof(self):
        script = 'repeat 3 times do\n    print("[" + input("读: ") + "]")\nend'
        self.assert_success(
            self.run_script(script, stdin_data=b"\n  Amy  \r\nlast"),
            "读: []\n读: [  Amy  ]\n读: [last]\n",
        )
        result = self.run_script('input("Name: ")', stdin_data=b"")
        self.assert_error(result, "E_INPUT", "Name: ", ":1:1:")
        self.assertTrue(result.stderr.endswith(b":1:1: RuntimeError [E_INPUT]: end of input\n"))

    def test_phase_05_07_language_student_example(self):
        example = ROOT / "examples" / "phase_05_students.wyj"
        result = self.invoke(str(example), stdin_data=b"Alice\n")
        self.assert_success(
            result,
            "请输入学生姓名：学生姓名：Alice\n平均成绩：90.0\n成绩评价：优秀\n"
            + "----------------\n" * 3,
        )

    def test_phase_05_07_composite_and_recursive_example(self):
        example = ROOT / "examples" / "phase_05_functions.wyj"
        self.assert_success(self.invoke(str(example)), "WYJ runtime\n2\n0\n7\n120\nfalse\n2.0\n")

    def test_phase_05_07_lex_parse_and_static_checks_finish_before_io(self):
        beginning = 'let response := input("prompt: ")\nprint(response)\n'
        for tail, code in (
            ("let invalid := 1;", "E_LEX"),
            ("while true do\n", "E_SYNTAX"),
            ("fn unused() do\n    when false do\n        continue\n    end\nend", "E_STATIC"),
            ("fn reserved(print) do\nend", "E_STATIC"),
            ("fn twice() do\nend\nfn twice() do\nend", "E_STATIC"),
            ("let r := record {a: 1, a: 2}", "E_STATIC"),
        ):
            with self.subTest(tail=tail):
                self.assert_error(self.run_script(beginning + tail, stdin_data=b"hello\n"), code)

    def test_phase_05_07_runtime_error_keeps_input_prompt_and_prior_output(self):
        script = """fn fail() do
    return 1 / 0
end
print(input("Name: "))
fail()
print("unreachable")"""
        result = self.run_script(script, stdin_data=b"Alice\n")
        self.assert_error(result, "E_ZERO", "Name: Alice\n", ":2:14:")
        self.assertTrue(result.stderr.endswith(b":2:14: RuntimeError [E_ZERO]: division by zero\n"))

    def test_phase_05_07_repeat_accepts_large_integer_until_break(self):
        script = """repeat 9999999999999999999999999999999 times do
    print(1)
    break
end"""
        self.assert_success(self.run_script(script), "1\n")

    def test_processes_start_without_previous_bindings(self):
        self.assert_success(self.run_script("let a := [1]\nprint(a[0])"), "1\n")
        self.assert_error(self.run_script("print(a[0])"), "E_NAME")

    def test_integer_text_limit_maps_to_resource_error(self):
        # 使用词法允许的短文本相乘，结果超过目标 Python 的默认 4300 位转换限制。
        literal = "9" * 1000
        for call in ("print(n*n*n*n*n)", "str(n*n*n*n*n)"):
            with self.subTest(call=call):
                self.assert_error(self.run_script(f"let n := {literal}\n{call}"), "E_RESOURCE")


    def test_phase_06_02_source_bytes_and_logical_lines(self):
        # 三种括号共享跨行规则，BOM 和 CRLF 不改变 Token 或程序结果。
        source = """let letter := record {
    print: [
        (007 + 2 *
          3),
        2.5E-4,
    ],
}
let Letter := 1e3
let _x1 := "汉#\\t\\"\\\\"
print(letter.print[0])
print(letter.print[1])
print(Letter)
print(_x1)"""
        for data in (source.encode("utf-8"), b"\xef\xbb\xbf" + source.replace("\n", "\r\n").encode("utf-8")):
            with self.subTest(bom=data.startswith(b"\xef\xbb\xbf")):
                self.assert_success(self.run_script(data), '13\n0.00025\n1000.0\n汉#\t"\\\n')

    def test_phase_06_02_numeric_types_and_explicit_tolerance(self):
        script = """let wide := 100000000000000000000
print(wide * wide)
print(9007199254740993 > 9007199254740992.0)
print(9007199254740993 == 9007199254740992.0)
print(true == 1)
print(true == 1.0)
print(-0.0 == 0)
print(1e-300 * 1e-300)
let error := 0.1 + 0.2 - 0.3
print(error > -0.000001 and error < 0.000001)
print((1 + 2) * 3)
print(24 // 4 // 2)
print(7 % -3)
print(4 / 2)
print(not not true or false and false)"""
        self.assert_success(
            self.run_script(script),
            "10000000000000000000000000000000000000000\n"
            "true\nfalse\nfalse\nfalse\ntrue\n0.0\ntrue\n9\n3\n-2\n2.0\ntrue\n",
        )

    def test_phase_06_02_compound_evaluation_and_assignment_order(self):
        # RHS 调用重绑定 a 后，原数组仍应收到写入。各输出记录真实求值顺序。
        script = """let a := [10, 20]
let alias := a
fn mark(n) do
    print(n)
    return n
end
fn replace(left, right) do
    a := [left + right]
    return record {value: a[0]}
end
a[mark(0)] := replace(mark(2), mark(3)).value + mark(4)
print(alias[0])
print(a[0])
print(false and mark(99) == 99)
print(true or missing())
let r := record {tail: [mark(5), mark(6),], x: mark(7),}
print(r.tail[1] + r.x)"""
        self.assert_success(self.run_script(script), "0\n2\n3\n4\n9\n5\nfalse\ntrue\n5\n6\n7\n13\n")

    def test_phase_06_02_recursive_control_flow_with_shared_record(self):
        # 局部递归层分别保存 n，所有层共享记录及其中的数组。
        script = """print(countdown(record {print: []}, 3))
fn countdown(state, n) do
    repeat 2 times do
        when n == 0 do
            return len(state.print)
        otherwise when n > 0 do
            append(state.print, n)
            let total := countdown(state, n - 1)
            return total + remove_at(state.print, 0)
        otherwise
            break
        end
    end
end
let box := record {value: null}
let alias := box
box.value := alias
print(box.value == box)
print(box == record {value: alias})"""
        self.assert_success(self.run_script(script), "9\ntrue\nfalse\n")

    def test_phase_06_02_builtin_pipeline_preserves_input_and_types(self):
        script = """let raw := input("Value: ")
let values := []
when is_float(raw) and not is_int(raw) do
    print(append(values, round(float(raw), 0)))
end
print("[" + raw + "]")
print(contains(raw, "."))
print(str(remove_at(values, 0)))
print(int(-3.99))
print(len(values))
print(len("é😊"))"""
        self.assert_success(
            self.run_script(script, stdin_data=b"  +3.5  "),
            "Value: null\n[  +3.5  ]\ntrue\n4.0\n-3\n0\n3\n",
        )


    def test_phase_06_03_source_errors_precede_execution(self):
        for tail, column, message in (
            (b"\xff", 1, "invalid UTF-8 encoding"),
            (b"# \x00", 3, "NUL is not allowed"),
            (b"# \rbroken", 3, "isolated CR is not allowed"),
        ):
            with self.subTest(tail=tail):
                result = self.run_script(b'print("start")\r\n' + tail)
                self.assert_diagnostic(result, 2, column, f"SourceError [E_SOURCE]: {message}")

    def test_phase_06_03_lexical_and_grammar_errors_precede_execution(self):
        # 前置 print 让每个独立脚本同时验证前端错误的无输出契约。
        for tail, line, column, diagnostic in (
            ("let x := 1e+", 2, 10, "LexError [E_LEX]: exponent requires a digit"),
            ("let x := 1e9999", 2, 10, "LexError [E_LEX]: non-finite float literal"),
            ('print("汉\\q")', 2, 9, "LexError [E_LEX]: unknown string escape: 'q'"),
            ("print(1);", 2, 9, "LexError [E_LEX]: unexpected character ';'"),
            ("while false do\n", 3, 1, "SyntaxError [E_SYNTAX]: expected 'end', found end of input"),
            ("print([)]", 2, 8, """SyntaxError [E_SYNTAX]: expected ']', got ')'"""),
            ("let x := 1 +\n2", 2, 13, "SyntaxError [E_SYNTAX]: expected an expression, found end of line"),
            (".5", 2, 1, "SyntaxError [E_SYNTAX]: expected a statement, found '.'"),
            ("5.", 2, 1, "SyntaxError [E_SYNTAX]: expected a statement, found '5'"),
        ):
            with self.subTest(tail=tail):
                self.assert_diagnostic(self.run_script('print("start")\n' + tail), line, column, diagnostic)

    def test_phase_06_03_static_errors_in_unexecuted_code(self):
        for tail, line, column, message in (
            ("when false do\n    break\nend", 3, 5, "break outside a loop"),
            ("fn unused() do\n    continue\nend", 3, 5, "continue outside a loop"),
            ("repeat 0 times do\n    return\nend", 3, 5, "return outside a function"),
            ("fn f(print) do\nend", 2, 6, "reserved builtin name 'print'"),
            ("fn f(a, a) do\nend", 2, 9, "duplicate parameter 'a'"),
            ("let r := record {a: 1, a: 2}", 2, 24, "duplicate record field 'a'"),
            ("let print := 1", 2, 5, "reserved builtin name 'print'"),
        ):
            with self.subTest(tail=tail):
                result = self.run_script('print("start")\n' + tail)
                self.assert_diagnostic(result, line, column, f"StaticError [E_STATIC]: {message}")

    def test_phase_06_03_runtime_diagnostics_preserve_prior_output(self):
        for tail, line, column, diagnostic in (
            ("print(missing)", 2, 7, "E_NAME]: undefined variable 'missing'"),
            ("unknown(print(9))", 2, 1, "E_NAME]: undefined function 'unknown'"),
            ("print(print(9), 0)", 2, 1, "E_ARITY]: 'print' expects 1 argument(s), got 2"),
            ("print(true+1)", 2, 11, "E_TYPE]: operator '+' does not accept Boolean and Integer"),
            ("let a := []\nprint(a[0])", 3, 8, "E_INDEX]: array index out of bounds"),
            ("let r := record {}\nprint(r.y)", 3, 9, "E_FIELD]: unknown record field 'y'"),
            ("print(1/0.0)", 2, 8, "E_ZERO]: division by zero"),
            ('print(int("2.0"))', 2, 7, "E_CONVERT]: invalid integer text"),
            ("print(1e308 * 10.0)", 2, 13, "E_RANGE]: non-finite float value"),
            ('input("Name: ")', 2, 1, "E_INPUT]: end of input"),
        ):
            with self.subTest(tail=tail):
                result = self.run_script('print("start")\n' + tail + '\nprint("unreachable")')
                stdout = "start\nName: " if tail.startswith("input") else "start\n"
                self.assert_diagnostic(result, line, column, f"RuntimeError [{diagnostic}", stdout)

    def test_phase_06_03_dynamic_errors_in_dead_branches_are_not_reported(self):
        script = """print("start")
when false do
    missing()
    print(1 / 0)
    print()
    print(input("never: "))
end
fn unused() do
    let a := []
    print(a[10])
end
print("done")"""
        self.assert_success(self.run_script(script), "start\ndone\n")

    def test_phase_06_03_bounded_host_resource_failures(self):
        recursion = 'print("start")\nfn deep() do\n    return deep()\nend\ndeep()'
        self.assert_diagnostic(
            self.run_script(recursion),
            3, 12, "ResourceError [E_RESOURCE]: expression exceeds host resources", "start\n",
        )
        # 只构造 2048 层括号，验证宿主栈诊断并避免进程内无限递归。
        nesting = 'print("start")\nprint(' + "(" * 2048 + "1" + ")" * 2048 + ")"
        result = self.run_script(nesting)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, b"")
        self.assertRegex(
            result.stderr,
            rb"\A[^\n]*/source with spaces\.wyj:2:[1-9]\d*: "
            rb"ResourceError \[E_RESOURCE\]: parser nesting exceeds host recursion limit\n\Z",
        )

    def test_phase_06_03_buffered_stdout_failure_is_a_wyj_diagnostic(self):
        # /dev/full 不消耗磁盘空间，每次写入都返回 ENOSPC。
        device = Path("/dev/full")
        if not device.is_char_device():
            self.skipTest("当前系统没有用于受控输出失败的 /dev/full")
        with TemporaryDirectory() as temp, device.open("wb") as output:
            script = Path(temp) / "source with spaces.wyj"
            script.write_text('print("start")\nprint(missing)\n', encoding="utf-8")
            result = subprocess.run(
                [sys.executable, "-B", str(ROOT / "main.py"), str(script)],
                cwd=ROOT, stdin=subprocess.DEVNULL, stdout=output, stderr=subprocess.PIPE, timeout=5,
            )
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertEqual(
            result.stderr.decode("utf-8"),
            f"{script}:1:1: RuntimeError [E_OUTPUT]: cannot write to stdout\n",
        )


class RuntimeEntryTests(unittest.TestCase):
    """在进程内检查注入流、运行状态和宿主输出错误。"""

    def parse(self, text):
        source = normalize_source(text.encode(), "run.wyj")
        program = Parser(Lexer(source).tokenize()).parse()
        StaticChecker().check(program)
        return program

    def test_reused_interpreter_uses_fresh_global_environment(self):
        runtime = Interpreter(stdin=StringIO(), stdout=StringIO())
        runtime.run(self.parse("let x := 5"))
        with self.assertRaises(WyjError) as error:
            runtime.run(self.parse("print(x)"))
        self.assertIs(error.exception.code, ErrorCode.NAME)

    def test_phase_05_03_failed_run_does_not_leak_function_table_or_bindings(self):
        runtime = Interpreter(stdin=StringIO(), stdout=StringIO())
        with self.assertRaises(WyjError) as ctx:
            runtime.run(self.parse("let secret := 42\nfn fail() do\n    print(absent)\nend\nfail()"))
        self.assertIs(ctx.exception.code, ErrorCode.NAME)
        for source in ("fail()", "print(secret)"):
            with self.subTest(source=source), self.assertRaises(WyjError) as ctx:
                runtime.run(self.parse(source))
            self.assertIs(ctx.exception.code, ErrorCode.NAME)

    def test_phase_05_07_completed_run_does_not_leak_function_table(self):
        stdout = StringIO()
        runtime = Interpreter(stdin=StringIO(), stdout=stdout)
        runtime.run(self.parse("print(f())\nfn f() do\n    return 1\nend"))
        runtime.run(self.parse("print(f())\nfn f() do\n    return 2\nend"))
        with self.assertRaises(WyjError) as ctx:
            runtime.run(self.parse("f()"))
        self.assertIs(ctx.exception.code, ErrorCode.NAME)
        self.assertEqual(stdout.getvalue(), "1\n2\n")

    def test_failed_write_maps_to_wyj_output_error(self):
        class BrokenStream(StringIO):
            """模拟 stdout 无法接受数据。"""

            def write(self, text):
                raise OSError("broken output")

        runtime = Interpreter(stdin=StringIO(), stdout=BrokenStream())
        with self.assertRaises(WyjError) as error:
            runtime.run(self.parse("print(7)"))
        self.assertIs(error.exception.code, ErrorCode.OUTPUT)
        self.assertEqual(error.exception.span.start.column, 1)

    def test_phase_05_06_input_flushes_prompt_before_reading(self):
        events = []

        class Output(StringIO):
            """记录提示写入跟刷新发生的时机。"""

            def write(self, text):
                events.append(("write", text))
                return super().write(text)

            def flush(self):
                events.append(("flush",))

        class Input(StringIO):
            """将读取时机追加到同一事件列表。"""

            def readline(self):
                events.append(("read",))
                return super().readline()

        runtime = Interpreter(stdin=Input(" value \n"), stdout=Output())
        runtime.run(self.parse('print(input("Prompt: "))'))
        self.assertEqual(events, [("write", "Prompt: "), ("flush",), ("read",), ("write", " value \n")])

    def test_phase_05_06_host_input_failure_and_flush_failure_are_distinct(self):
        class BadRead(StringIO):
            """模拟输入流读取失败。"""

            def readline(self):
                raise OSError("read failed")

        class BadFlush(StringIO):
            """模拟提示刷新失败。读取不应发生。"""

            def flush(self):
                raise OSError("flush failed")

        program = self.parse('input(">")')
        stdout = StringIO()
        runtime = Interpreter(stdin=BadRead(), stdout=stdout)
        with self.assertRaises(WyjError) as ctx:
            runtime.run(program)
        self.assertIs(ctx.exception.code, ErrorCode.INPUT)
        self.assertEqual(stdout.getvalue(), ">")

        runtime = Interpreter(stdin=BadRead(), stdout=BadFlush())
        with self.assertRaises(WyjError) as ctx:
            runtime.run(program)
        self.assertIs(ctx.exception.code, ErrorCode.OUTPUT)

    def test_main_accepts_injected_standard_streams(self):
        stdout, stderr = StringIO(), StringIO()
        code = main(
            [str(ROOT / "examples" / "phase_04_basics.wyj")],
            stdin=StringIO(), stdout=stdout, stderr=stderr,
        )
        self.assertEqual(code, 0)
        self.assertTrue(stdout.getvalue().endswith("false\n"))
        self.assertEqual(stderr.getvalue(), "")
