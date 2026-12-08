#!/usr/bin/env python3
"""测量 WYJ 与 Python 命令行程序，并保存独立校验与计时证据。"""
import argparse
import csv
import hashlib
import math
import os
from pathlib import Path
import platform
import statistics
import signal
import tempfile
import subprocess
import sys
import time
from datetime import datetime, timezone

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
CASES = {
    'b01_integer': (10000, 100000, 500000),
    'b02_integral': (10000, 50000, 100000),
    'b03_fibonacci': (16, 20, 24),
    'b04_sort': (100, 300, 500),
    'b05_string': (5000, 20000, 50000),
    'b06_records': (1000, 5000, 20000),
}


def expected(case, n):
    # 独立参考算法在计时区间之外运行。
    if case == 'b01_integer':
        return [n * (n-1) * (2*n-1) // 6]
    if case == 'b02_integral':
        return [math.fsum(4/(1+((i+0.5)/n)**2) for i in range(n))/n]
    if case == 'b03_fibonacci':
        a, b = 0, 1
        for _ in range(n):
            a, b = b, a+b
        return [a]
    if case == 'b04_sort':
        return ['true', n*(n+1)//2, 1, n]
    if case == 'b05_string':
        strings = [f'task-{i%1000}-ready' for i in range(n)]
        return [sum('7' in s for s in strings), sum(map(len, strings))]
    scores = [(i*17+23)%101 for i in range(n)]
    return [sum(s>=60 for s in scores), max(scores), sum(scores)/n,
            100*sum(s>=90 for s in scores)/n]


def check(stdout, oracle):
    lines = stdout.splitlines()
    if len(lines) != len(oracle) or not stdout.endswith('\n'):
        return False
    try:
        for got, want in zip(lines, oracle):
            if isinstance(want, float):
                if not math.isclose(float(got), want, rel_tol=1e-10, abs_tol=1e-10):
                    return False
            elif got != str(want):
                return False
    except ValueError:
        return False
    return True


def run(case, n, language, phase, trial, timeout, oracle):
    cmd = ([sys.executable, '-B', 'main.py', f'benchmark/wyj/{case}.wyj']
           if language == 'WYJ' else
           [sys.executable, '-B', f'benchmark/python/{case}.py'])
    # GNU time 单独写文件，保留被测程序的 stderr。
    with tempfile.TemporaryDirectory() as tmp:
        timing = Path(tmp)/'time.txt'
        command = ['/usr/bin/time', '-p', '-o', str(timing), *cmd]
        env = {**os.environ, 'PYTHONIOENCODING': 'utf-8', 'LC_ALL': 'C'}
        stdin = f'{n}\n'
        failure = ''
        start = time.perf_counter_ns()
        try:
            p = subprocess.Popen(command, cwd=ROOT, stdin=subprocess.PIPE,
                                 stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                 text=True, encoding='utf-8', errors='replace',
                                 start_new_session=True, env=env)
        except OSError as exc:
            elapsed_ns = time.perf_counter_ns() - start
            stdout, stderr, rc = '', '', ''
            failure = f'启动失败：{exc}'
        else:
            try:
                stdout, stderr = p.communicate(input=stdin, timeout=timeout)
            except subprocess.TimeoutExpired:
                # 包装器与被测程序共享新进程组，超时同时终止两者。
                try:
                    os.killpg(p.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                stdout, stderr = p.communicate()
                failure = 'TIMEOUT'
            elapsed_ns = time.perf_counter_ns() - start
            rc = p.returncode
        time_text = timing.read_text(encoding='utf-8') if timing.exists() else ''
    # 校验 stdout 与解析计时文件均在高精度计时区间之外。
    output_ok = check(stdout, oracle)
    times = {}
    for line in time_text.splitlines():
        pieces = line.split()
        if len(pieces) == 2 and pieces[0] in ('real', 'user', 'sys'):
            times[pieces[0]] = pieces[1]
    try:
        times_ok = len(times) == 3 and all(
            math.isfinite(float(value)) and float(value) >= 0 for value in times.values()
        )
    except ValueError:
        times_ok = False
    if not failure:
        problems = []
        if rc != 0:
            problems.append('非零退出')
        if stderr:
            problems.append('stderr 非空')
        if not output_ok:
            problems.append('stdout 校验失败')
        if not times_ok:
            problems.append('GNU time 字段缺失或无效')
        failure = '；'.join(problems)
    status = 'TIMEOUT' if failure == 'TIMEOUT' else 'FAIL' if failure else 'PASS'
    return dict(case=case, n=n, language=language, phase=phase, trial=trial,
                elapsed_ns=elapsed_ns, elapsed_s=f'{elapsed_ns / 1e9:.9f}', real_s=times.get('real',''),
                user_s=times.get('user',''), sys_s=times.get('sys',''),
                time_output=time_text, exit_code=rc, status=status, output_ok=output_ok, failure=failure,
                stdout=stdout, stderr=stderr, expected=repr(oracle),
                command='/usr/bin/time -p '+ ' '.join(cmd))


def capture(cmd):
    try:
        p = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, timeout=10)
        return p.stdout.strip() if p.returncode == 0 else f'unavailable: {p.stderr.strip()}'
    except (OSError, subprocess.TimeoutExpired) as e:
        return f'unavailable: {e}'


def environment(out, args):
    spec = (ROOT/'LANGUAGE.md').read_text(encoding='utf-8').splitlines()[:9]
    lines = [f'UTC: {datetime.now(timezone.utc).isoformat()}',
             f'Python: {sys.version}', f'Python executable: {sys.executable}',
             f'Platform: {platform.platform()}', f'CPU count: {os.cpu_count()}',
             f'Mode: {args.mode}; repeats: {args.repeats}; timeout: {args.timeout}s',
             'WYJ language/version declaration:\n'+'\n'.join(spec),
             'Git branch: '+capture(['git','branch','--show-current']),
             'Git HEAD: '+capture(['git','rev-parse','HEAD']),
             'Git status before measurement:\n'+capture(['git','status','--short']),
             'GNU time: '+capture(['/usr/bin/time','--version']),
             'OS:\n'+capture(['cat','/etc/os-release']),
             'CPU:\n'+capture(['lscpu']), 'Memory:\n'+capture(['free','-h']),
             'Source SHA256:']
    for p in [ROOT/'main.py', *sorted((ROOT/'interpreter').rglob('*.py')),
              HERE/'run_benchmarks.py', *sorted((HERE/'wyj').glob('*.wyj')),
              *sorted((HERE/'python').glob('*.py'))]:
        lines.append(f'{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.relative_to(ROOT)}')
    (out/'environment.txt').write_text('\n'.join(lines)+'\n',encoding='utf-8')


def load_snapshot(out, label):
    """在计时区间之外记录 WSL 负载和进程累计 CPU 使用情况。"""
    processes = capture(['ps', '-eo', 'comm,pcpu,stat', '--sort=-pcpu'])
    with (out/'load.txt').open('a', encoding='utf-8') as f:
        f.write(f'{datetime.now(timezone.utc).isoformat()} {label}\n')
        f.write(capture(['cat', '/proc/loadavg']) + '\n')
        f.write('\n'.join(processes.splitlines()[:9]) + '\n\n')


def summarize(out, rows, groups, repeats):
    summary = []
    for case,n in groups:
        item = {'case':case,'n':n,'planned_runs_per_language':repeats}
        medians = {}
        for language in ('WYJ','Python'):
            selected = [r for r in rows if r['case'] == case and r['n'] == n
                        and r['language'] == language and r['phase'] == 'formal'
                        and r['status'] == 'PASS']
            samples = [r['elapsed_ns'] / 1e9 for r in selected]
            prefix = language.lower()
            item[prefix+'_count'] = len(samples)
            if samples:
                medians[language] = statistics.median(samples)
            for metric,fun in [('median_s',statistics.median),('mean_s',statistics.mean),('min_s',min),('max_s',max)]:
                item[prefix+'_'+metric] = f'{fun(samples):.9f}' if samples else ''
            deviation = statistics.stdev(samples) if len(samples) > 1 else None
            item[prefix+'_stdev_s'] = f'{deviation:.9f}' if deviation is not None else ''
            item[prefix+'_cv_pct'] = (
                f'{100 * deviation / statistics.mean(samples):.6f}' if deviation is not None else ''
            )
            for metric in ('real_s','user_s','sys_s'):
                vals = [float(r[metric]) for r in selected]
                item[prefix+'_median_'+metric] = f'{statistics.median(vals):.3f}' if vals else ''
        ok = item['wyj_count']==item['python_count']==repeats
        item['complete'] = ok
        item['ratio_wyj_python'] = f"{medians['WYJ'] / medians['Python']:.6f}" if ok else ''
        summary.append(item)
    with (out/'summary.csv').open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=list(summary[0])); w.writeheader(); w.writerows(summary)
    text=['# 实际性能测量汇总','', '高精度端到端时间以秒计。GNU time -p 的 real/user/sys 中位数另见 summary.csv。比值为 WYJ 中位数除以 Python 中位数，仅针对完整且正确的正式样本组。','', '| 项目 | N | WYJ 中位数 | Python 中位数 | 耗时比 | WYJ CV % | Python CV % | 完整 |','|---|---:|---:|---:|---:|---:|---:|---|']
    for r in summary:
        text.append(f"| {r['case']} | {r['n']} | {r['wyj_median_s'] or '—'} | {r['python_median_s'] or '—'} | {r['ratio_wyj_python'] or '—'} | {r['wyj_cv_pct'] or '—'} | {r['python_cv_pct'] or '—'} | {'是' if r['complete'] else '否'} |")
    text += ['',f"所有记录：{len(rows)}；失败或超时：{sum(r['status']!='PASS' for r in rows)}。",'预热/正确性验证不纳入正式统计。详见 raw_results.csv、summary.csv、environment.txt。']
    (out/'SUMMARY.md').write_text('\n'.join(text)+'\n',encoding='utf-8')


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    m=ap.add_mutually_exclusive_group()
    for mode in ('quick','standard','full'):
        m.add_argument('--'+mode, dest='mode', action='store_const', const=mode)
    ap.set_defaults(mode='standard')
    ap.add_argument('--timeout',type=float,default=120,help='子进程超时秒数')
    ap.add_argument('--output-dir',type=Path,help='不存在的新结果目录')
    ap.add_argument('--repeats',type=int,help='每组每语言正式次数，quick 默认 1，其余默认 10')
    a=ap.parse_args()
    if not math.isfinite(a.timeout) or a.timeout<=0: ap.error('timeout must be positive and finite')
    if a.repeats is not None and a.repeats < 1: ap.error('--repeats 必须为正整数')
    if not (ROOT/'main.py').is_file(): ap.error('copy benchmark/ into the WYJ repository containing main.py first')
    if not Path('/usr/bin/time').is_file(): ap.error('GNU time required: sudo apt install time')
    idx={'quick':(0,), 'standard':(1,), 'full':(0,1,2)}[a.mode]
    if a.repeats is None:
        a.repeats = 1 if a.mode == 'quick' else 10
    repeats = a.repeats
    groups=[(case,scales[i]) for case,scales in CASES.items() for i in idx]
    out=(a.output_dir or HERE/'results'/f'{a.mode}_{datetime.now(timezone.utc):%Y%m%dT%H%M%S_%fZ}').resolve()
    out.mkdir(parents=True,exist_ok=False)
    environment(out,a)
    print(f'Results: {out}',flush=True)
    rows=[]
    fields=['case','n','language','phase','trial','elapsed_ns','elapsed_s','real_s','user_s','sys_s',
            'time_output','exit_code','status','output_ok','failure','stdout','stderr','expected','command']
    try:
        with (out/'raw_results.csv').open('w',newline='',encoding='utf-8') as f:
            w=csv.DictWriter(f,fieldnames=fields); w.writeheader(); f.flush()
            for case,n in groups:
                oracle=expected(case,n)
                load_snapshot(out, f'before {case} n={n}')
                for phase,trial in [('warmup',0)]+[('formal',i) for i in range(1,repeats+1)]:
                    order=('WYJ','Python') if trial%2==0 else ('Python','WYJ')
                    for lang in order:
                        r=run(case,n,lang,phase,trial,a.timeout,oracle)
                        rows.append(r); w.writerow(r); f.flush()
                        print(f"{case} n={n} {phase} {trial} {lang}: {r['status']} {r['elapsed_s']} s",flush=True)
                        if r['status']!='PASS':
                            print(f"Stopped on failure: {r['failure']}; inspect raw_results.csv.",
                                  file=sys.stderr)
                            return 1
    finally:
        load_snapshot(out, 'experiment ended')
        summarize(out,rows,groups,repeats)
    print(f'All {len(groups)} groups passed. Summary: {out / "SUMMARY.md"}',flush=True)
    return 0

if __name__=='__main__':
    sys.exit(main())
