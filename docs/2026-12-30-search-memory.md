# World Search memory profile, December 30

Same local kernel patch, first Pythagorean fixture, JVM settings and hardware
as the [intensity experiment](2026-12-30-intensity.md). These are separate
diagnostic runs with one warmup each. All runs checked the witness, counts
and decision tree against the prior trace. No provider calls, policy changes
or runtime edits. Evidence lives in ~/reports/lain-intensity-KdfyE3/mem.

## Heap

live.clj requested full collections before selected classify invocations.
After warmup the live JVM heap measured 51.94 MB, then 58.61 MB before
call 1, 66.99 MB before call 10, 67.23 MB before call 87 and 51.95 MB
after return. A further run ended at 39.48 MB when references could be
released. This measures JVM heap at checkpoints. It cannot rule out
intra-step peaks, native memory growth or leaks on larger searches.

alloc.clj measured 17.746 GB allocated by the main thread in 11.754 s
with JFR enabled. The 42 reported GC pauses between JVM uptime 17219
and 28978 ms totaled 282 ms. Concurrent collector work is separate.
The earlier fast/steps.tsv trace averaged 89.73 MB per classify call for
the first ten and 89.60 MB for the final seven. Child rows are nested.

## Direct counters

direct.clj wrapped four functions for one run. Durations include
instrumentation and allocations include some wrapper overhead. Compare
the 18.40 GB instrumented total with 17.75 GB on the JFR run.

| Function | Calls | GB | Seconds |
|---|---:|---:|---:|
| local-binding-ids | 17,034 | 2.834 | 1.179 |
| enqueue-all | 565,439 | 2.748 | 1.097 |
| entry? | 2,934,706 | 1.761 | 1.388 |
| application-topologies | 1,965 | 1.987 | 0.811 |

Read.java exports main-thread JFR samples. stats.py and group.py exclude
the first allocation event whose 22.90 GB weight includes pre-recording
work. The remaining weights total 17.74 GB. About 4.54 GB of sampled
weight included pr-str, especially queue ordering and stable node IDs.
This overlaps the counters. The queue sorts sets by printed ID. Test
cheaper ordering with exact schedule comparisons, including mixed node
types. Also test direct lexical indexing against the existing full scan
and constant-size premise validation against exact key-set equality.
No speedup has been established for these proposals.

## Queue comparison and lexical scans

A follow-up in order.clj used process-local redefinitions on the same
fixture. Unsigned UUID halves reproduced printed ordering for all 42,282
multi-element sets in the checked run. All runs reproduced the saved decision
tree. One uninstrumented comparison with the replacement followed by the
original gave 8.496 versus 9.264 seconds and 15.32 versus 17.73 GB. This
single pair does not establish a general speedup or cover mixed ID forms.
Of 17,034 local candidate scans, 2,860 already had a current binding and
14,174 found no candidates. The latter count includes repeated scans.
