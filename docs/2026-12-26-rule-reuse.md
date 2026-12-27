# Reuse of learned Lain rules under changing constraints

The [later layout example](2026-12-26-expansion.md) combines source retention across decisions with reuse of solutions and contradictions inside a single experiment.

The [later replay capture](2026-12-26-rule-view.md) adds an optional private HTML export and an [updated receipt check](/home/lain/reports/lain-deepswe-20261225/rule-view/check.sh) that includes the original sources and timings below.

December 26, 2026. **Keeping two ordering rules reduced the cost of a scripted eight-decision schedule.** Each version produced the same seven grants and one idle decision. The second comparison reversed execution order. These are local planning costs on one synthetic problem. No provider, repository task or grade was involved.

[First pair](/home/lain/reports/lain-deepswe-20261225/rule-reuse/pair.log) · [Reverse order](/home/lain/reports/lain-deepswe-20261225/rule-reuse/reverse.log) · [Timing breakdown](/home/lain/reports/lain-deepswe-20261225/rule-reuse/results.json) · [Verification](/home/lain/reports/lain-deepswe-20261225/rule-reuse/verified.txt)

## What the author chooses

A [previous example](2026-12-26-late-binding.md) reconstructed the original comparison when the evaluator changed. The new [study networks](../experiments/world-search/observatory/study.lain) let an author give an executable strategy a name, retain its source in a child Situation and call it with fresh inputs.

| Port | Meaning |
|---|---|
| `support(board)` | A key identifying all assumptions of the learned rule. Change it when the contract, objective or relevant evidence changes. |
| `learn(branch, key)` | Test alternatives and return a Situation with an explicit `define-action` for the key. |
| `study:remember learn` | On a hit, keep the current branch including subsequent revisions. On a miss, call the learner. A same-named library binding is insufficient. |
| `policy(branch, key, board)` | Use the selected network with the latest resources to propose an offer. |
| `save?(rows, board)` | Choose when to checkpoint the opening rule. A new source world also requests a checkpoint. |

The [example](../experiments/world-search/observatory/fixtures/meeting_rules.lain) uses the ordinary optional search scope. Its final declarations are sufficient to connect the author-defined networks to the allocation protocol.

```clojure
(define follow (study:follow support (study:remember learn) assign))
(define plan (follow strategy:observations strategy:prior 47 (network [rows b] true)))
(define retain-strategy (data:get plan :branch))
```

The example picks 47 as a local continuation label and saves at its first wake. A checkpoint keeps the statement of the problem, the current observation base and the retained source actions through the [existing restart protocol](../experiments/world-search/observatory/allocation_runtime.clj). Only admission changes the stored author state. Local world identifiers distinguish a changed branch during one wake. They are never persisted or compared across evaluators. Switching between two already known rules leaves the continuation live.

The experiment compares hour-first and room-first on two hours and two rooms. The script admits a preferred order only after both searches complete with the same nonempty answer set. It minimizes assignments. The key is `hour-v1` for a fixed hour and `room-v1` for a fixed room. Other constraints or costs require other keys. The first role changes with the ordering. Names and availability belong to the current board. The rule contains neither role names nor cached grades.

## Matched comparison

The [control](../experiments/world-search/observatory/check_rules.clj) replaces `(study:remember learn)` with `learn` in the same source. The control still retains both definitions, checks the candidate and avoids appending an identical definition. Both arms share the same Lain dispatch, two slots, eight credits, schedule port, local callbacks and isolated evaluator replacement after four uses. Each submits eight offers. Each callback simply returns its assigned role.

| Execution order | Repeat, wall | Reuse, wall | Wall saved | Repeat, evaluator | Reuse, evaluator |
|---|---:|---:|---:|---:|---:|
| Reuse first | 148.037 s | 47.031 s | 68.2% | 138.815 s | 36.563 s |
| Repeat first | 151.063 s | 47.181 s | 68.8% | 140.710 s | 37.930 s |

Elapsed time starts before the local pool, journal and runtime are created. It includes isolated JVM launch, planning, study, checkpointing, lease admission, local callbacks, receipt handling and shutdown. Common outer JVM startup, shared query preparation and post-run ledger replay are excluded. Evaluator phases cover world setup, bindings, source and reply processing. Their nested timing fields are not added twice.

| Decision | Context | Expected grant |
|---|---|---|
| 1 | Learn the room rule | venue |
| 2 | Save the opening decision | venue |
| 3 | Reconstruct with a different roster | hall |
| 4 | Learn the hour rule | clock |
| 5 | Replace the evaluator and use the original roster | calendar |
| 6 | Return to the room rule | venue |
| 7 | The preferred hour specialist is unavailable | none |
| 8 | Return to the room rule on the new roster | hall |

**Most of the difference was on the four known-rule decisions.** Decisions 3, 5, 6 and 8 took 96.966 s with repeated search and 13.820 s with reuse in the first pair. In reverse order they took 98.477 s and 13.974 s. The corresponding savings were 83.146 and 84.503 seconds. On decision 3 the worker changed from venue to hall, even though the retained room rule stayed the same.

The full wall differences were 101.006 and 103.882 seconds. Decision 4, where both versions needed a new rule, was also 18.051 and 17.661 seconds faster in the reuse arms. The difference was concentrated in callback extension. The timing does not explain why. It cannot all be credited to skipping work on known keys. The first decision was 1.098 s slower with reuse in the first pair and 0.826 s faster with reuse in the reverse pair.

Each arm retained just two source definitions, checkpointed on decisions 2 and 4, and finished with one credit left. All offers, observations, source actions, checkpoint labels and worker assignments matched. The test replayed all 24 lease events in each arm and compared both sequences after removing elapsed time.

The [negative control](/home/lain/reports/lain-deepswe-20261225/rule-reuse/laws.log) gives the memoizer a learner that would define an existing name twice. The learner is skipped on hits. Rewriting the stored network changes its output. Applying it to a new argument changes the output again. An unknown version reaches the failing learner as expected. The [earlier specialist checks](/home/lain/reports/lain-deepswe-20261225/rule-reuse/regression.log) passed with the extended library, as did [46 focused tests](/home/lain/reports/lain-deepswe-20261225/rule-reuse/suite.log).

## Limits and history

- An [early version](/home/lain/reports/lain-deepswe-20261225/rule-reuse/probe.log) forced a restart on every support change, including known keys. A [comparison using recursive action histories](/home/lain/reports/lain-deepswe-20261225/rule-reuse/probe2.log) stalled on the first new constraint. [Local lineage comparison](/home/lain/reports/lain-deepswe-20261225/rule-reuse/probe3.log) preserved the warm continuation after either rule was available.
- The author owns the key contract and can choose another policy entirely. The runtime does not infer missing dependencies, certify a strategy, share results across solves or remove outdated rules. Source retention remains bounded to 16 actions and fewer than 24,000 printed characters per retained path. A rule is advice. It cannot grant a lease or verify an objective.
- The same workload ran twice, with overlapping offline checks on the host. This is a mechanism check. It cannot establish a typical latency, reliability or a model-driven speed advantage over Heuristic. No change was made to the benchmark prompt, provider, kernel or sampling. The [SCC interruption](2026-12-26-pilot.md#scc-interrupted-by-request) stands.

Worktree base `55e2c88`, embedded runtime `9f8516b`. [Source pins](/home/lain/reports/lain-deepswe-20261225/rule-reuse/sources.sha256) · [Receipt audit](/home/lain/reports/lain-deepswe-20261225/rule-reuse/check.sh) · [Repeat offline](/home/lain/reports/lain-deepswe-20261225/rule-reuse/offline.sh). The first run used the same measurement code as the final check. The second also ran the negative control before measuring and reversed the order.
