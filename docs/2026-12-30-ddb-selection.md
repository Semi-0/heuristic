# Selecting search values in Lain, December 30

The first-answer search pays for repeated applications of conditional branches. The hypothesis was that cases with already available data could select a value directly. A candidate fails if it accepts a wire without a supporting choice, obscures an independent contradiction, changes a branch limit, changes the explanation or breaks late binding.

## What changed

- [Proposal](../experiments/world-search/search/choice.lain) compares a numeric tell count with the branch limit. An absent limit yields the nonnumeric missing-field sentinel and cannot match.
- [Classification](../experiments/world-search/search/contradiction.lain) chooses the required observation pattern. Ready wires still need evidence from a current choice. The observation always includes evidence, including the empty set. These checks use eager selection over data. Recursive requirement traversal remains lazy.
- [Recovery](../experiments/world-search/search/ddb.lain) appends the conflict rows to the existing vector in one continuation. The existing conflict observer returns zero rows when the test supplies no checks.

The three files went from 221 to 216 physical lines and from 189 to 184 nonblank, noncomment lines. The solver uses the same World, Situation, TTMS, compound objects and continuation interpreter. No host search logic changed.

## Experiment

Heuristic base 96b5a4f, research kernel c530fb0 plus the saved on-demand call graph patch, unchanged across arms. Local evidence is under ~/reports/lain-intensity-KdfyE3/topology/next. The patch is lain-embedded-cells.patch and the two solver source snapshots are original and fused. No model or external provider was used.

The [first-answer driver](../experiments/world-search/benchmarks/first_answer.clj) ran on Java 21 ARM64, cores 16 and 17, 1,300 MiB heap. Four fresh JVMs ran in original, modified, modified, original order. Each warmed up once then measured three runs. All returned [3 4 5] with 87 tells, 69 recoveries and the same complete decision tree. The measured boundary includes search network setup and execution from the prepared question. Benchmark instrumentation counts main-thread allocation, not resident memory.

| Median over six trials | Original | Modified |
|---|---:|---:|
| Time | 6.912 s | 3.975 s |
| Allocated bytes | 5,361,308,596 | 3,374,928,172 |
| Activations | 187,148 | 150,080.5 |
| Peak nodes | 5,131 | 5,110 |
| Retained nodes | 3,885 | 3,885 |

Time ranges were 6.437–8.800 and 3.677–4.719 seconds on a shared machine. Earlier runs on the original code were faster. The comparison here uses only the paired series in lain/stats.

## Where allocation changed

Separate [chronology traces](../experiments/world-search/benchmarks/profile/trace.clj) counted 806 invocations in each arm. Invocation-time map network construction fell from 1,275 to 96. The setup phase built 468 and 401 map networks respectively. Child world extension is nested inside publication.

| Phase | Calls | Original MB | Modified MB |
|---|---:|---:|---:|
| Continuation setup | 15 | 492.83 | 494.05 |
| Proposal | 87 | 472.83 | 113.27 |
| Classification | 87 | 2,156.51 | 987.95 |
| Recovery | 69 | 558.99 | 84.48 |
| Child world extension | 87 | 1,022.87 | 1,016.89 |
| Repair selection | 84 | 333.67 | 334.37 |

A second experiment routed recursive requirement selection through switches. It increased allocation to about 3.81 GB and peak nodes to 5,520, so it was discarded. Separate trials of propagator wiring and support operations remain in experiment patches. They are excluded from the solver results.

## Verification and limits

World Search passed 56 tests with 489 assertions, guided search passed three with 49 assertions and live late binding passed nine assertions. Six exhaustive cases matched the reference answers, including the unsatisfiable case. The chained hypothetical network produced the expected witness, rejected the unreachable goal and jumped twice on the upstream-only check.

The target is below 100 ms and 10 MB per first answer. In the modified trace, 69 of 87 individual child extensions exceeded 10 MB. All 15 individual continuation setups also exceeded 10 MB. These measurements describe this implementation and question. They do not prove a lower bound for reflective computation in general.

## Hypothetical applications

An initial sequential timing comparison for the chained example was slower after the change (2.05 to 2.17 seconds). To check for an order effect, four fresh JVMs then ran modified, original, original, modified with three measured trials each after warmup. These [hypothetical network cases](../experiments/world-search/benchmarks/hypotheses.clj) include question preparation. Time includes other machine activity. Allocation is per main thread.

| Case | Original median | Modified median | Original allocated | Modified allocated |
|---|---:|---:|---:|---:|
| Three chained closures | 2.829 s | 2.243 s | 1,736 MB | 1,449 MB |
| Unreachable goal | 2.490 s | 2.047 s | 1,705 MB | 1,412 MB |
| Upstream conflict | 1.592 s | 1.491 s | 1,145 MB | 1,001 MB |

Another comparison alternated both versions inside one JVM and timed only the solve on prepared questions. Median chain allocation fell from 1,559 MB to 1,265 MB. The complete result comparison covered answers, status, tells, recoveries, pruning, jumps, resolutions, decision tree and conflict explanations. All matched. Original timing samples and scripts remain under the local evidence directory in lain/*-profile, lain/paired.log, chain.clj and paired.clj.

## Heap and alternative control flow

Separate probes requested collection before search, at selected classifications, after the search and after a repeat. Maximum sampled live JVM heap was 63.97 MB before and 64.03 MB after. The first return left 50.92 and 50.90 MB respectively, both within 2 KB of their own initial reading. These samples exclude transient peaks between observations. The change reduces cumulative allocation without evidence of a reduction in live heap.

A further experiment selected a separate requirement continuation when starting a search. It allocated roughly 3.03 GB but retained 4,018 nodes instead of 3,885 and introduced another observable step for multiple requirements. This variant was set aside. The retained version keeps the original continuation sequence.

## Standalone compiler

The standalone compiler now looks up inbound boundaries at the target cell and gives staged edges precedence. This preserves application and caller nodes. No source changes were made to the runtime or kernel in the retained pass. All 221 compiler tests (722 assertions) and 194 runtime tests (734 assertions) passed using local dependencies. An instrumented comparison agreed with the original route lookup for 108 staged, three previously installed and 113 absent routes.

The research driver embeds a separate compiler. Its timings above exclude the standalone compiler change. An isolated copy tested equivalent routing against the modified Lain solver. In one JVM, four measured trials per arm after warmup gave median allocations of 3,359 and 3,325 MB. Separate JVMs measured 3,368 and 3,375 MB with overlapping time ranges. This does not establish a repeatable end-to-end speed improvement. See the local compiler-verify and lowering directories.
