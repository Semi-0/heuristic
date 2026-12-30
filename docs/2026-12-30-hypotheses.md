# Named premise closures in situation-based DDB

## Direct solve with TTMS closures

The project REPL accepts `(ddb:solve clauses)`. A single quoted vector holds
the candidate definitions and requirements. Output columns follow the first
declaration of each name, or an optional caller-supplied projection. Each
hypothetical callable receives the TTMS support of its selected decision.

The complete world-search suite passed 39 tests and 400 assertions. The
three-stage query found one answer for 41 and no answers for 99. A regression
test also updates the middle decision in the compiled application graph.
Starting with `triple` at epoch 1 produced 41. Withdrawal at epoch 2 made
the output pending. Restoring `triple` at epoch 3 recovered 41, a replayed
epoch-1 update left it at 41, and selecting `double` at epoch 4 produced
26. Both other decisions retained their epoch-1 versions throughout. The
public REPL returns a completed search report for each call.

Five measured fresh queries after one warm-up per case, using the benchmark
command below on Linux ARM64 and Temurin 21. Timings include compilation,
search and conflict collection in a prepared research session.

| Goal | Answers | Tells | Recoveries | Median | Range |
| --- | ---: | ---: | ---: | ---: | ---: |
| Full chain equals 41 | 1 | 14 | 7 | 2.813 s | 2.791–2.893 s |
| Full chain equals 99 | 0 | 14 | 8 | 2.669 s | 2.638–2.699 s |
| Only the first stage equals 6 | 4 | 8 | 1 | 1.808 s | 1.773–1.815 s |

## Earlier distributed-closure benchmark

Three networks have two alternative definitions each. A distinct named
premise guards each definition. The requirement tests the output of the
chain on input 5. All eight outcomes were checked against an independent
arithmetic enumeration, including the failed operands and the decision
premises in every conflict. An explicit stale-epoch closure stayed pending.
The world-search test entry point passed 37 tests and 383 assertions.

| Requirement | Answers | Tells | Recoveries | Levels skipped | Median ms | Range ms |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Full chain equals 41 | 1 | 14 | 7 | 0 | 2822 | 2788–2920 |
| Full chain equals 99 | 0 | 14 | 8 | 0 | 2714 | 2707–2740 |
| Only the first stage equals 6 | 4 | 8 | 1 | 2 | 1663 | 1644–1676 |

A tell creates a child situation for one choice. The full chain needs all
three choices before its comparison settles. For the upstream-only goal,
the solver rejects `a=plus-ten` independently of `b` and `c` and retains
all four combinations under `a=plus-one`.

Five timed queries followed one untimed warm-up per case. Each trial expanded,
compiled and solved a fresh question against a prepared library, including
conflict collection. Timing excluded JVM startup, preparing the library,
terminal output and rendering. Linux ARM64, Temurin 21, two JVM processors,
1300 MiB maximum Java heap. No external model or provider was involved.

From `experiments/world-search`:

```bash
clojure -J-Xmx1300m -J-XX:ActiveProcessorCount=2 -M -m benchmarks.hypotheses 5
clojure -J-Xmx1300m -J-XX:ActiveProcessorCount=2 -M -m tests.run
```

[Research runtime pin](../experiments/world-search/deps.edn) ·
[Example](../experiments/world-search/examples/hypotheses.lain) ·
[Oracle and negative controls](../experiments/world-search/tests/search_test.clj)
