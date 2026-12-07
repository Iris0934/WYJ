"""用独立 WYJ 文件及 CLI 进程验证 LANGUAGE.md §2.3、§4–8、§11、§13。"""

from io import StringIO
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from interpreter.errors import ErrorCode, WyjError
from interpreter.interpreter import Interpreter
from interpreter.lexer import Lexer
from interpreter.parser import Parser
from interpreter.source import normalize_source
from interpreter.static_checker import StaticChecker
from main import main


ROOT = Path(__file__).resolve().parents[2]


class CliRuntimeTests(unittest.TestCase):
    """按原始字节检查输出、诊断、退出状态和阶段四执行边界。"""

    def invoke(self, *args):
        return subprocess.run(
            [sys.executable, "-B", str(ROOT / "main.py"), *args],
            cwd=ROOT,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            timeout=5,
        )

    def run_script(self, source, suffix=".wyj"):
        data = source.encode("utf-8") if isinstance(source, str) else source
        with TemporaryDirectory() as temp:
            script = Path(temp) / f"source with spaces{suffix}"
            script.write_bytes(data)
            return self.invoke(str(script))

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

    def test_phase_05_03_reached_explicit_return_is_pending(self):
        script = "fn pending() do\n    return 7\nend\n"
        self.assert_success(self.run_script(script))
        self.assert_error(self.run_script(script + "pending()"), "E_UNSUPPORTED", location=":2:5:")

    def test_phase_five_features_are_explicitly_unavailable(self):
        for script in (
            'input("prompt")', 'int("1")', 'float("1")',
            'is_int("1")', 'is_float("1")', 'contains("", "")', "round(2.5, 0)",
        ):
            with self.subTest(script=script):
                self.assert_error(self.run_script(script), "E_UNSUPPORTED")

    def test_processes_start_without_previous_bindings(self):
        self.assert_success(self.run_script("let a := [1]\nprint(a[0])"), "1\n")
        self.assert_error(self.run_script("print(a[0])"), "E_NAME")

    def test_integer_text_limit_maps_to_resource_error(self):
        # 使用词法允许的短文本相乘，结果超过目标 Python 的默认 4300 位转换限制。
        literal = "9" * 1000
        for call in ("print(n*n*n*n*n)", "str(n*n*n*n*n)"):
            with self.subTest(call=call):
                self.assert_error(self.run_script(f"let n := {literal}\n{call}"), "E_RESOURCE")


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

    def test_main_accepts_injected_standard_streams(self):
        stdout, stderr = StringIO(), StringIO()
        code = main(
            [str(ROOT / "examples" / "phase_04_basics.wyj")],
            stdin=StringIO(), stdout=stdout, stderr=stderr,
        )
        self.assertEqual(code, 0)
        self.assertTrue(stdout.getvalue().endswith("false\n"))
        self.assertEqual(stderr.getvalue(), "")
