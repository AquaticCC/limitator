#!/usr/bin/env python3
"""One-command read-only reproducibility & invariant audit suite for Limitator.

Executes all read-only check scripts across Stages 1–11, the lightweight neural
pilot, the independent monkey-patched 3,600-step zero-full-solve replay, the
bull graph 136M-state record auditor, and the static LaTeX checks for both papers.
Does not modify any archived CSV, log, or figure.
"""
import os
import subprocess
import sys
from pathlib import Path
from time import perf_counter

ROOT = Path(__file__).resolve().parent

SUITES = [
    ('Stages 1–6 Audit & Scaling Patches', ROOT / 'experiments/audit_patches', 'check.py'),
    ('Stage 7 Active Low-Rank Interfaces (L2)', ROOT / 'experiments/active', 'check.py'),
    ('Stage 8 Multi-Step Topological Bifurcation', ROOT / 'experiments/bifurcation', 'check.py'),
    ('Stage 9 Lightweight Newton & Non-Banded Graphs', ROOT / 'experiments/solver_opt', 'check.py'),
    ('Small-Model & Non-Convex MLP Pilot (L1/L2)', ROOT / 'experiments/small_model_pilot', 'check.py'),
    ('Stage 10 Direct Construction (L3a/L3b/L4) & rho Audit', ROOT / 'experiments/direct_construct', 'check.py'),
    ('Stage 11 Discrete Compositional Theorems', ROOT / 'experiments/composition', 'check.py'),
    ('Stage 11 Bull Graph 136M-State & 39-SMT Audit', ROOT / 'experiments/composition/bull_review_20261228', 'check_records.py'),
    ('Bull Graph LaTeX Static Audit', ROOT / 'papers/bull_token_coloring', 'check_tex.py'),
    ('Limitator Module Replacement TeX & CSV', ROOT / 'papers/module_replacement', 'check_tex.py'),
]


def run_one(label, cwd, script):
    env = os.environ.copy()
    env.update({
        'OPENBLAS_NUM_THREADS': '1',
        'OMP_NUM_THREADS': '1',
        'VECLIB_MAXIMUM_THREADS': '1',
    })
    t0 = perf_counter()
    proc = subprocess.run(
        [sys.executable, '-B', script],
        cwd=str(cwd),
        env=env,
        capture_output=True,
        text=True,
    )
    dt = perf_counter() - t0
    ok = (proc.returncode == 0)
    status = 'PASS' if ok else 'FAIL'
    print(f'[{status}] {label:55s} ({dt:5.2f}s)', flush=True)
    if not ok:
        print('--- STDOUT ---\n' + proc.stdout[-1500:])
        print('--- STDERR ---\n' + proc.stderr[-1500:])
    return ok


def run_independent_replay():
    """Run independent monkey-patched 3,600-step zero-full-solve check in-process
    against experiments/direct_construct without touching any file on disk.
    """
    code = f"""
import csv, sys
from pathlib import Path
root = Path({str(ROOT / 'experiments')!r})
sys.path.insert(0, str(root / 'direct_construct'))
sys.path.insert(0, str(root / 'solver_opt'))
import model10, model9
import exp2_lifecycle_online_and_switching as e2

def forbid(*args, **kwargs):
    raise RuntimeError('FORBIDDEN FULL SOLVE / SPLU CALLED')

model9.GraphArm.optimum = forbid
model9.splu = forbid
model10.splu = forbid

ref_path = root / 'direct_construct' / 'direct_online_lifecycle.csv'
ref = {{(int(r['n']), r['topo']): r for r in csv.DictReader(ref_path.open()) if r['method'] == 'D_l3_online'}}
tot_steps = tot_reuse = tot_unroll = tot_full = 0
for (n, topo), r in ref.items():
    res, _ = e2.run_online_lifecycle(n, topo, 'D_l3_online', qref_traj=None)
    assert res['full_solver_calls'] == 0
    assert res['l3_unroll_calls'] == int(r['l3_unroll_calls'])
    assert abs(res['reuse_4d_pct'] - float(r['reuse_4d_pct'])) < 1e-6
    assert abs(res['max_cost'] - float(r['max_cost'])) < 1e-4
    tot_steps += res['steps']
    tot_unroll += res['l3_unroll_calls']
    tot_full += res['full_solver_calls']
    tot_reuse += int(round(res['steps'] * res['reuse_4d_pct'] / 100.0))
assert tot_steps == 3600 and tot_full == 0 and tot_unroll == 130 and tot_reuse == 3470
print(f'Intercepted replay OK: {{tot_steps}} steps, {{tot_reuse}} reuses, {{tot_unroll}} dual unrolls, {{tot_full}} full solves')
"""
    env = os.environ.copy()
    env.update({'OPENBLAS_NUM_THREADS': '1', 'OMP_NUM_THREADS': '1', 'VECLIB_MAXIMUM_THREADS': '1'})
    t0 = perf_counter()
    proc = subprocess.run([sys.executable, '-B', '-c', code], env=env, capture_output=True, text=True)
    dt = perf_counter() - t0
    ok = (proc.returncode == 0)
    status = 'PASS' if ok else 'FAIL'
    print(f'[{status}] {"Independent Intercepted 3,600-Step Zero-Full-Solve":55s} ({dt:5.2f}s)', flush=True)
    if not ok:
        print('--- STDOUT ---\n' + proc.stdout[-1500:])
        print('--- STDERR ---\n' + proc.stderr[-1500:])
    return ok


def main():
    print('=== Limitator One-Command Read-Only Verification Suite ===', flush=True)
    t_all = perf_counter()
    results = [run_one(lbl, cwd, script) for lbl, cwd, script in SUITES]
    results.append(run_independent_replay())
    dt_all = perf_counter() - t_all
    passed = sum(results)
    total = len(results)
    print(f'\nSummary: {passed}/{total} suites passed in {dt_all:.2f}s.')
    sys.exit(0 if passed == total else 1)


if __name__ == '__main__':
    main()
