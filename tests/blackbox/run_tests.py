"""通过公开 CLI 执行清单中的 WYJ 程序，并逐项核对可观察结果。"""

import json
from pathlib import Path
from queue import Empty, Queue
import re
import subprocess
import sys
from threading import Thread
from time import monotonic


SUITE = Path(__file__).resolve().parent
ROOT = SUITE.parents[1]
TIMEOUT_SECONDS = 5


def load_cases():
    """按清单顺序加载用例，并核对脚本与清单一一对应。"""
    cases = json.loads((SUITE / "manifest.json").read_text(encoding="utf-8"))
    if not isinstance(cases, list) or not cases:
        raise ValueError("清单须包含至少一个用例")
    ids = {case["id"] for case in cases}
    scripts = {case["path"] for case in cases}
    actual = {path.relative_to(SUITE).as_posix() for path in (SUITE / "cases").rglob("*.wyj")}
    if len(ids) != len(cases) or len(scripts) != len(cases) or scripts != actual:
        raise ValueError("用例编号或脚本路径重复，或清单与脚本目录不对应")
    return cases


def execute(case):
    """独立启动解释器，保留原始字节以精确比较换行和空格。"""
    source = (SUITE / case["path"]).relative_to(ROOT)
    command = [sys.executable, "-B", "main.py", str(source)]
    stdin = case.get("stdin", "").encode("utf-8")
    if "prompt_before_input" in case:
        return interact(command, stdin, case["prompt_before_input"].encode("utf-8"))
    return subprocess.run(
        command,
        cwd=ROOT,
        input=stdin,
        capture_output=True,
        timeout=TIMEOUT_SECONDS,
    )


def interact(command, stdin, prompt):
    """保持 stdin 打开但暂不发送数据，收到完整提示后才发送输入。"""
    deadline = monotonic() + TIMEOUT_SECONDS
    prefix = Queue(maxsize=1)
    with subprocess.Popen(
        command, cwd=ROOT, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE
    ) as process:
        # 固定长度读取在后台等待，主线程可超时并回收子进程。
        reader = Thread(target=lambda: prefix.put(process.stdout.read(len(prompt))), daemon=True)
        reader.start()
        try:
            try:
                first = prefix.get(timeout=max(0, deadline - monotonic()))
            except Empty as error:
                raise subprocess.TimeoutExpired(command, TIMEOUT_SECONDS) from error
            if first != prompt:
                raise ValueError(f"读入前提示预期 {prompt!r}，实际 {first!r}")
            stdout, stderr = process.communicate(stdin, timeout=max(0, deadline - monotonic()))
            return subprocess.CompletedProcess(command, process.returncode, first + stdout, stderr)
        finally:
            if process.poll() is None:
                process.kill()
            process.wait()
            reader.join()


def mismatches(case, result):
    """比较 stdout、退出状态及唯一诊断，容许诊断原因的措辞变化。"""
    expected = case["stdout"].encode("utf-8")
    if result.stdout != expected:
        yield f"stdout 预期 {expected!r}，实际 {result.stdout!r}"

    error = case.get("error")
    if error is None:
        if result.returncode != 0:
            yield f"退出码预期 0，实际 {result.returncode}"
        if result.stderr:
            yield f"stderr 预期为空，实际 {result.stderr!r}"
        return

    if result.returncode <= 0:
        yield f"退出码预期为正整数，实际 {result.returncode}"
    line = error["line"]
    column = error.get("column")
    column_pattern = str(column) if column is not None else r"[1-9][0-9]*"
    diagnostic = result.stderr.decode("utf-8", errors="replace")
    filename = re.escape(Path(case["path"]).name)
    code = re.escape(error["code"])
    pattern = rf"[^\r\n]*[/\\]{filename}:{line}:{column_pattern}: [^\r\n]+ \[{code}\]: [^\r\n]+\r?\n"
    if not re.fullmatch(pattern, diagnostic):
        yield f"stderr 预期为唯一一条 {Path(case['path']).name}:{line}:{column or '有效列号'} [{error['code']}]，实际 {diagnostic!r}"


def main():
    """记录每个用例的状态，继续执行独立用例并汇总失败。"""
    try:
        cases = load_cases()
    except (OSError, ValueError, KeyError, TypeError) as error:
        print(f"无法读取测试清单：{error}", file=sys.stderr)
        return 2

    passed = 0
    for case in cases:
        try:
            differences = list(mismatches(case, execute(case)))
        except subprocess.TimeoutExpired as error:
            differences = [
                f"预期在 {TIMEOUT_SECONDS} 秒内退出，实际超时",
                f"超时前 stdout={error.stdout!r}，stderr={error.stderr!r}",
            ]
        except ValueError as error:
            differences = [str(error)]
        except OSError as error:
            differences = [f"预期可启动解释器，实际启动失败：{error}"]
        passed += not differences
        print(f"{'FAIL' if differences else 'PASS'} {case['id']} {case['title']}")
        for difference in differences:
            print(f"  {difference}")
    failed = len(cases) - passed
    print(f"总数 {len(cases)}，通过 {passed}，失败 {failed}")
    return int(failed > 0)


if __name__ == "__main__":
    raise SystemExit(main())
