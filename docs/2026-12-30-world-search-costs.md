# World Search and premise repair on the December 30 solver

This comparison uses World Search at `9fb66d6fd0a4b76a9764f4f2e2b7a04f9f9a24c6`
and compiler-2 at `9f8516b3706a2eaa6b1f8816fc4395dc9ff4af16`. It covers
the [six original numeric predicates](../experiments/world-search/benchmarks/cases.clj).
The earlier [December 23 results](2026-12-23-world-search.md) describe a
different World Search implementation. No model, remote provider or editor
participated. Measurements are local to this machine.

## Time to one answer

The [first-answer harness](../experiments/world-search/benchmarks/first_answer.clj)
uses identical domains and predicates. World Search uses the public
`choose` model with its decision trace. The stock repair interface normally
enumerates every answer. A benchmark-only adapter suppresses the observer
that blocks an answer to force another search. It reads the original
validated tuple once repair settles, checking for idle on success and
exhaustion otherwise. Choice, withdrawal, learning and backtracking are
unchanged. This compares the two implementations with their respective
control and reporting costs. It cannot isolate the cost of immutability.

The table reports median elapsed milliseconds. A withdrawal counts a
unique retracted version at its source. World Search had zero withdrawals
in every run.

| Predicate | Repair ms | World ms | World / repair | Repair withdrawals | World child situations |
| --- | ---: | ---: | ---: | ---: | ---: |
| Consistent | 25.8 | 1,160.4 | 45.0× | 0 | 3 |
| Multiple repairs | 213.4 | 1,602.9 | 7.5× | 7 | 4 |
| Disjunction | 26.5 | 1,163.8 | 43.9× | 0 | 3 |
| Unsatisfiable | 571.9 | 3,028.0 | 5.3× | 26 | 13 |
| Irrelevant variable | 56.5 | 1,593.7 | 28.2× | 3 | 4 |
| Pythagorean | 1,285.1 | 14,168.4 | 11.0× | 54 | 87 |

Both solvers found [3, 4, 5]. World Search reached 69 failed predicates
before its first success. It used 192,309 runner activations and allocated
25,448 MiB cumulatively on the calling thread. Repair used 25,442
activations and 2,216 MiB. The consistent case needed zero recoveries
in either solver. World Search still used 11,178 activations and allocated
2,128 MiB, compared with 523 and 39 MiB for repair. These numbers include
temporary objects. They do not measure peak live memory.

The oracle accepts any one valid tuple. For the irrelevant-variable
fixture, repair returned [1, 2, 3] and World Search returned [1, 2, 1].
Both satisfy b = 2. Search order differs, and the two solvers can do
different amounts of work before reaching an answer.

## Exhaustive comparison

The [unchanged enumeration harness](../experiments/world-search/benchmarks/compare.clj)
uses the original stock repair strategy and the lexical Lain solver.
All 48 runs including warm-ups matched their exhaustive oracles and
passed the nogood checks. The first-answer path above builds a traced
model. This enumeration path uses the older lexical entry point without
the tree. Compare the arms within a table. Subtracting the times across
tables would confound reporting and setup with search length.

| Predicate | Answers | Repair ms | World ms | World / repair |
| --- | ---: | ---: | ---: | ---: |
| Pythagorean | 2 | 3,070.7 | 21,780.3 | 7.1× |
| Irrelevant variable | 9 | 341.5 | 3,178.9 | 9.3× |
| Unsatisfiable | 0 | 545.3 | 2,657.7 | 4.9× |
| Disjunction | 15 | 729.8 | 5,956.4 | 8.2× |
| Multiple repairs | 1 | 202.6 | 1,831.0 | 9.0× |
| Consistent | 8 | 128.6 | 2,405.5 | 18.7× |

On Pythagorean enumeration, the earlier World Search used 163,862
activations and 155 child situations. This version used 325,625
activations for the same 155 children and 123 recoveries. Repair used
59,641 activations in both experiments. The increase in work per search
is observable even without the public decision tree. Historical timings
used a different heap limit. This comparison alone cannot assign the
regression to a particular commit.

## What the timer measured

These are separate profiled runs. Each row is a median of three trials,
so individual medians need not sum to the total.

| Pythagorean first solution | Calls | ms | Allocated MiB | Activations |
| --- | ---: | ---: | ---: | ---: |
| Classify settled prefixes | 87 | 6,135.9 | 10,269.0 | 73,638 |
| Local proposal and search continuation | 174 | 2,014.7 | 3,429.1 | 24,377 |
| DDB handler | 69 | 1,959.0 | 3,480.0 | 19,596 |
| Install continuation applications | 15 | 1,152.9 | 2,125.3 | 9,783 |
| Extend and settle child worlds | 87 | 1,134.2 | 1,914.8 | 13,084 |
| Select repair | 84 | 680.2 | 998.6 | 16,296 |
| Learn nogoods | 84 | 593.2 | 973.2 | 13,776 |
| Whole solve including other steps | 1 | 14,772.1 | 25,115.7 | 192,324 |

The [execution loop](../experiments/world-search/search/adapter.clj)
caches each installed continuation application by callable within a solve.
It invokes the prepared application against a new argument. Setup
costs about 8% of the Pythagorean solve. The [classification step](../experiments/world-search/search/contradiction.lain)
observes the goal and marker, checks the evidence and selects the next
step after each publication. It accounts for about 42% of time, including
the network work needed to run those operations. Child-world extension
accounts for about 8%.

On the consistent fixture, ten template installations took 814.7 ms
out of 1,184.6 ms. Three classifications took 240.5 ms, while three
child additions took 17.5 ms. Fixed setup dominates this short search.

## Missing-slot control

The [isolated diagnostic](../experiments/world-search/benchmarks/profile/slot_reads.clj)
returns nil for a missing keyword on ordinary persistent maps and for
keyword lookups other than :count on vectors. It keeps existing fields
and named networks on their usual path. This avoids constructing a
temporary network just to discover that a field is absent. Both solvers
ran with this change in a separate JVM. No runtime source was changed.

| Predicate | World ms | World control ms | Reduction | Repair control ms |
| --- | ---: | ---: | ---: | ---: |
| Pythagorean | 14,168.4 | 9,840.3 | 31% | 1,084.8 |
| Irrelevant variable | 1,593.7 | 1,398.6 | 12% | 46.5 |
| Unsatisfiable | 3,028.0 | 2,408.1 | 20% | 483.1 |
| Disjunction | 1,163.8 | 1,056.9 | 9% | 23.5 |
| Multiple repairs | 1,602.9 | 1,461.3 | 9% | 189.5 |
| Consistent | 1,160.4 | 1,100.6 | 5% | 25.0 |
