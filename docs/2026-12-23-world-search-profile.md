# Where the world search benchmark spends time

**Follow-up.** The [composable solver](2026-12-23-composable-search.md) has a separate comparison. The profile launcher still selects the [original implementation](../experiments/world-search/reference/README.md) for the diagnostic probes below.

**Update, December 23, 19:03 UTC.** The opaque collection optimization was cancelled to keep maps and vectors in the propagator network. The [timing control](../experiments/world-search/benchmarks/profile/control.clj) and [stack sampler](../experiments/world-search/benchmarks/profile/stacks.clj) now run only the stock and ordinary Lain solvers. The comparison, recommendation, reproduction instructions and profiler digest below describe the earlier experiment. The current commands no longer reproduce the opaque variant.

The main avoidable cost on the Pythagorean fixture was converting policy collections to temporary networks. Changing how those collections travel between operators cut median solve time from 7.84 s to 4.51 s with the same Lain policy. That closed 74% of the gap to the stock solver's 3.31 s. Repeated application setup is another significant expense on small questions.

This is a diagnostic follow-up to the [M6 comparison](2026-12-23-world-search.md). It starts with the same pinned source and six fixtures. The earlier solver and its measured results remain unchanged.

## Where time goes

[Phase timers](../experiments/world-search/benchmarks/profile/costs.clj) counted each call to the experiment's continuation builder, continuation evaluator and `world:extend`. The latter includes the immutable session advance and ordinary problem propagation. The step evaluation column excludes nested extension costs. The residual includes outer session sampling, control dispatch and measurement overhead. Trial -1 warmed each fixture. Times are medians of the next three solves in milliseconds. Independently computed medians can differ slightly from the total.

| Case | Lain steps | Step evaluation | Template setup | World additions | Residual | Total |
|---|---:|---:|---:|---:|---:|---:|
| Pythagorean | 1262 | 5552.0 | 458.3 | 1829.7 | 58.5 | 7897.1 |
| Irrelevant | 146 | 466.8 | 449.9 | 40.3 | 8.5 | 976.9 |
| Unsatisfiable | 108 | 386.4 | 387.0 | 118.2 | 7.2 | 898.8 |
| Disjunction | 274 | 1005.6 | 420.1 | 374.1 | 13.4 | 1811.5 |
| Multiple | 116 | 405.6 | 430.4 | 164.3 | 8.0 | 1008.6 |
| Consistent | 94 | 299.7 | 271.1 | 46.1 | 7.3 | 628.9 |

Pythagorean search visited all 125 complete assignments. It settled 155 additions, one per prefix, from five singletons through 25 pairs to 125 triples. That took 23% of elapsed time. The 1,262 Lain steps took 70%, generating 138,151 of 163,986 propagator activations. The most expensive steps were learning and minimizing a nogood (1.27 s over 149 calls), proposing a value (0.96 s over 155) and classifying the result (0.73 s over 125). Those totals include the networks that carry data between operators.

The [iteration adapter](../experiments/world-search/search/adapter.clj) constructs a settled application when it encounters a continuation for the first time in a solve. It reuses that template for subsequent calls in the same solve. Pythagorean search built 14 templates, taking 458 ms. The small consistent case built nine for 271 ms, more than the entire stock solve. It invoked DDB zero times. This explains why even a problem without conflicts can show a large ratio.

## What makes the steps expensive

The [choice stack](../experiments/world-search/search/choice.lain) and [knowledge operations](../experiments/world-search/search/knowledge.lain) send maps and vectors through ordinary cells. The outer step record already uses an opaque type. Accessing a field can expose the nested collection as a new cell value.

In the pinned runtime, [cell merging and strongest-value selection](/home/lain/projects/lain-embedded-cells/propagators/cells/merge.clj) consult [fallback handlers](/home/lain/projects/lain-embedded-cells/propagators/cells/cell_protocol.clj) for dependency, scope and intensity information. These handlers read slots. For a plain map or vector, [slot lookup](/home/lain/projects/lain-embedded-cells/propagators/datastructures/compound_object/core.clj) constructs a named network, adding a new cell per field or element. Several probes can repeat this work on the same plain value. Temporary objects contribute to cumulative allocation even when the final topology is small.

## Controlled comparison

The [representation control](../experiments/world-search/benchmarks/profile/control.clj) changes the experimental bindings in an isolated benchmark JVM. It wraps plain collection results in an opaque value and unwraps them at the next data operation. All arms use the original compiler and runner. The Lain arms use identical Lain source, domains, search strategy, supported predicates and branching. A preliminary attempt also wrapped the output of `range`, which broke finite list reading. The measured control keeps that public interface unchanged. It leaves callables, node IDs, layer-bearing maps and iteration envelopes exposed.

The control checks ordered answers, status, counters and learned facts against ordinary Lain before timing, matching cell IDs by output position. Every timed run checks the exhaustive answers and verifies that no reported nogood excludes a solution. Each fixture gets a warm-up per implementation, then three rounds, reversing the six-arm order for the middle round. Three arms run with the original benchmark hooks, three without. The table uses the latter. Allocation is cumulative solving-thread allocation in MiB from ThreadMXBean. Reduction compares the two Lain time medians.

| Case | Stock ms | Lain ms | Opaque ms | Reduction | Lain MiB | Opaque MiB |
|---|---:|---:|---:|---:|---:|---:|
| Pythagorean | 3,312.5 | 7,835.1 | 4,507.2 | 42.5% | 14,430.8 | 8,173.3 |
| Irrelevant | 367.7 | 972.3 | 724.3 | 25.5% | 1,805.2 | 1,331.7 |
| Unsatisfiable | 583.9 | 877.5 | 686.6 | 21.8% | 1,632.7 | 1,262.3 |
| Disjunction | 779.4 | 1,844.8 | 1,272.4 | 31.0% | 3,278.7 | 2,259.8 |
| Multiple | 216.3 | 1,023.7 | 802.0 | 21.7% | 1,836.6 | 1,446.6 |
| Consistent | 145.3 | 633.2 | 481.7 | 23.9% | 1,136.2 | 846.8 |

Across the six comparisons the ordered answers, normalized learned facts and search counters agreed before timing. All 108 timed runs matched exhaustive enumeration. Every instrumented Lain run recorded zero withdrawals. The original Lain median changed by at most 2.5% in either direction when the benchmark hooks were enabled. The slowdown persisted without those hooks.

On the Pythagorean case, the instrumented activations were 163,988 for ordinary Lain, 164,141 with opaque data and 59,641 for stock. This isolates an improvement in the cost of the same search. The remaining 1.19 s gap includes work across different implementations and search orders. These measurements cannot assign the entire remainder to branching.

## Stack samples

A [separate Java Flight Recorder pass](../experiments/world-search/benchmarks/profile/stacks.clj) sampled execution on the solve thread at a requested 4 ms period. After warming each arm it recorded two Pythagorean solves per implementation, reversing the order for the second pass. The table counts samples whose stack contained both the fallback cell protocol and conversion of a map or vector to a compound object.

| Arm | Map | Vector | All execution samples | Share in conversion |
|---|---:|---:|---:|---:|
| Stock | 192 | 17 | 746 | 28.0% |
| Lain | 1,292 | 249 | 2,155 | 71.5% |
| Opaque Lain | 464 | 4 | 1,016 | 46.1% |

This is a distribution of sampled stacks. It overlaps the timed phases above and cannot be added to them. Map conversion still appears frequently because some values remain visible to the runtime. An exploratory allocation sampling pass produced weights exceeding the measured interval's allocated bytes. All allocation figures here use start and end readings of the solving thread's byte counter instead.

The strongest optimization candidate is to keep private policy collections opaque while preserving the explicit interfaces that consume connected values. For short questions, another candidate is reusing settled application templates where lexical references and session identity permit it. The comparison only tested the first change.

## Reproduction and limits

The [profiling launcher](../experiments/world-search/benchmarks/profile/run.sh) starts separate single-threaded solve processes with Temurin 21.0.12.1 on AArch64, a maximum heap of 896 MiB and two processors visible to the JVM. The sandbox required the original offline flag to supply the unused clj-uuid v1 initializer. Compiler-2 uses its ordinary v7 IDs. All fixtures are local, with no editor or provider calls.

From [the experiment directory](../experiments/world-search/README.md), run these commands sequentially.

```sh
export WORLD_OFFLINE=1
benchmarks/profile/run.sh costs
benchmarks/profile/run.sh control
benchmarks/profile/run.sh stacks
LC_ALL=C bash -c 'sha256sum benchmarks/profile/*.clj benchmarks/profile/run.sh | sha256sum'
```

The [compact measurements](../experiments/world-search/benchmarks/profile/results.edn) contain per-phase medians, individual control times, allocation and activation medians and sample counts. The profiler digest is `bd9f02cc6a66050f8d88b437e9ac4fab2cbd7121a5ba750d0faa9bb2819b5230`. The original [M6 source digest](2026-12-23-world-search.md#reproduction) remains `9e0d2bf992b41aa585fba00761943e99191c1ecd269ab0189f27e85232a61149` on workspace base `667f4ea09474d384a29a336a73dcbc9f60866dcf`, with compiler-2 at `9f8516b3706a2eaa6b1f8816fc4395dc9ff4af16`.

The tests cover these six finite questions. They establish the cost of the selected representation on these cases. They leave general-purpose support transport, larger inputs and session lifetimes open. The diagnostic binding is confined to the comparison. The solver, compiler and runtime are unchanged.
