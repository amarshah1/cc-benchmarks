#!/usr/bin/env python3
"""Run run_bench.py on every FPCore file under a directory.

Usage: run_all.py <bench-dir> [--pattern <glob>]

Default pattern is **/*.fpcore. Each file becomes one benchmark whose name
is the path relative to <bench-dir>, with slashes -> dashes and .fpcore
stripped (e.g. hamming/sqrt.fpcore -> hamming-sqrt).
"""
import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

MANIFEST_NAME = "manifest.json"


def load_manifest(bench_root: Path) -> dict:
    p = bench_root / MANIFEST_NAME
    if not p.exists():
        return {}
    try:
        return json.loads(p.read_text())
    except Exception:
        return {}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("bench_dir", type=Path,
                    help="directory of .fpcore files (recursively walked)")
    ap.add_argument("--pattern", default="**/*.fpcore",
                    help="glob pattern (default: **/*.fpcore)")
    ap.add_argument("--limit", type=int, default=None,
                    help="stop after N files (debugging)")
    ap.add_argument("--force", action="store_true",
                    help="re-run benches already in the manifest")
    args = ap.parse_args()

    script_dir = Path(__file__).resolve().parent
    bench_root = Path(os.environ.get("BENCH_ROOT", script_dir.parent)).resolve()
    runner = script_dir / "run_bench.py"
    if not runner.exists():
        print(f"missing {runner}", file=sys.stderr)
        sys.exit(2)

    files = sorted(args.bench_dir.glob(args.pattern))
    if args.limit:
        files = files[: args.limit]
    if not files:
        print(f"no files matched {args.pattern} under {args.bench_dir}",
              file=sys.stderr)
        sys.exit(1)

    manifest = load_manifest(bench_root)
    todo = []
    skipped = 0
    for f in files:
        rel = f.resolve().relative_to(args.bench_dir.resolve())
        name = str(rel.with_suffix("")).replace(os.sep, "-")
        if not args.force and name in manifest:
            skipped += 1
            continue
        todo.append((f, name))

    print(f"{len(files)} matched | {skipped} already done | {len(todo)} to run")
    failures = []
    for i, (f, name) in enumerate(todo, 1):
        print(f"\n=== [{i}/{len(todo)}] {name} ===")
        cmd = [str(runner), str(f), name]
        if args.force:
            cmd.insert(1, "--force")
        r = subprocess.run(cmd)
        if r.returncode != 0:
            failures.append(name)

    print(f"\n{len(todo) - len(failures)} succeeded, "
          f"{len(failures)} failed, {skipped} skipped (already in manifest)")
    if failures:
        print("failures:")
        for f in failures:
            print(f"  {f}")
        sys.exit(1)


if __name__ == "__main__":
    main()
