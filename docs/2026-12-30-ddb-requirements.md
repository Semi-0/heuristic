# Choosing the publication step once

The [previous pass](2026-12-30-ddb-selection.md) still built a conditional network each time the classifier checked whether the question had multiple requirements. The requirement list belongs to the question. Which requirement fails depends on the situation.

[Search initialization](../experiments/world-search/search/ddb.lain) now selects the publication step once. A single requirement stays available as `:current-test`. For multiple requirements, [publish-many](../experiments/world-search/search/contradiction.lain) calls the ordinary publisher once and selects a requirement in the resulting situation. The original `:test` retains all checks and names. The selection rule keeps a pending test unless a later one fails. A current failure ends the traversal. The previous internal `prefer-failure` helper was folded into this rule.

This keeps the same continuation sequence for the single-goal benchmark. It avoids putting a second scheduling step between publication and classification. An alternative that delayed jump arithmetic increased allocation to about 3.41 GB and was discarded.

## Measurements

One JVM alternated the previous and current Lain sources on prepared questions. Each version had one warmup and four measured solves per case. The table gives medians. The [first-answer driver](../experiments/world-search/benchmarks/first_answer.clj) checks the numerical witness and learned no-goods. The comparison also checked answers, status, tells, recoveries, pruning, jumps, resolutions, decision trees and conflicts.

| Case | Previous time | Current time | Previous allocation | Current allocation |
|---|---:|---:|---:|---:|
| First Pythagorean witness | 4.993 s | 4.059 s | 3,365 MB | 3,032 MB |
| Three hypothetical closures | 2.245 s | 1.969 s | 1,259 MB | 1,203 MB |

These are matched comparisons on a shared machine. The 3.975 s in the previous report comes from a different run. Times are sensitive to machine load. The new numerical search had a median 142,143 activations, down from 150,080. The first witness remained [3 4 5] with 87 tells and 69 recoveries.

Separate traces show 806 continuation calls in both versions. Map networks built during classification fell from 87 to zero. Allocation in classification fell from 988 to 654 MB. Setup still cost 492 MB and extending 87 worlds allocated 1,022 MB. Setup and extension are included in the benchmark. The new version retained 3,929 nodes, up 44, while peak node count fell from 5,110 to 5,063. These are counts of graph nodes, not memory measurements.

## What one tell costs

A separate control repeatedly extended the same immutable root with the fact that a equals 3. Each child was checked for the expected value or pending state. The parent input had to remain open. After five warmups, eleven trials gave these median main-thread allocation counts.

| Connected expression | World library | Full search library |
|---|---:|---:|
| Input alone | 255,296 bytes | 257,432 bytes |
| Square | 1,706,104 bytes | 1,697,160 bytes |
| Pythagorean constraint with two unknowns | 4,096,488 bytes | 4,066,584 bytes |

Adding the search library changed the cost little in these controls. The arithmetic connected to the input had a much larger effect. This experiment excludes the search loop and does not establish a general lower bound. The targets of 100 ms and 10 MB remain open.

## Reproduction

The local snapshots, drivers and logs are under ~/reports/lain-intensity-KdfyE3/topology/next/pass2. Use candidate-pair.clj for the alternating comparison, candidate-trace/steps.tsv for per-step allocation and tell.clj for the input control. The previous trace is in ../lain/steps.tsv. The sources started at Heuristic 96b5a4f with the changes in the previous report. The research kernel remained c530fb0 plus the saved call graph patch. Java 21 ARM64, two active processors, 1,500 MiB comparison heap and 1,300 MiB trace heap. No provider calls, compiler modifications, kernel modifications or runtime modifications were needed for this pass.

## Verification

The full World Search suite passed 57 tests and 492 assertions, including a new three-requirement regression. All six orderings of three independent requirements produced the same answers, status, tells, recoveries, jumps, tree, conflicts, no-goods, pruning and resolutions as the previous version. The six exhaustive fixtures matched their reference results. Three guided tests with 49 assertions and a separate live late-binding check with nine assertions passed. The chain, unreachable goal and upstream-only conflict checks also passed.

The three solver files dropped from 216 to 215 physical lines and from 184 to 183 nonblank, noncomment lines in this pass. The original source before both passes had 221 physical lines.
