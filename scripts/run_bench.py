#!/usr/bin/env python3
"""Run Herbie on one FPCore file and emit benchmarks in all four formats.

Usage: run_bench.py <input.fpcore> [bench-name]

Produces:
  <BENCH_ROOT>/egg/<name>.<n>.txt
  <BENCH_ROOT>/egglog/<name>.<basename>.egg
  <BENCH_ROOT>/smt-quantified/<name>.<n>.smt2
  <BENCH_ROOT>/smt-grounded/<name>.<n>.ground.smt2

Environment:
  HERBIE          path to herbie binary (default: herbie on PATH)
  BENCH_ROOT      output dir   (default: <repo-root>/cc-benchmarks)
  HERBIE_TIMEOUT  per-fpcore timeout in seconds (default: 60)
  HERBIE_ITERS    --num-iters arg (default: 1)
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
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


def save_manifest(bench_root: Path, manifest: dict) -> None:
    p = bench_root / MANIFEST_NAME
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(manifest, indent=2, sort_keys=True))
    tmp.replace(p)


def is_done(bench_root: Path, name: str) -> bool:
    return name in load_manifest(bench_root)


def main():
    args = sys.argv[1:]
    force = False
    if "--force" in args:
        force = True
        args.remove("--force")
    if len(args) < 1:
        print(f"usage: {sys.argv[0]} [--force] <input.fpcore> [bench-name]",
              file=sys.stderr)
        sys.exit(2)

    input_path = Path(args[0]).resolve()
    name = args[1] if len(args) >= 2 else input_path.stem

    script_dir = Path(__file__).resolve().parent
    bench_root = Path(os.environ.get("BENCH_ROOT", script_dir.parent)).resolve()
    project_root = bench_root.parent
    herbie_repo = project_root / "herbie"
    egg_repo = project_root / "egg"
    herbie = os.environ.get("HERBIE", "herbie")
    timeout_s = os.environ.get("HERBIE_TIMEOUT", "60")
    iters = os.environ.get("HERBIE_ITERS", "1")

    if not force and is_done(bench_root, name):
        print(f"[{name}] already in manifest, skipping (use --force to rerun)")
        return

    for sub in ("egg", "egglog", "smt-quantified", "smt-grounded"):
        (bench_root / sub).mkdir(parents=True, exist_ok=True)

    started = time.time()

    with tempfile.TemporaryDirectory() as work_str:
        work = Path(work_str)
        proof_dir = work / "proof-examples"
        proof_dir.mkdir()

        # --- Pass 1: egg mode (proof-examples + SMT). ---
        print(f"[{name}] herbie pass 1 (egg + proof dumps)...")
        env = {**os.environ, "HERBIE_PROOF_DUMP_DIR": str(proof_dir)}
        log1 = work / "herbie-egg.log"
        with log1.open("w") as f:
            r = subprocess.run(
                [herbie, "improve",
                 "--timeout", timeout_s, "--num-iters", iters,
                 str(input_path), str(work / "out-egg.fpcore")],
                stdout=f, stderr=subprocess.STDOUT, env=env)
        if r.returncode != 0:
            print(f"[{name}] herbie egg pass failed (rc={r.returncode}); log:")
            print(log1.read_text())
            sys.exit(1)

        egg_count = 0
        for f in sorted(proof_dir.glob("*.txt")):
            n = f.stem
            shutil.copy(f, bench_root / "egg" / f"{name}.{n}.txt")
            egg_count += 1
        print(f"[{name}] copied {egg_count} egg proof obligation(s)")

        # --- Pass 1b: SMT emission. ---
        # The egg test reads from <herbie_repo>/reports/proof-examples/ and
        # writes to <egg_repo>/smt-out/. We stage one .txt at a time and run
        # the test for each.
        herbie_reports = herbie_repo / "reports" / "proof-examples"
        smt_out = egg_repo / "smt-out"
        herbie_reports.mkdir(parents=True, exist_ok=True)
        smt_out.mkdir(parents=True, exist_ok=True)

        smt_count = 0
        for f in sorted(proof_dir.glob("*.txt")):
            n = f.stem
            for old in herbie_reports.glob("*.txt"):
                old.unlink()
            for old in smt_out.glob("*.smt2"):
                old.unlink()
            shutil.copy(f, herbie_reports / f"{n}.txt")

            log = work / f"smt-{n}.log"
            with log.open("w") as fh:
                r = subprocess.run(
                    ["cargo", "+1.76.0", "test", "--test", "herbie",
                     "emit_smt_single", "--quiet", "--", "--nocapture"],
                    cwd=egg_repo, stdout=fh, stderr=subprocess.STDOUT)
            if r.returncode != 0:
                print(f"[{name}] SMT emission failed for proof {n}", file=sys.stderr)
                continue
            q = smt_out / f"{n}.smt2"
            g = smt_out / f"{n}.ground.smt2"
            if q.exists():
                shutil.copy(q, bench_root / "smt-quantified" / f"{name}.{n}.smt2")
            if g.exists():
                shutil.copy(g, bench_root / "smt-grounded" / f"{name}.{n}.ground.smt2")
            smt_count += 1
        print(f"[{name}] emitted SMT for {smt_count} proof obligation(s)")

        # --- Pass 2: egglog mode (dump-egglog/*.egg). ---
        print(f"[{name}] herbie pass 2 (egglog dumps)...")
        log2 = work / "herbie-egglog.log"
        with log2.open("w") as f:
            r = subprocess.run(
                [herbie, "improve",
                 "--timeout", timeout_s, "--num-iters", iters,
                 "--enable", "generate:egglog", "--enable", "dump:egglog",
                 str(input_path), str(work / "out-egglog.fpcore")],
                cwd=work, stdout=f, stderr=subprocess.STDOUT)
        if r.returncode != 0:
            print(f"[{name}] herbie egglog pass failed (rc={r.returncode}); continuing")

        egglog_count = 0
        dump_egglog = work / "dump-egglog"
        if dump_egglog.is_dir():
            for f in sorted(dump_egglog.glob("*.egg")):
                base = f.stem
                shutil.copy(f, bench_root / "egglog" / f"{name}.{base}.egg")
                egglog_count += 1
        print(f"[{name}] copied {egglog_count} egglog program(s)")

        elapsed = time.time() - started
        manifest = load_manifest(bench_root)
        manifest[name] = {
            "input": str(input_path),
            "egg_count": egg_count,
            "smt_count": smt_count,
            "egglog_count": egglog_count,
            "elapsed_s": round(elapsed, 2),
            "completed_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        }
        save_manifest(bench_root, manifest)
        print(f"[{name}] done in {elapsed:.1f}s; recorded in manifest.")


if __name__ == "__main__":
    main()
