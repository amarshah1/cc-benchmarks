# cc-benchmarks-iters3

Companion to [`cc-benchmarks`](https://github.com/amarshah1/cc-benchmarks). Same
generation pipeline, but Herbie ran with `HERBIE_ITERS=3` (instead of 1) on a
hand-picked subset of the heaviest fpcore files.

This produces ~36% more proof obligations on the same fpcore files, and the
deepest individual proofs grow noticeably (up to 83 MB / 31k ground equalities
for the quantum-approximation example in `demo.fpcore`).

See the main repo's [`NOTES.md`](https://github.com/amarshah1/cc-benchmarks/blob/main/NOTES.md)
for project context and the full layout description.

## Hard subset (8 fpcore files)

| bench (`-iters3` suffix on outputs) | egg/smt | egglog | wall (s) |
|--------------------------------------|---------|--------|----------|
| demo                                 | 225     | 90     | 13,233   |
| hamming-quadratic                    | 64      | 24     | 4,316    |
| graphics-fidget-gyroid-sphere        | 12      | 6      | 1,694    |
| graphics-log-transform               | 10      | 6      | 877      |
| hamming-overflow-underflow           | 10      | 6      | 948      |
| graphics-fidget-colonnade            | 6       | 6      | 483      |
| hamming-machine-decide               | 4       | 6      | 427      |
| graphics-fidget-prospero             | 0       | 2      | 127      |

Largest single benchmark: `smt-grounded/demo-iters3.224.ground.smt2`
(83 MB, 31,251 ground equalities — the "Quantum approximation with lots
of constants" proof from `bench/demo.fpcore`).
