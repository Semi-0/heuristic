# TTMS premise validation and local UUID reuse, December 30

The research kernel at e1a376f includes the previous local intensity,
missing-slot, nearest-cell and scheduler patches. Both arms use the local
World Search benchmark at heuristic base 3b63e3e with no provider calls.
The new source change is limited to the TTMS premise predicate, its spec
and tests. The standalone release worktrees have no matching predicate.
No published pins changed. Local evidence is in ~/reports/lain-intensity-KdfyE3/ttms.

## Validation

Ordinary maps must contain exactly three entries and all required keys.
The timestamp key must exist even when its value is nil. Sorted maps
check the actual key names because a custom comparator can equate different
keys. Node source validation and the permitted premise statuses are unchanged.

The first-witness driver ran in four JVMs on Linux ARM64, Java 21,
CPUs 16 and 17, with two visible processors and a 1,300 MiB heap.
Order was original, changed, changed, original. Each JVM used one warmup
and three measured trials. Checks include the previous decision tree,
[3 4 5], 87 tells and 69 recoveries. Other tests shared the host.
GB measures cumulative main-thread allocation.

## Separate identity experiment

The network maps stable node IDs to immutable cells in each world.
A direct reference to the cell object captures that version. A reference
to the ID can be reused across versions while each world resolves its
own current cell. The benchmark kept UUID values, ID generation and
cell addressing unchanged.

reuse.clj tested a process-local 4,096-entry LRU scoped to a single solve,
keyed by accessor derivation inputs. The checked trial recomputed every hit
and compared the full ID. All 235,045 hits agreed, with 12,239 misses.
The cache was never installed in the kernel. A broader implementation
would need to ensure that cache equality implies identical printed bytes
for every supported input. For example, equal maps can print in different
orders. The experiment establishes agreement only for this fixture.

Two timed runs per reuse variant, in enabled, disabled, disabled, enabled
order, averaged 6.61 s and 9.79 GB with reuse versus 7.00 s and 10.80 GB
without. The sample is too small to estimate general performance.

## TTMS results without the reuse probe

| Median over six trials | Previous | Direct validation |
|---|---:|---:|
| Seconds | 7.562 | 7.062 |
| Allocated GB | 12.483 | 10.843 |

All first-witness trials reproduced the saved decision tree. Separate
instrumented runs measured 1.759 GB for 2,931,328 entry checks before
and 70.7 MB for 2,946,166 after. This includes measurement overhead.
Application table construction still allocated 1.99 GB in direct.log.

The 213 focused research tests passed 2,671 assertions. World Search passed
56 tests and guided search passed three. All six exhaustive fixtures passed
the answer and learned no-good checks. The full kernel suite and distributed
execution were outside this run. No remote changes were made.
