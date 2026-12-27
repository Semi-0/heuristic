# Faster follow-up decisions for optional subgoals

[Tracked reports](2026-12-26-tracked-goals.md) reuse this resolver after each selected event and test loss of support within one batch.

The [later refinement study](2026-12-26-goal-refinement.md) changes how computed graphs enter the resolver. Its [audit](/home/lain/reports/lain-deepswe-20261225/goal-refinement/check.sh) checks the source used for the timing comparison below.

December 26, 2026. **Mean time to a verified result fell from 33.316 to 28.959 seconds** in four local scripted controls. Five follow-up decisions saved 4.774 seconds on average. Setting up the graph cost an extra 0.174 seconds. This comparison measures a change to the same Lain planner in a small fixture. It gives no live Flash, Heuristic, Autolith or SWE-bench performance estimate.

[Private replay of all four controls](/home/lain/reports/lain-deepswe-20261225/goal-batches/replay.html) · [Measurements](/home/lain/reports/lain-deepswe-20261225/goal-batches/summary.log) · [Verification](/home/lain/reports/lain-deepswe-20261225/goal-batches/verified.txt)

## What changed

The [earlier product control](2026-12-26-goal-trees.md) spent 13.508 seconds on seven policy decisions. Its five follow-up decisions all reused the evaluator. Extending the child world for these five observations accounted for 9.013 seconds. Reusing the evaluator still left the full ordered task traversal on the path to every grant.

The [Lain plan](../experiments/world-search/observatory/route.lain) now captures one resolver for its task declarations. [The resolver](../experiments/world-search/observatory/history.lain) validates dependency order, references and uniqueness with the [existing fold](../experiments/world-search/observatory/agenda.lain) when constructing the network. The author still supplies live reports and a ranking function. Every decision considers the current board. The direct team and custom continuation paths remain available.

On each call, the network finds the tasks whose prerequisites all appear in the report set. It keeps only reports on those tasks. If a report lacked support, it repeats with the reduced set. Otherwise the remaining eligible tasks without a report are open. Every repeat shrinks the list, including duplicate claims. With prerequisites restricted to earlier tasks, the first task has no predecessors and each subsequent task has the same supported predecessors as in the ordered fold. The resulting task order follows declaration order.

For example, take independent X and Y, Z depending on X, and W depending on Z and Y. Reporting W, Z and Y without X removes Z, then W. Y stays reported and X alone is open. Reports are scheduling advice. A separate verifier still checks the artifact.

The existing `data:subsets` and `data:where-in` primitives moved from the [search adapter](../experiments/world-search/search/adapter.clj) to the [shared row library](../experiments/world-search/world/rows.clj). Both the ordinary planner and the optional search library now expose them. No host code chooses a task, decides which claims to keep or supplies a ranking. No kernel changes.

## Same task and controls

The [script](../experiments/world-search/observatory/deepswe/goal_tree_control.py) gives the same author program and fixed replies to fresh local interpreters and disposable Git checkouts. Four worker workspaces and four model slots were available. Each used seven of 24 scripted requests including the architect. Context limit was 131,072 with 12,288 reserved for completion, a character counter and a nominal allowance of 24 × 131,072. No provider, sampling or official grading. The shell fixture accepts only fixed local labels. The verifier checks the product and reapplies the patch in a clean checkout.

The [paired driver](/home/lain/reports/lain-deepswe-20261225/goal-batches/paired.sh) took source copies and ran the original and revised implementations in both orders. These clocks start at the local session and include interpreter startup, planning, work, verification and cleanup through the fixture’s final wall measurement. All values are seconds.

| Control in execution order | Architect requested | Initial graph decision | Five follow-ups | All orders | Proof | Wall |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Ordered 1 | 14.017 | 2.162 | 9.454 | 13.141 | 33.417 | 33.511 |
| Batched 1 | 14.175 | 2.276 | 4.819 | 8.626 | 29.063 | 29.156 |
| Batched 2 | 13.769 | 2.355 | 4.981 | 8.879 | 28.856 | 28.947 |
| Ordered 2 | 13.475 | 2.122 | 9.894 | 13.648 | 33.214 | 33.306 |
| **Ordered mean** | **13.746** | **2.142** | **9.674** | **13.395** | **33.316** | **33.408** |
| **Batched mean** | **13.972** | **2.316** | **4.900** | **8.752** | **28.959** | **29.051** |

The initial order inviting the architect is included in all orders. Extending the world inside the five follow-ups fell from 9.013 to 4.248 seconds on average. These durations are nested. The full wall saving was 4.357 seconds, about 13%. The two initial worker grants left two slots idle. The product worker received a grant only after both readings were reported. The four patches matched byte for byte and verified with three premises.

The [audit](/home/lain/reports/lain-deepswe-20261225/goal-batches/audit.py) compared all 124 events per control by role and kind, with additional checks for grants, task states, reports, evidence delivery, tool output digests and proof. It excludes varying clocks, request UUIDs and Git commit IDs. The first audit assumed every context projection contained an observation list. The field is optional. The corrected audit compares absent fields explicitly. Earlier checks also needed their archived source paths restored in the temporary verification tree. All four 23-entry ledgers independently replayed to a sealed board with 17 credits and four free slots.

## Other checks and limits

- An [isolated replay](../experiments/world-search/observatory/deepswe/replay_orders.clj) matched the old product journal’s offers, task descriptions and continuation state under both plans. Its five follow-up queries took 8.965 seconds with the old plan and 4.186 seconds with the new one. Both used the same staged evaluator. This separate diagnostic excludes tool work and verification.
- [Differential tests](../experiments/world-search/observatory/deepswe/check_goal_batches.clj) matched the ordered fold on all 16 subsets of a four-task graph, a repeated report, a foreign ID, a duplicated task, a forward dependency and a self-dependency. [Recorded answers](/home/lain/reports/lain-deepswe-20261225/goal-batches/queries.log).
- The three archived Flash programs matched ten checkpoints and five controlled variations. Replaying seven older product orders and 21 other decisions, including direct work, matched with evaluator replacement after four uses. No historical command ran.
- The flow, world and search suites passed 320 assertions across 29 tests. Three allocation tests passed 28 assertions. The focused Python suite passed 56 tests. Firefox at 390 and 1,344 pixels checked graph states, source inspection and scrubbing for each saved control. Hosting was unchanged.
- Only two executions per implementation and one three-task scripted workload were timed. A long chain of withdrawn reports can require several passes. Setup can dominate a short plan. The fixtures cannot establish whether a live author chooses this feature, reasons from the feedback, or improves resolution or speed on real assignments.

Worktree base `55e2c88` with local changes, embedded runtime `9f8516b`. [Source pins](/home/lain/reports/lain-deepswe-20261225/goal-batches/sources.sha256) · [Original files](/home/lain/reports/lain-deepswe-20261225/goal-batches/before/original.sha256) · [Read-only checks](/home/lain/reports/lain-deepswe-20261225/goal-batches/check.sh). The checks verify saved test outputs and recompute the comparison and replay page. They do not execute the controls again.
