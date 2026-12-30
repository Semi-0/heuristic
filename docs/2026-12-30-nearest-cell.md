# Nearest lexical cell, December 30

The research and standalone compilers now use the same local lookup
procedure. The nearest declared or runtime current binding wins even if
its cell is empty. Only a frame without a current binding needs a candidate
check. That check uses reduce-kv directly over runtime entries and stops
at the second distinct candidate. An ambiguous frame blocks inheritance.
Only a miss advances to the parent. There is no global lookup cache.

## Measurement

The baseline is e1a376f plus the local opt-in intensity and missing-field
patch. The comparison adds only the lexical patch. The standalone compiler
base is 8620101. The scheduler still uses printed IDs. Both arms use the
same working-tree World Search driver at heuristic base 3b63e3e with no
provider calls or solver policy changes.

Linux ARM64, Java 21, 1,300 MiB heap and two visible processors on CPUs
16 and 17. The first Pythagorean search ran in four JVMs in original,
modified, modified, original order. Each did one warmup and three measured
runs. Other tests ran on separate cores on the same host. Allocation is
cumulative main-thread allocation. Each result was checked against the
previously saved decision tree, witness and recovery counts.

Local evidence directory ~/reports/lain-intensity-KdfyE3/lex includes
research.patch, compiler.patch, per-run logs, trials.clj, counts.clj
and stats.py. The fallback can still examine unrelated runtime entries
when a frame lacks a current binding.

## Results

| Median over six trials | Before | After |
|---|---:|---:|
| Seconds | 9.679 | 8.821 |
| Allocated GB | 17.744 | 14.857 |
| Activations | 192,426.5 | 192,364.5 |

Time fell 8.9% and allocation fell 16.3%. Times ranged from 9.143 to
10.511 s before and 8.469 to 8.904 s after. Every trial reproduced
[3 4 5], 87 tells, 69 recoveries and the saved decision tree.

Separate diagnostic runs counted 17,032 candidate scans before and 7,087
after. The sum of runtime table sizes across those calls went from
9,010,889 to 3,751,024. This latter measure is an upper bound on entries
visited because ambiguous results can return early. The scheduler and
TTMS validation were unchanged.

## Verification

The standalone compiler, runtime, World Search and guided search suites
passed. The focused research compiler run passed 111 tests with 397
assertions. All six exhaustive fixtures matched their answer oracles and
passed learned no-good soundness checks. The full research kernel suite
was not rerun. No published pins changed.
