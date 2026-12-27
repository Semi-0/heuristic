# Optional subgoals and worker choice

The [combined replay](2026-12-26-goal-refinement.md) connects the original Django parent and child in one policy and checks the results against their journal.

The [later comparison](2026-12-26-goal-batches.md) measures the same task after changing how Lain resolves reports. Its [audit](/home/lain/reports/lain-deepswe-20261225/goal-batches/check.sh) rechecks this evidence using the archived source.

December 26, 2026. **A plan can supply its own dependencies and separately decide which workers to invite.** The short direct form is still sufficient. Three historical Flash programs gave the same open tasks at every available checkpoint. A separate local fixture carried a graph all the way to a checked submission.

[Private replay](/home/lain/reports/lain-deepswe-20261225/goal-trees/replay.html) · [Desktop](/home/lain/reports/lain-deepswe-20261225/goal-trees/graph-1344.png) · [Phone](/home/lain/reports/lain-deepswe-20261225/goal-trees/graph-390.png) · [Checks](/home/lain/reports/lain-deepswe-20261225/goal-trees/verified.txt)

## Author interface

The [planner brief](../experiments/world-search/observatory/deepswe/open_prompt.txt) asks the author to minimize time to verification under budget. Its choice of team size, tactics, evidence, experiments and revisions stays open. The [reference shared with workers](../experiments/world-search/observatory/deepswe/open.lain) now describes a graph option. Either of these expressions can define the entire plan given the referenced bindings.

```clojure
(define plan (plan:team (data:vector "left")))
```

```clojure
(define plan (plan:goals tasks reports rank))
```

* Build steps directly with [agenda:task, agenda:both and agenda:after](../experiments/world-search/observatory/agenda.lain), or use [goals:from](../experiments/world-search/observatory/history.lain) with a child Situation and a network assigning a worker to each [job](../experiments/world-search/observatory/strategies.lain). The accepted tree stays in Lain until projection. One worker can own several steps.
* [plan:goals](../experiments/world-search/observatory/route.lain) asks `reports(rows, board)` for the currently supported task IDs. Tasks are in dependency order. A report for a blocked task has no effect until its prerequisites have reports. Withdrawing a report can block descendants again. Rows start empty and then expose up to eight recent observations since entry. Remember longer histories explicitly when needed.
* `rank(openSteps, board)` chooses any ordered subset of distinct eligible workers. The optional `goals:in-order` uses first occurrence. The dispatcher preserves work in flight, grants ready names within capacity and can leave slots free. The author can replace the policy or bypass these helpers. This profile has four named worker workspaces.
* [The allocation boundary](../experiments/world-search/observatory/allocation.clj) checks the description separately and strips it before the lease decision. Up to 32 ordered tasks, 512 characters per brief and 8,192 printed characters total are allowed. A [scheduled order](../experiments/world-search/observatory/solve_port.clj) can send the description to the next worker through [experiment.agenda](../experiments/world-search/observatory/effect_port.py). Reports have no proof authority.
* The [observer](../experiments/world-search/observatory/deepswe/observe_pilot.py) sends only local task numbers, worker names from the roster, states and dependency edges. The [viewer](../experiments/world-search/observatory/deepswe/pilot_view.html) follows the latest scheduled order as the cursor moves. A new scheduled order without a graph clears the display. The offline fixture supplies its own fixed names and source. No private Flash source was published.

## Historical source check

The [extractor](/home/lain/reports/lain-deepswe-20261225/goal-trees/extract.py) checked all three task journals in `graph-2rum4eoy`. It matched accepted source byte for byte to the corresponding compressed model response and checked the request ID, author, stop and sampling. The original model was `qwen3.8-flash-next`, temperature 1, thinking enabled, xhigh effort, 12,288 completion tokens. No new model sampled a plan.

| Accepted Flash source | Jobs | Recorded states matched | Observed dependency behavior |
| --- | ---: | ---: | --- |
| Django root | 4 | 5/5 | Map first. Probe and draft open together. Patch waits for both. |
| Django probe split | 3 | 4/4 | Three independent checks open initially, then each receipt removes one. |
| SymPy root | 5 | 1/1 | Three available initially. No later child receipt in this journal. |

Sphinx had no accepted plan. The nested and parent programs were replayed separately. The [isolated check](/home/lain/reports/lain-deepswe-20261225/goal-trees/rebuild.clj) forks the exact source, uses a controlled responsibility-to-worker assignment and supplies each recorded receipt prefix as reported IDs. It compares all four original fields on every leaf and pending ID sets independent of order. These are scheduling proposals on fresh ready rosters. No historical command ran, and no new scores, autonomous use or speed comparison follow from this check.

Five additional controlled changes passed. Withdrawing the Django map blocked the draft despite its old report. Restoring the map with one slot opened two tasks and invited one worker. The nested three-way split also respected one slot. Reporting only SymPy source evidence opened drafting while two unrelated checks remained open. With four slots, another ranker chose just the last of three eligible workers.

The initial scalar measurement failed on a compound value. Observing the child’s accepted cell preserved the tree. The first custom preference test also called the two-argument ranker with one argument. The corrected test passed all 15 cases. Both failures are retained in the private logs.

## Independent endpoint control

The [scripted product fixture](../experiments/world-search/observatory/deepswe/goal_tree_control.py) ran the open endpoint, isolated Lain, disposable Git checkouts and fixed local tools. It used the fixture’s character counter, 24 request limit, four slots and 24 × 131,072 nominal token allowance. There was no provider usage, independent benchmark grader or sampling. This is a functional control.

| Event | Seconds since start |
| --- | ---: |
| Architect request | 13.571 |
| First two workers requested | 17.054 and 17.505 |
| Unit and value reported | 21.000 and 25.807 |
| Product worker requested | 27.840 |
| Candidate checked | 31.730 |
| Verified with three premises | 33.351 |
| Fixture wall including planning and cleanup | 33.444 |

Seven scripted requests included planning. The two measurement workers received the same initial grant with two slots idle. All six worker packets agreed with the respective scheduled graph. Seven order evaluations took **13.508 s** in total, included in wall time. This sum is not an estimate of incremental graph cost. The product was 42 after reapplying the promoted patch to a clean checkout. All four leases settled. The tools use fixed local results and the scripted replies do not establish that a model read the feedback or inferred the product.

## Verification and limits

The workspace was based on `55e2c88` with local changes, runtime `9f8516b`, no kernel edits. The [source pins](/home/lain/reports/lain-deepswe-20261225/goal-trees/sources.sha256), [archive pins](/home/lain/reports/lain-deepswe-20261225/goal-trees/archive.sha256) and [read-only audit](/home/lain/reports/lain-deepswe-20261225/goal-trees/check.sh) cover the inputs, prior evidence chain and saved results. The historical hashes identify the local inputs. The audit checks saved evaluator results without rerunning the evaluator.

* Re-evaluated all seven recorded product orders including task descriptions, then 21 decisions from four earlier [selection controls](2026-12-26-select.md), including direct work. Forced evaluator replacement after four uses matched the recorded offers. The final boundary checks include ordered dependency validation.
* Passed 56 focused Python tests and 28 assertions in three Clojure tests. Firefox at 390 and 1,344 pixels checked replay, task edges, code, progress, backward scrubbing and staged feed updates. The hosted instance was unchanged.
* The first step toward a speed claim is measuring how often an unprompted author chooses these capabilities, how much useful work overlaps and whether total time to verification improves on matched tasks. The interrupted DeepSWE trial stays interrupted. No campaign or diagnostic was restarted.
