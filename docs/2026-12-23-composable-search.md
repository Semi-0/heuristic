# Composable search with situations and continuations

The [observatory follow-up](2026-12-24-observatory.md) extends four source paths. The [December 23 overlay](../experiments/world-search/reference/composed/README.md) reproduces the pins below.

December 23, 19:20 UTC. Started at the [verified baseline](2026-12-23-world-search.md). Workspace base `667f4ea09474d384a29a336a73dcbc9f60866dcf`, compiler-2 `9f8516b3706a2eaa6b1f8816fc4395dc9ff4af16`. The [source inventory](../experiments/world-search/reference/manifest.sha256) reproduces the original digest. The [original solver](../experiments/world-search/reference/search/ddb.lain) and measurements are historical controls.

The gates covered replay and evidence, composable futures and suspension, exhaustive additive DDB, controlled goal and candidate runs, resource comparison and executable documentation. All inputs are local scripts. No provider, sampling or generation settings apply.

**Follow-up.** The [guided choices control](2026-12-23-guided-search.md) adds an optional directory. The source command below lists the original directories explicitly to keep the measured pin reproducible.

## What changed

The [experiment guide](../experiments/world-search/README.md) includes twelve separately launched examples. The [architecture](../experiments/world-search/docs/architecture.md) assigns history to situations, futures to unary steps and composition, and recovery policy to Lain. The original solver and compact measurements remain reproducible through the [historical overlay](../experiments/world-search/reference/README.md). Compiler-2 and the deployed harness are unchanged.

| Gate | Evidence |
|---|---|
| M0 · Reference | All 21 entries in the baseline inventory matched. The unchanged suite passed 11 tests and 145 assertions before implementation. |
| M1 · History | [Situation checks](../experiments/world-search/tests/flow_test.clj) replayed compatible suffixes, retained siblings and rejected different origins, stale observations, conflicting inputs and downstream contradictions. |
| M2 · Futures | [Combinator checks](../experiments/world-search/tests/flow_test.clj) covered closure, identity, sequential regrouping, FIFO ordering, nearest-handler recovery, duplicate and foreign receipts, retention through suspension and both receipt orders. |
| M3 · Finite DDB | [Exhaustive checks](../experiments/world-search/tests/search_test.clj) matched all six predicates. [Proof tests](../experiments/world-search/tests/ddb_test.clj) checked intermediate answers, early prefix rejection and invalid exhaustion claims. The Pythagorean output was `[[3 4 5] [4 3 5]]`. |
| M4 · Goal replay | [Development](../experiments/world-search/examples/develop.lain) selected two connected ports, suspended and repaired the failed evaluator. The failed and successful tips shared the same parser parent. The final goal had three premises and zero open obligations. |
| M5 · Candidate evaluation | [Two controlled rounds](../experiments/world-search/examples/improve.lain) kept scores 10 and 11 on rejected paths. The accepted path reached 13. These scores are scripted arithmetic. |
| M6 · Practicality | The [48 checked rows](../experiments/world-search/benchmarks/composed.edn) recorded zero withdrawals. The composed solver used more time and allocation in all six median comparisons. Both peaked at four problem checkpoints. Outstanding records peaked at seven for composed and four for original. |
| M7 · Documentation | The [tutorial](../experiments/world-search/README.md), [operation contracts](../experiments/world-search/docs/execution.md) and [measurement procedure](../experiments/world-search/docs/benchmarks.md) cover execution, evidence, output and limits. |

## Checks and limitations

During reconstruction the exhaustive answers passed while the multiple-repair diagnostic failed. The original counter only inspected keys in the next complete assignment. Prefix checks can now jump to a shorter assignment. The [revised comparison](../experiments/world-search/benchmarks/measure.clj) counts changes over the union of keys, including a removed choice. The original control still uses its historical instrumentation. A sequencing probe also confirmed that a shorter right alternative can finish before a longer left alternative under FIFO scheduling. Receipt order does not change the order of the joined action suffixes.

The [benchmark report](../experiments/world-search/docs/benchmarks.md) gives source digests, JVM settings, exclusions, medians and reproduction commands. For the entire executable experiment the command below, run from the experiment directory, gave `136e78c74ef229c1942212ca88726f2e2d83603d735e2af18680196387f24d71` for the launcher and direct source files. Historical sources and profiling scripts are pinned separately.

```bash
LC_ALL=C bash -c 'sha256sum run.sh {benchmarks,examples,search,tests,world}/*clj {examples,search,world}/*.lain | sha256sum'
```

This experiment tests a single-threaded scheduler in memory. It does not evaluate live model performance, physical parallelism or storage across processes. Receipt consumption is local to the updated machine. The checkpoint counts cannot determine peak live heap. A real external delivery service and general-purpose producer selection remain open.

## Final verification

December 23, 19:40 UTC. The [experiment suite](../experiments/world-search/tests/run.clj) passed 23 tests with 260 assertions and zero failures or errors in a fresh JVM. Each of the 12 [tutorial commands](../experiments/world-search/README.md) ran in its own process. The stock comparison also passed a warm-up and one measured round per fixture. The three-round historical comparison used the final source pin. Documentation checks resolved local file links, matched the documented operation names to the library or compiler forms and checked whitespace. The runtime checkout stayed clean. The full harness and compiler suites were outside this focused verification.
