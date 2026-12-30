# Lexical lookup and World Search, December 30

Compiler-2 already reads frame slots. The remaining candidate checks ran in
ordinary cell merges, strongest selection, named-network joins and layered
dispatch. The research kernel moved from `9f8516b` to `e1a376f`. World Search
moved from `9fb66d6` to `2b4df29` for the kernel pin and fixture names.
The solver policy and the application cache did not change.

## What ran

The same local benchmark sources ran against both kernels on Linux ARM64,
Temurin 21, two visible processors, a 1,300 MiB heap and one warmup. No
provider calls were involved. The first-answer driver checks a witness against
the oracle. The exhaustive driver checks every answer and learned no-good.
The [measurements](../experiments/world-search/benchmarks/2026-12-30-lexical-removal.edn)
include warmups as trial −1. Each pair below gives the median before and
after removal over three measured trials. Allocation counts include temporary
objects and do not measure retained memory.

| Fixture | First World ms | First repair ms | All World ms | All repair ms | First World allocated GB |
| --- | ---: | ---: | ---: | ---: | ---: |
| consistent | 1,330 → 1,331 | 30 → 32 | 2,960 → 2,338 | 159 → 130 | 2.21 → 2.15 |
| multiple | 1,742 → 1,910 | 239 → 284 | 1,972 → 1,891 | 216 → 209 | 3.06 → 2.99 |
| disjunction | 1,277 → 1,314 | 30 → 29 | 6,429 → 6,352 | 798 → 856 | 2.23 → 2.16 |
| unsatisfiable | 3,155 → 3,156 | 588 → 593 | 2,974 → 2,511 | 606 → 567 | 5.66 → 5.16 |
| irrelevant | 1,695 → 1,715 | 62 → 54 | 3,571 → 3,087 | 402 → 349 | 3.03 → 2.95 |
| pythagorean | 14,892 → 12,988 | 1,334 → 1,209 | 24,302 → 18,932 | 3,519 → 2,968 | 26.53 → 22.61 |

The main runs overlapped other tests. The small first-answer cases showed
mixed timings. Repeating those cases sequentially on CPUs 16 and 17 with
five trials per arm gave World medians of 1,477 → 1,459 ms for consistent,
1,851 → 1,736 for multiple, 1,312 → 1,266 for disjunction and 1,840 → 1,662
for irrelevant. Timing varies with load. Repair still reached the first
Pythagorean witness much sooner than World Search.

## What the trace established

A separate instrumented consistent-case run counted 25,918 recognitions,
all false, across setup and both solvers. It counted no scope candidate
construction, merge or strongest selection. This is a measurement of one
fixture. The Pythagorean JFR trace sampled the predicate on 493 of 3,010
baseline stacks and zero of 3,863 candidate stacks.

The Pythagorean decision records matched byte for byte. Both found
`[3 4 5]` after 87 tells and 69 recoveries with no World withdrawals.
Each recorded 15 application setups and 806 invocations. Summing setup and
invocation rows, excluding nested child rows, map network constructions
fell from 684,425 to 332,613 and vector networks from 126,923 to 61,483.
Ordinary slot access still materializes some compound networks.

The core suite passed 56 tests with 489 assertions on both kernels.
Guided fixtures now use distinct names for the fleet verifier and the pick
continuation. They passed 49 assertions with scripted replies. The Observatory
worker has a cumulative CPU limit. The single-worker run failed on both
revisions. Grouping tests into batches of eight with fresh workers and
rerunning the exhausted choosing-observations case alone covered all 83
tests successfully.

## Regression audit

Both research revisions ran 1,156 tests across 148 namespaces. The audit
combined the complete `all` selection with `relational-experiments`,
`rule-fixedpoint`, `ttms-compound`, `network-replay` and `bench-compare-test`.
Long-running suites were split by namespace and the six harness session
tests by test var. The failure names and locations matched on both revisions.

| Research suite | Failures | Errors |
| --- | ---: | ---: |
| Tracer topology | 10 | 0 |
| Compound tracer | 50 | 1 |
| Compound levels | 4 | 0 |
| Relational Datalog experiment | 0 | 1 |
| Editor network replay | 2 | 1 |
| Total on each revision | 66 | 3 |

Passing assertions changed from 11,619 to 11,605. Replacing the retired
candidate protocol fixtures with ordinary value checks accounts for 13.
The arity test checks each source form and saw one fewer definition.
The editor, session and context controls for World Search passed 35, 237 and
327 assertions respectively.

The release stack passed 189 infrastructure, 216 compiler and 194 runtime
tests. The separate network facts infrastructure passed 214 tests, and
the compiler passed 216 tests with that override. The pinned release source
uses infrastructure `a560530`, compiler `8620101` and runtime `622dc45`.
The public examples at `d302f90` use the matching source pins. Java extension
loading, the host dependency example, file premise selection and the five
local-choice models passed. The project REPL showed the rejected increment
and accepted double branches.

The ARM64 NixOS test verified a fresh install and upgrade, project
preservation, timestamped console output, graph export, REPL evaluation
and recovery from a corrupt download. The x86_64 smoke check used a
repackaged archive with the x86_64 JRE in an emulated Debian container.
GNU grep crashed under QEMU, so the clean retry used BusyBox grep and
verified installation, upgrade, one shell profile entry and a REPL result
of 42. A native x86_64 check is still outstanding. No release was published.
