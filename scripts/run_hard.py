#!/usr/bin/env python3
"""Re-run the hard benchmarks with HERBIE_ITERS=3 (or another override).

Outputs are tagged with a -iters<N> suffix on the bench name so they
coexist with the original 1-iter dataset.

Usage: run_hard.py [--iters N]
"""
import argparse
import os
import subprocess
import sys
from pathlib import Path

# Hard benches identified from egg.csv (top close_s and bench wall time
# from the original 1-iter run). Listed as relative paths under bench/.
HARD_BENCHES = [
    ("demo",                          "demo.fpcore"),
    ("hamming-quadratic",             "hamming/quadratic.fpcore"),
    ("graphics-fidget-prospero",      "graphics/fidget/prospero.fpcore"),
    ("graphics-fidget-gyroid-sphere", "graphics/fidget/gyroid-sphere.fpcore"),
    ("graphics-fidget-colonnade",     "graphics/fidget/colonnade.fpcore"),
    ("graphics-log-transform",        "graphics/log-transform.fpcore"),
    ("hamming-machine-decide",        "hamming/machine-decide.fpcore"),
    ("hamming-overflow-underflow",    "hamming/overflow-underflow.fpcore"),
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--iters", type=int, default=3,
                    help="Herbie --num-iters value (default: 3)")
    args = ap.parse_args()

    script_dir = Path(__file__).resolve().parent
    runner = script_dir / "run_bench.py"
    bench_root = script_dir.parent.parent / "herbie" / "bench"

    env = {**os.environ, "HERBIE_ITERS": str(args.iters)}
    failures = []
    for i, (base, rel_fpcore) in enumerate(HARD_BENCHES, 1):
        fp = bench_root / rel_fpcore
        if not fp.exists():
            print(f"[{i}/{len(HARD_BENCHES)}] missing {fp}, skip", file=sys.stderr)
            failures.append(base)
            continue
        name = f"{base}-iters{args.iters}"
        print(f"\n=== [{i}/{len(HARD_BENCHES)}] {name} ===")
        r = subprocess.run([str(runner), str(fp), name], env=env)
        if r.returncode != 0:
            failures.append(name)

    print(f"\n{len(HARD_BENCHES) - len(failures)} succeeded, {len(failures)} failed")
    if failures:
        print("failures:", *failures, sep="\n  ")
        sys.exit(1)


if __name__ == "__main__":
    main()
