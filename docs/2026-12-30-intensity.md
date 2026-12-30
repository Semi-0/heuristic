# World Search and opt-in intensity, December 30

The research kernel at e1a376f was measured unchanged, with only explicit
intensity installation, and with an additional missing-keyword shortcut.
The final two arms use local changes. World Search used the same local
[benchmark](../experiments/world-search/benchmarks/first_answer.clj)
at heuristic base 3b63e3e throughout, including its working-tree profiling
tools. No provider calls or solver policy changes were involved.

## First Pythagorean witness

Each arm ran in its own JVM on Linux ARM64, Java 21, CPUs 16 and 17,
two visible processors and a 1,300 MiB heap. The table shows medians
of three trials after one warmup. GB measures cumulative allocation.
Network counts come from a separate trace per arm, excluding nested
child rows already counted by their parent. These runs shared the machine
with other checks. Timing differences are specific to this workload.

| Kernel | Seconds | GB allocated | Map networks | Vector networks |
|---|---:|---:|---:|---:|
| Original | 11.683 | 21.97 | 332,613 | 61,483 |
| Explicit intensity | 10.802 | 19.90 | 168,531 | 30,911 |
| Explicit intensity and missing-field shortcut | 9.738 | 17.64 | 1,743 | 0 |

All three traces produced byte-identical decision records, including the
tree, first witness [3 4 5], 87 tells and 69 recoveries. Median time fell
16.6% and allocation fell 19.7%. Median activation counts remained near
192,000. The change reduced work per search without changing branch selection.

## Why construction fell

Both merge and strongest dispatch now require a network explicitly returned
by `(intensity/install network)` for intensity ranking. Tagged values alone
do not enable ranking. The second change skips conversion for absent keyword
slots on ordinary persistent hash and array maps, and on vectors except
for the synthetic `:count` slot. It preserves network dictionaries, present
fields, indices and reactive slot links. It leaves the dependency protocol
in place.

A separate run counting call sites found 1,745 map constructions, including
1,555 for application contexts. The other 190 came from AST, closure and
operator construction. No vector constructions remained in this run.
These counts vary slightly across runs. Repeated absent dependency and base
reads still occurred, with no observed intensity reads in the host keyword
probe. The remaining constructors implement compiler structures.

The instrumented trace spent 4.89 s of 9.44 s of invocation time in 87
classify calls, including any nested child work. Setup took another 2.05 s.
Only 3 of 1,887 stack samples included map construction. Lexical binding
lookup appeared in 238 samples. Investigate that lookup within classification
before changing application construction. Samples can overlap and give no
guarantee of a speedup.

## Evidence

Local evidence directory `~/reports/lain-intensity-KdfyE3` contains the
kernel and infrastructure patches, comparison driver, times, steps, stack
samples, decision records and site counters. The final patch was tested
via local roots. The published dependency pins remain unchanged.

## Checks

Both infrastructure suites passed (191 and 216 tests), along with compiler
(216), runtime (194), World Search (56) and guided search (3). The focused
research-kernel checks passed 565 assertions. The full research kernel suite
was outside this run. The repair arm took 1.016 s median on the final kernel
for the same first-answer problem. World Search still took about 9.6 times
as long.

The exhaustive comparison passed all six fixtures with one warmup and
one measured trial each. Both arms matched the expected answers and passed
the soundness checks for learned no-goods. Answer counts were Pythagorean 2,
irrelevant 9, unsatisfiable 0, disjunction 15, multiple 1 and consistent 8.
