# Recovering subgoals after evidence leaves the window

[Changing the graph during recovery](2026-12-26-evolving.md) lets the author replace the tasks themselves while keeping independent reports inside the same continuation.

Follow-up on December 26. [Independent author source](2026-12-26-author-source.md) supersedes the shared source allowance measured here.

December 26, 2026, 07:25 CET. **A Lain plan retained the independent multiplier report after the original evidence left its eight-event window.** When a candidate failed, the plan reopened the input, withdrew its dependent confirmation and blocked submission. A new input report alone could not unlock submission. Confirmation had to arrive again. The same policy completed three scripted solves, each with a fresh checkout check. It was expensive to run.

[Inspect the withdrawal at event 97](/home/lain/reports/lain-deepswe-20261225/tracked-goals/replay.html#event-97) · [Phone](/home/lain/reports/lain-deepswe-20261225/tracked-goals/withdrawal-390.png) · [Desktop](/home/lain/reports/lain-deepswe-20261225/tracked-goals/withdrawal-1344.png) · [Verification](/home/lain/reports/lain-deepswe-20261225/tracked-goals/verified.txt)

## What the author controls

The [open profile](../experiments/world-search/observatory/deepswe/open.lain) now offers a stateful alternative to recomputing a report set from each window. A fixed team, direct work and replacement of a plan remain available. No agent has to declare a graph, use a timer or improve its policy.

```clojure
(define plan (plan:track-goals steps (data:vector) relevant adjust goals:in-order))
```

The [constructor](../experiments/world-search/observatory/route.lain) accepts tasks, an initial vector of reported IDs, a view that selects events in their original order, a revision function and an ordering of eligible workers. The view and revision function in this [example](../experiments/world-search/observatory/deepswe/tracked_control.py) are supplied as Lain source. The policy reacts to ready signals and a real verifier refutation. Eight voluntary signals named `refutation` have their own namespace and cannot invoke the verifier.

The [Lain continuation](../experiments/world-search/observatory/history.lain) visits each selected new row once. The author receives the last supported IDs, this row and the current board. The [existing resolver](2026-12-26-goal-batches.md) checks the returned IDs against dependencies **before processing the next row**. A batch that withdraws and restores an input still loses its dependent report. A premature report while the input is absent is discarded. An unrelated branch keeps its report. The initial seed is checked the same way. On an empty update the plan can rank workers on the new board without growing the accepted history.

The lower-level `plan:scan-offers` takes a view, seed, batch update and an offer function. It keeps the result connected to the existing lease and agenda ports. The same continuation constructor drives ordinary [worker scans](2026-12-26-scan.md). Neither approach stores the working graph in Python. Source, retained Situations and observation history reconstruct a callback after an evaluator change.

## What the checks prove

The [fixture](../experiments/world-search/observatory/deepswe/agenda_control.py) uses the ordinary DDB endpoint and four disposable worker copies. The first grant after planning starts Left and Right together. Both requests were logged before either worker replied in all three cases. Right read the multiplier and reported it exactly once in each case. Late confirmed the input. Tool committed and submitted the product.

In the two repair cases the public product check rejected 41. The solver learned a conflict with one supporting assignment. **The example author chose to revisit the input.** The checker established failure of that candidate. It did not identify a faulty measurement. The resolver withdrew the dependent confirmation automatically. A repeated submission of the same patch was pruned without a second check. Only the corrected candidate passed. The three-premise proof, promotion and byte-identical patch were reconciled with an independent clean application yielding 42.

The [isolated cases](../experiments/world-search/observatory/deepswe/check_tracked.clj) used different names, a nonempty seed, a same-batch withdrawal and restoration, a blocked claim between them, a repeated window, a fresh dependent report and an unknown ID. The invalid ID yielded no offer. The [older scan cases](../experiments/world-search/observatory/deepswe/check_scan.clj) still rejected stale decisions and passed nested transfers.

## Timing

Execution order below. All times are seconds from the local session opening. Wall includes startup, planning, scripted requests, work, verification, release, clean patch application and fixture accounting. Orders are included in wall. Source preparation and continuation extension are nested in orders.

| Case | Calls including planner | Orders | Source and history rebuild | Wake extension | Total order time | To proof | Full wall |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Repair | 14 | 14 | 11.779 | 44.337 | 61.752 | 92.120 | 92.214 |
| Repair after eight unrelated signals | 22 | 22 | 19.971 | 51.535 | 81.783 | 123.368 | 123.466 |
| First candidate passes | 8 | 8 | 2.504 | 10.377 | 14.953 | 35.557 | 35.654 |

After the first eight evaluations, a replacement evaluator reconstructed the supported reports. The first repair decision took 16.243 seconds. The longer case had two such orders at 15.530 and 14.291 seconds. Ordering consumed 67% and 66% of wall respectively. Even a warm decision in the first repair took 7.762 seconds. The [phase receipts](/home/lain/reports/lain-deepswe-20261225/tracked-goals/post.log) identify world extension as the largest measured component. They leave the underlying cause open. No timing here estimates a speed advantage from remembering reports. The cases have different work counts, and other local checks overlapped some of the measurements.

Four slots, 24 calls, nominal 24 × 131,072 tokens, 131,072 context and 12,288 reserved for completion. Character counting, scripted replies and fixed local commands only. No live sampling, network request, new benchmark or official grading. The product verifier is stronger than the public patch applicability check in the historical pilot. The interrupted SCC attempt is unchanged.

## Replay and limits

The [audit](../experiments/world-search/observatory/deepswe/audit_tracked.py) reconstructed the evolving reports from the journal, checked the exact boards delivered to workers and reconciled requests, leases, proof and promotion. An independent [rebuild](/home/lain/reports/lain-deepswe-20261225/tracked-goals/rebuild.clj) used the [timer checker](../experiments/world-search/observatory/deepswe/check_timer.clj) with the measured eight-use evaluator lifetime. It reproduced 44 decisions and 138 lease events across three journals. Sixteen mutations were rejected. Focused checks passed 69 Python tests, 244 assertions in 17 allocation tests and eight [clock checks](../experiments/world-search/observatory/deepswe/check_time.clj).

In the [graph](../experiments/world-search/observatory/deepswe/pilot_view.html), select **Before withdrawal** and **Recent backjump**. The [projection](../experiments/world-search/observatory/deepswe/observe_pilot.py) compares reports only on identical task declarations, reducing them to local positions. A recent backjump is a temporal link. The author decides what to withdraw. Live projections omit private names, prompts and code. Scripted source and task names appear only in the audited local replay. Firefox checked all three graphs and a separate staged update of the 279-event historical feed at 390 and 1,344 pixels. The hosted site is unchanged.

The first development attempt hit the existing 32,768-character source bound before a model request. The combined library left only 17 characters. Moving reusable functions to the preloaded [history library](../experiments/world-search/observatory/history.lain) left 2,206 for the author. The example uses 966. Longer strategies can still exceed the bound. A scan cannot recover a row that was never observed. The existing limit of 32 stored history entries still applies. Support persists within a plan. Replacing it starts from the new author's seed.

The first browser check found a missing link when renewal led to the same decision. Both labels now appear. Reusing the stale staging directory was rejected, so a separate directory held the revised page. A second check expected a different caption for the backjump. An intermediate staged browser process exited 143 after printing its checks. The final phone layout uses wider task nodes. Its full browser check exited successfully.

Workspace base `55e2c88` with local changes, clean embedded runtime `9f8516b`, no kernel changes. Private [source hashes](/home/lain/reports/lain-deepswe-20261225/tracked-goals/sources.sha256), [receipts](/home/lain/reports/lain-deepswe-20261225/tracked-goals/receipts.sha256), [results](/home/lain/reports/lain-deepswe-20261225/tracked-goals/results.json) and [offline verifier](/home/lain/reports/lain-deepswe-20261225/tracked-goals/check.sh) preserve the earlier evidence. The verifier regenerates the Python audits and checks recorded JVM and browser evidence.
