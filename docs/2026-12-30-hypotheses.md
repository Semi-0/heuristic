# Named premise closures in situation-based DDB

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
