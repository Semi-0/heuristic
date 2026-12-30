# World Search costs after accessor UUID reuse, December 30

The [research kernel checkpoint](https://github.com/Semi-0/datalog-research/commit/3b2e30e)
includes direct TTMS validation, nearest-cell lookup and UUID ordering.
The [next kernel](https://github.com/Semi-0/datalog-research/commit/c530fb0)
adds bounded reuse of deterministic accessor IDs. World Search used the
[existing first-answer driver](../experiments/world-search/benchmarks/first_answer.clj)
at heuristic a5fbbdd. No provider or solver policy changes were involved.

## Where time goes

The table ranks areas by their share of 10,961 main-thread execution
samples from three Java Flight Recorder runs of the first Pythagorean
witness on the new kernel. The last column estimates cumulative allocation
from weighted samples in two of those runs. It is not retained memory.
Ranges give the minimum and maximum sample share across runs.

| Area | CPU samples | Range | GB allocated |
|---|---:|---:|---:|
| TTMS support and projection | 19.5% | 18.7–19.8% | 2.58 |
| Network, graph and patch operations | 14.3% | 14.2–14.5% | 1.33 |
| Application table construction | 9.6% | 8.4–11.8% | 1.95 |
| Cells and propagators | 9.0% | 8.8–9.1% | 0.36 |
| Inbound route discovery | 7.5% | 7.3–7.8% | 0.11 |
| Other compiler work | 5.6% | 5.4–6.1% | 0.27 |
| Stable ID generation and reuse | 5.2% | 4.9–5.6% | 0.75 |
| Compound objects outside ID generation | 4.0% | 3.9–4.2% | 0.30 |
| Task queue | 3.9% | 3.3–4.0% | 0.44 |
| Named networks | 3.1% | 2.5–3.3% | 0.47 |
| Combinators and dispatch | 2.7% | 2.6–2.7% | 0.31 |
| Trace maintenance | 2.0% | 1.9–2.3% | 0.17 |
| Runner and utilities | 1.7% | 1.5–1.9% | 0.16 |
| ID access and checks | 1.5% | 1.4–1.7% | 0.03 |
| Reducer subnet | 1.2% | 0.8–1.3% | 0.21 |
| Local binding lookup | 1.1% | 1.0–1.7% | 0.003 |
| Unclassified remainder | 8.1% | 7.9–8.3% | 0.38 |

Each sample is assigned once, walking from leaf to caller for the nearest
stable ID, application table, inbound route, queue, support or local binding
operation. Remaining samples use the nearest project frame. Collection
intervals were 2, 3 and 4 ms. Allocation weights exclude the first allocation
event of each recording because it includes work before recording started.
The categories describe this workload and depend on how stacks are grouped.

The TTMS samples cluster in join, support-set checks, insertion of current
premises and compatibility checks. Individual premise validation now uses
about 71 MB across 2.94 million calls in a separate instrumented run.
Application lookup rebuilt a full table 1,965 times, allocating 1.99 GB,
and inbound route discovery scanned the graph 450 times. A useful next
experiment is indexing application ID and result ID while testing
ambiguity, invalidation and branch isolation.

The chronological trace has 15 setup steps using 2.10 s and 0.84 GB.
Of 806 invocations using 9.30 s and 8.92 GB, 87 classify calls account
for 4.81 s and 4.67 GB. Nested child rows are included in those calls.
Profiling times include overhead. This phase view overlaps the function
view above.

## Identity and timing checks

Each outer propagation run has up to 4,096 cached entries. Nested
propagation shares this bound. Only eligible keyword or symbol slots
with plain node IDs use it. Complex keys, extended ID records and
unsupported printing modes follow the existing derivation. No cell
objects, branch values or network snapshots are stored in the cache.

The checked run recomputed all 247,284 requested UUIDs and found exact
agreement, including 235,045 cache hits. The ID derivation code allocated
185 MB in the direct counters, down from 1.14 GB. The broader stable ID
category in the table includes other compiler and runtime ID generators.
Distributed execution was not tested.

The same Linux ARM64 host used Java 21, a 1,300 MiB heap and two visible
processors. Four JVMs on CPUs 16 and 17 ran the old, new, new and old
kernels with one warmup and three measured trials per JVM. Median time
moved from 7.03 to 7.10 s, with overlapping ranges. Allocation fell from
10.82 to 9.86 GB. A single JVM on CPUs 14 and 15 alternating reuse off
and on in balanced order gave 6.62 versus 6.26 s median over four trials
each. In this second check, disabling the wrapper invokes its body directly.
Other tests shared the machine. The allocation improvement was consistent,
while the elapsed time comparison was sensitive to the test method.

The decision tree matched the prior baseline, with the same first witness
[3 4 5], 87 tells and 69 recoveries. Six exhaustive fixtures matched
their answer oracles and passed learned no-good checks. The research kernel
ran 2,683 focused assertions. The full research kernel suite was not run.
Local evidence directories under ~/reports/lain-intensity-KdfyE3 are
ranking for the checkpoint and id-reuse for the final build. They include
rank.py, the JFR recordings, weighted samples, steps.tsv, direct.log,
verify.log, paired.log, timing logs and the exhaustive comparison.

## Why World Search uses TTMS

The [world adapter](../experiments/world-search/world/primitives.clj)
publishes a fresh tell as a value with a source cell ID, timestamp and
active status. A derived result carries the evidence used to compute it.
A [failure check](../experiments/world-search/world/situations.clj)
requires a fresh observation in that situation. The
[Lain explanation procedure](../experiments/world-search/search/knowledge.lain)
matches evidence sources against assignments. It records the matching
choices as literals and the other source versions as context. The
[proof boundary](../experiments/world-search/search/proof.clj) checks
that the context remains current before a learned failure can be reused.

For the Pythagorean goal the 276 successful failure checks each saw
three supporting premises. These are repeated checks of evidence across
69 recoveries. Recorded source withdrawals were zero. Backtracking
changes situations while TTMS tracks evidence within them.

### Call-graph overhead

The [application call publisher](https://github.com/Semi-0/datalog-research/blob/c530fb0/propagators/compiler_2/operators/call_graph.clj#L178-L199)
looks up the application topology and publishes a graph with the caller
and operator's support. The [union propagator](https://github.com/Semi-0/datalog-research/blob/c530fb0/propagators/semantic_trace/graph_union.clj#L38-L57)
checks the versions of independently published contributions. This happens
during execution even when the answer is the only requested output.

Of 2,133 samples in the support category, 1,073 included graph-union
code. When call-graph and graph-union frames are counted together, they
appear in 1,097 support samples and all 1,050 application table samples.
In total 2,634 of 10,961 execution samples contain either frame. This
24.0% overlaps the ranking. A separate counter observed 60,933 calls to
support/join during graph composition. These are support operations,
not extra search branches.

Local checks passed for the two infrastructure variants (193 and 218 tests),
compiler (218), runtime (194), World Search (56) and guided search (3).

### Publication control

A separate one-JVM diagnostic replaced only application-call-messages
with a function returning no messages after the library and question were
prepared. It left TTMS, application execution and failure learning enabled.
After a warmup the order was off, on, on, off, on, off, off, on.

| Median across four trials | Normal | Publication suppressed |
|---|---:|---:|
| Seconds | 5.947 | 3.689 |
| GB allocated | 9.846 | 5.432 |
| Activations | 192,433.5 | 188,973.5 |

All eight trials reproduced the saved decision tree. The control loses
realized call-graph information and is unsuitable for inspecting those
calls. It is confined to diagnostic.clj in the evidence directory. The
pushed kernel still publishes these contributions. This comparison captures
downstream work triggered by publication, including later activations
which have no publisher frame on the sampled stack. It cannot establish
the benefit of a complete demand-driven implementation.

## What the compiler already knows

The [research compiler installs the application and its graph publisher separately](https://github.com/Semi-0/datalog-research/blob/c530fb0/propagators/compiler_2/compiler/declarations.clj#L166-L182).
The [application installer](https://github.com/Semi-0/datalog-research/blob/c530fb0/propagators/compiler_2/runtime/application.clj#L543-L567)
uses a compiler node ID for the application alias and a structured GUR
key for relations such as operator, context and result. The call publisher
looks up topology by the alias. All 1,965 observed lookups passed a
non-vector ID and found no topology. The existing publisher consequently
used fallback information. The standalone compiler's
[call publisher](https://github.com/Semi-0/lain-compiler/blob/22c1256/src/propagators/compiler/operators/call_graph.clj#L148-L155)
does not perform this lookup.

In lookup.clj the two fields consumed by the research publisher were
read by key instead of rebuilding the entire table. Both fields matched
the original lookup on every call, including misses. With publication
still enabled, two trials per arm averaged 6.04 versus 5.32 seconds and
9.84 versus 7.84 GB. This control only preserves the fields read in this
fixture. It does not repair the mismatch between IDs or implement a
general replacement for application-topology.

In split.clj a separate three-way comparison averaged 9.86 GB for normal
execution, 7.49 GB when building the description but dropping it before
graph union, and 5.44 GB when skipping the application call messages.
These are two trials per mode. In six.clj suppression reduced allocation
by 42.5–44.6% across six small fixtures, two trials per mode per case.
Within each fixture the search trees matched and answer and no-good
checks passed. The controls did not verify equivalence of graph inspection.

Retain the distinction between the potential graph derived from closure
syntax and realized calls that depend on a late operator. A demand-driven
inspector needs enough topology to recover caller, operator, path and
frame, plus a subscription for later changes. Test graph requests before
and after binding, and decide whether past calls must survive a discarded
world. The diagnostic overrides are absent from the pushed implementations.
