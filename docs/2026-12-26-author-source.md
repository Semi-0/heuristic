# Choosing how much to search

Follow-up on December 26. [Optional worker briefs](2026-12-26-brief.md) let the search plan pass the measured comparison to workers without changing their grants.

December 26, 2026. **Both plans solved the same local assignment. Direct assignment finished 12.633 seconds sooner.** The exploratory author found a cheaper search order, but the savings on this small problem did not cover the cost of the experiment.

[Inspect the plan at event 10](/home/lain/reports/lain-deepswe-20261225/author-source/replay.html#event-10) · [Phone](/home/lain/reports/lain-deepswe-20261225/author-source/choice-390.png) · [Desktop](/home/lain/reports/lain-deepswe-20261225/author-source/choice-1344.png) · [Verification](/home/lain/reports/lain-deepswe-20261225/author-source/verified.txt)

## What the agent chooses

The [open prompt](../experiments/world-search/observatory/deepswe/open_prompt.txt) asks the author to minimize time to a verified result under the available budget. A single worker, several workers, idle slots, new networks and strategy changes are all valid choices. An author can stop at a single expression such as `(define plan (plan:team (data:vector "left")))` when that name is available. The [solve port](../experiments/world-search/observatory/solve_port.clj) checks grants. The task verifier establishes completion.

For this comparison the [direct plan](../experiments/world-search/observatory/deepswe/goal_tree_control.py) assigns the two inputs and a dependent writer. The [second plan](../experiments/world-search/observatory/fixtures/reader-search.lain) constructs an assignment problem in a child Situation. It tests two priority rules on the same input. Searching the constrained writer first reduces assignments tried from five to four with the same two feasible pairs. The plan retains the revised rule and uses the selected answers to assign readers and a writer. This author chose the criterion. The host gives no reward for using DDB or changing a rule.

## Matched offline control

| Scripted plan | Source units | Author order | All orders | First proof | Full wall | Calls |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Direct | 659 | 2.103 s | 8.660 s | 28.711 s | 28.855 s | 7 |
| Two search orders | 2,749 | 11.443 s | 21.181 s | 41.396 s | 41.488 s | 7 |

The author order is included in all orders. Times start at the [fixture](../experiments/world-search/observatory/deepswe/agenda_control.py) log opening. Wall includes setup, planning, tool work, verification, cleanup and an independent application of the patch. Both had four slots, 24 calls, a 300-second deadline and simulated headroom of 24 × 131,072 tokens. Inference replies were scripted, with zero provider calls, sampling or actual token spend. The two reader requests were logged before either replied. Two slots stayed idle at their opening grant. The writer received work after both reports. All six worker packets per case carried the current source, grant feedback and the expected retained action summary. Each run produced the same patch, three supporting premises and a clean result of 42.

Extra order time was 12.521 seconds. Of that, the author order accounted for 9.340 seconds. Across all orders the isolated source phase grew from 2.462 to 10.854 seconds and wake extension from 4.341 to 7.457 seconds. These are overlapping breakdowns of the same wall time. One observation per plan with other offline checks running cannot establish a typical effect. Fewer assignments in a toy search do not establish end-to-end speed. This leaves voluntary use by Flash, live resolution and the matched Heuristic comparison open. SCC remains interrupted and ungraded.

## More room to compose Lain

The [previous control](2026-12-26-tracked-goals.md) left 2,206 UTF-16 code units after installing the library. With the latest dispatcher, concatenation would leave 2,107. The [session](../experiments/world-search/observatory/solve_session.py) now passes the library and author separately to the [allocation boundary](../experiments/world-search/observatory/allocation.clj). The [isolated evaluator](../experiments/world-search/observatory/worker.clj) installs the 6,725-unit base, 23,934-unit library and author's file through [one declaration](../experiments/world-search/world/program.clj). Each file has an independent limit of 32,768 units. The library's forward reference to `plan` stays live. Plain World loads remain single-source. The generation budget, context, evaluator limits and retained Situation bounds still apply.

The first development program opened both readers and stalled on the first wake. Its top-level `eligible` binding interfered with a dispatcher binding. Renaming the example worked. The final [Lain dispatcher](../experiments/world-search/observatory/agenda.lain) instead gives its temporary values local cells. The reported run used the original failing source. Other networks in the same scope should also use local bindings. The first audit incorrectly compared a rewrite expression with its wrapped definition. The first reconstruction compared Clojure opcodes directly with JSON strings. Both now check the recorded representation, including the full retained definitions. The original failures and intermediate controls are preserved privately.

The [source check](../experiments/world-search/observatory/deepswe/check_source.clj) accepted 32,768 units, rejected 32,769, malformed file combinations, imports and a stale library digest. The [World tests](../experiments/world-search/tests/world_test.clj) checked evidence and late input across files. The [journal replay](../experiments/world-search/observatory/deepswe/check_timer.clj) matched 14 decisions and 46 lease events, reconstructing each plan at zero-based orders 2, 4 and 6. A prior single-string journal reproduced three decisions and eleven lease events. A separate [offer replay](../experiments/world-search/observatory/deepswe/replay_orders.clj) reproduced the search grants on one evaluator. Firefox checked both private views at 390 and 1,344 pixels. The hosted site is unchanged.

A [separate composition](/home/lain/reports/lain-deepswe-20261225/author-source/joint.clj) combined the two archived [Flash Django declarations](2026-12-26-goal-refinement.md) in one 2,162-unit program. The wrapper and worker mapping were supplied by the test. The seven-task graph matched seven recorded checkpoints after refinement. Withdrawing one guard in an eighth synthetic observation reopened that check alone and preserved four independent reports. The test did not invoke Flash or grade a task.

## When reuse helped

The [separate scheduling control](2026-12-26-rule-reuse.md) compares remembering an applicable rule with repeating the search on each eligible decision. The new [offline log](/home/lain/reports/lain-deepswe-20261225/author-source/rules.log) shows **48.508 seconds with reuse and 145.137 seconds with repeated search** across eight decisions per arm. The two-slot arms matched grants, retained rule histories, restarts, readiness and all 24 lease events each. This measures a scripted scheduling loop. It has no task grade or model calls. The product test above asks a different question about the cost of conducting an experiment in the first place.

## Evidence

Workspace base `55e2c88` with local changes, clean embedded runtime `9f8516b`, zero kernel changes. The [driver](../experiments/world-search/observatory/deepswe/source_control.py) and [audit](../experiments/world-search/observatory/deepswe/audit_source.py) use the ordinary open assembly. The audit rejected sixteen altered records. Focused checks covered 70 Python tests and 47 JVM tests with 581 assertions. [Scheduling](../experiments/world-search/observatory/check_study.clj) and [rule reuse](../experiments/world-search/observatory/check_rules.clj) also used separate files.

Private [source pins](/home/lain/reports/lain-deepswe-20261225/author-source/sources.sha256), [receipts](/home/lain/reports/lain-deepswe-20261225/author-source/receipts.sha256), [measurements](/home/lain/reports/lain-deepswe-20261225/author-source/results.json) and [offline verifier](/home/lain/reports/lain-deepswe-20261225/author-source/check.sh) preserve the evidence. The verifier regenerates the Python audits, validates the recorded JVM and browser checks, and reconstructs the prior tracked-goal evidence from the saved source versions.
