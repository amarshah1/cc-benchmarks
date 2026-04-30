# cc-benchmarks

Congruence-closure benchmarks extracted from Herbie's egg backend, in four formats.

## Layout

- `egg/<name>.<n>.txt` — raw proof obligation as `((start end) ((rule-name lhs rhs) ...))`.
  One file per call to Herbie's `egraph-prove`.
- `egglog/<name>.<phase><n>.egg` — Herbie's egglog backend dump for one schedule run
  (lift / rewrite / lower / unsound). Per-Herbie-invocation, not per-proof.
- `smt-quantified/<name>.<n>.smt2` — SMT-LIB query: rules as quantified equalities with
  `:pattern` triggers on the LHS, plus `(assert (not (= start end)))`.
- `smt-grounded/<name>.<n>.ground.smt2` — SMT-LIB query: every rule application
  performed during egg saturation as a ground equality (incl. firings against terms
  already in the same e-class), plus the negated goal. Pure UF / no quantifiers.
- `manifest.json` — which Herbie inputs have been processed (used for resume tracking).
- `scripts/` — generation pipeline.

`egg/`, `smt-quantified/`, `smt-grounded/` are 1:1 (per proof obligation), modulo a
small number of grounded-skips where standalone egg couldn't reach `start ~ end` within
its 120s saturation cap. `egglog/` is keyed differently (per Herbie schedule run).

## Generation

Requires:
- Racket (for Herbie itself)
- Rust 1.76 (for the SMT emitter test driver in `../egg`)
- Local clones of the patched [herbie](https://github.com/amarshah1/herbie/tree/cc-bench-proof-dump)
  and [egg](https://github.com/amarshah1/egg/tree/smtlib-emit) repos as siblings of
  this directory (`../herbie`, `../egg`).

Then:
```
scripts/run_all.py ../herbie/bench
```

The runner is resume-safe: re-running skips entries already in `manifest.json`.
`--force` re-runs everything.

## Patches

- `amarshah1/herbie@cc-bench-proof-dump` — adds `HERBIE_PROOF_DUMP_DIR` env-var
  hook in `egraph-prove` that writes one proof obligation per file.
- `amarshah1/egg@smtlib-emit` — adds `EGraph::rule_unions()` that enumerates every
  rule application in the explanation graph, plus the SMT emission test driver
  in `tests/herbie.rs::smt_emit::emit_smt_single`.
