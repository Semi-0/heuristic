# World Search with direct UUID ordering and nearest-cell lookup

The research kernel at e1a376f includes the local intensity, missing-slot
and nearest-cell patches for both arms. Only the scheduler differs across
arms. The release worktrees use infrastructure a560530 and f25049e, compiler
8620101 with the same lexical changes and runtime 622dc45. World Search used
the same local benchmark sources at heuristic base 3b63e3e. No provider calls
or solver policy changes were involved. Patches and raw logs are under
~/reports/lain-intensity-KdfyE3/combined.

## Order and correctness

Ordinary NodeId sets use an unsigned comparison of both UUID halves, which
matches lexicographic UUID text across the sign boundary. Sequences retain
their input order. Mixed or extended records can print with different prefixes
and fields, so their sets still use the printed ordering. Empty sets and
singletons need no sorting.

The order.clj probe compared the resulting queue to the original algorithm
on every multi-element set in one first-witness run. All 42,282 batches used
plain IDs and all queues matched. Separate unit tests exercise signed
boundaries, structural IDs, FIFO deduplication and absence of printing.
The chronology trace matched the saved lexical baseline decision record.
All timed runs assert the same tree, witness [3 4 5], 87 tells and 69 recoveries.

## Timing method

On Linux ARM64 and Java 21 each JVM used CPUs 16 and 17 and a 1,300 MiB
heap. Four JVMs ran in baseline, combined, combined, baseline order with
one warmup and three measured trials apiece. Concurrent checks on other
cores shared the machine. GB measures cumulative main-thread allocation.
All profiles below came from separate runs with instrumentation. Their
wall times include profiling and machine load. Do not sum overlapping
stacks or compare their absolute times directly with uninstrumented trials.

| Median, six trials | Lexical changes | Lexical and scheduler changes |
|---|---:|---:|
| Seconds | 8.573 | 7.954 |
| GB allocated | 14.973 | 12.504 |
| Activations | 192,289.5 | 192,336 |

The scheduler saved 7.2% of elapsed time and 16.5% of allocation.
Ranges were 8.278–9.190 s before and 7.823–8.421 s after.

## Where the remaining work happens

steps.tsv recorded 15 setup steps taking 2.26 s and 806 invocations taking
9.93 s. Of those invocations, 87 classify calls used 5.31 s and allocated
6.02 GB. Child rows are nested. The one-time setup is counted only once.

direct.log counts calls and measures inclusive thread allocation in wrappers.
The 13.24 GB total includes wrapper overhead. The independent chronology
recording (stacks.tsv) contains 1,792 execution samples. Stack counts overlap.

| Function | Calls | GB | Samples containing function |
|---|---:|---:|---:|
| application-topologies | 1,965 | 1.990 | 154 |
| support/entry? | 2,931,328 | 1.759 | 184 |
| compound-object stable-node-id | 247,284 | 1.124 | 121 |
| inbound-routes | 450 | 0.125 | 133 |
| enqueue-all | 565,509 | 0.388 | 38 |
| local-binding-ids | 7,087 | 0.0017 | 15 |

In calls.log, 870 of 1,965 application table builds happened in classify.
Those 870 produced 143,724 of the 285,944 application descriptions built
during the search. Both application lookup functions reconstruct a vector
of descriptions before filtering for one identity or result. Route discovery
visited 2,321,810 graph entries, including 1,437,240 during classify.
These totals count repeated visits. They do not measure unique topology.

A diagnostic override in premise.clj tested the three required fields by
count and direct lookup. It agreed with the original predicate on all
observed inputs in a checked run. Two further trials per variant (override,
original, original, override) averaged 7.08 versus 7.99 s and 10.92 versus
12.63 GB. The small sample suggests that key-set construction is expensive.
This override is absent from the source changes and the main timing table.

JFR recorded 2,866 main-thread CPU samples (alloc.jfr). None included
both enqueue-all and pr-str. The allocation analysis excludes the first
sample, whose weight includes JVM activity before recording. Remaining
weights total 12.39 GB versus 12.47 GB from thread allocation counters.
The 34 logged pauses during the allocation recording totaled 314 ms.

## Repeated identities

ids.log counted 75,525 canonical, 82,265 avatar and 89,494 sync ID
computations. Only 11,429 distinct IDs were returned. This indicates
repeated serialization and UUID derivation. It does not show that the
corresponding networks were rebuilt. Check already-installed accessor
addresses before changing ID generation. Any reuse must preserve ID
semantics and avoid retaining old networks.

## Heap and verification

In live.log, forced full collections measured 52.09 MB before the search,
67.10 MB before classification 10, 67.38 MB before classification 87 and
52.09 MB after return. These checkpoints cannot exclude short-lived peaks,
native memory growth or retention on larger searches.

Both infrastructure suites (192 and 217 tests), standalone compiler (218),
runtime (194), World Search (56) and guided search (3) passed locally.
Focused research-kernel suites passed 601 assertions. The full research
kernel suite was not run. All six exhaustive fixtures matched their
answer oracles and passed learned no-good soundness checks. No dependency
pins or remote repositories changed.
