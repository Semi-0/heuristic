# Learning a worker assignment from evidence

The current [open endpoint](2026-12-26-direct-work.md) lets the author choose commands or Lain source. The experiments below test specific available strategies. None is required by the opening contract.

[Follow-up with an incremental plan](2026-12-26-incremental.md) tests a shorter author contract, later worker revisions and a race without a barrier. The original Flash outcome below stands.

## Guided author choice

December 26, 02:19:41 CET. One [metered Flash author](../experiments/world-search/observatory/deepswe/author_choice.py) started on a synthetic repository problem under watchdog `lain-test-6a4fb73ec9ee4dde830895b859413c8d.service`. [Predeclared criteria](/home/lain/reports/lain-deepswe-20261225/author-choice/protocol.md) · [Source pins](/home/lain/reports/lain-deepswe-20261225/author-choice/admission.sha256) · [Private journal](/home/lain/reports/lain-deepswe-20261225/author-choice/local/ddb/events.jsonl) · [Wake registration](/home/lain/reports/lain-deepswe-20261225/author-choice/wake.json)

**Ended at 02:26:36 CET without a program.** The watchdog receipt `6a4fb73ec9ee4dde830895b859413c8d` (receipt expired) records exit 1, finished, no interruption or signals. The [launcher](/home/lain/reports/lain-deepswe-20261225/author-choice/launch.log) exits unsuccessfully when it has no complete source. No retry, solver request, benchmark, shell tool or grade.

The [installed prompt](../experiments/world-search/observatory/deepswe/experiment_prompt.txt) offered a direct allocation and showed how to compare two routes. Flash could choose how many workers to use. The problem identified two possible holders of an input, `tool` and `late`, among four available workers. The board represented 24 turns including planning. Only the architect had a real model call. The planned test required the same unedited policy to work as the input moved between repositories. It would have measured guided use, with scripted workers.

Heuristic 55e2c88 with the source pins above, Lain 9f8516b, qwen3.8-flash-next, temperature 1, thinking on, xhigh, 12,288 output, 131,072 context and aggregate token budget, four slots, one call, 7,200 s deadline. The [auditor](../experiments/world-search/observatory/deepswe/audit_choice.py) reconciled the request and response, journal, planner lease, provider stream, token balance and supply database. [Measured result](/home/lain/reports/lain-deepswe-20261225/author-choice/audit.json) · [Final balance](/home/lain/reports/lain-deepswe-20261225/author-choice/local/ddb/balance.json)

| Observation | Measurement |
| --- | ---: |
| Planner grant from journal start | 15.700 s |
| Provider reservation through settlement | 398.555 s |
| Other elapsed time, including setup and close | 16.647 s |
| Full measured wall | 415.202 s |
| Watchdog service runtime | 415.355 s |
| Prompt / completion / total tokens | 1,318 / 12,288 / 13,606 |
| Visible characters / solver grants | 0 / 0 |

The provider attributed every completion token to reasoning and ended with `length`. Finished requests increased from 141 to 142. Zero requests remained active or unresolved, with zero held tokens. There was no eligible source for the [isolated replay](../experiments/world-search/observatory/deepswe/choice_control.py). This observation cannot distinguish preference for a direct plan from preference for an experiment. The [earlier SCC author](2026-12-26-pilot.md#author-and-worker-clocks) hit the same limit while an already active worker continued. The present diagnostic requires the author to answer before any worker starts.

A separate [scripted smoke test](/home/lain/reports/lain-deepswe-20261225/author-choice/reference.log) used the prompt example with the role names changed to tool and late. It granted both probes, retained tool and granted tool again for submission. A clean checkout verified 42 in 34.576 s including setup and cleanup. Those five scripted turns carry no Flash result. No corresponding live strategy comparison or speed estimate exists.

The [offline checker](/home/lain/reports/lain-deepswe-20261225/author-choice/check.sh) verified that the incomplete response was blocked before evaluator creation. Six mutations to disposable copies were [rejected](/home/lain/reports/lain-deepswe-20261225/author-choice/check.log), covering a forged program, changed reply, lease, charge, extra provider activity and altered completion flag. The [earlier Flash session](2026-12-25-flash-session.md#what-the-author-did) also recorded failed authors alongside solver progress. Solver success alone cannot establish that the agent selected the orchestration.

## Scripted controls

December 26, 02:14 CET. **Switching the location of one input switched the retained route.** Both offline controls used identical scripted replies. After a public check failed and DDB rejected a duplicate, a second comparison switched to a reviewer. Each later revision recovered the chosen network from its Situation. No live model made these choices.

[Private replay at the first comparison](/home/lain/reports/lain-deepswe-20261225/loop/replay.html#event-14) · [Recovery](/home/lain/reports/lain-deepswe-20261225/loop/replay.html#event-26) · [Desktop](/home/lain/reports/lain-deepswe-20261225/loop/14-1344.png) · [Phone](/home/lain/reports/lain-deepswe-20261225/loop/26-390.png) · [Audit](/home/lain/reports/lain-deepswe-20261225/loop/audit.json)

## Who decides

The [experiment portfolio](../experiments/world-search/observatory/portfolios/experiment.toml) uses the normal DDB endpoint. The [first order](../experiments/world-search/observatory/deepswe/dialogue_initial.lain) invites the architect. A valid policy is required before any solver starts. The [prompt](../experiments/world-search/observatory/deepswe/experiment_prompt.txt) describes a short direct policy, optional comparisons, worker revisions and a runnable example. The example deliberately teaches a comparison. Observing adoption with this prompt would show use with guidance. To test spontaneous discovery, control for the example and instructions separately.

The agent controls the number of workers, the alternatives, the scoring rule, when to compare them and when to retain a winner. [The Lain assembly](../experiments/world-search/observatory/deepswe/experiment.lain) requests the observation window from the workspace. The [effect boundary](../experiments/world-search/observatory/effect_port.py) records at most eight public observations with increasing IDs and elapsed milliseconds. The [dialogue port](../experiments/world-search/observatory/dialogue.py) contributes a trial exit code only for commands shared with the whole multi-worker roster. Private stdout, stderr, commands and patch digests stay out of this window. The board also includes the previous accepted order cost. Recipients see the latest comparisons, retained action kinds and names, the current order cost and their allocation. Observation metadata alone grants no lease and proves no goal.

## A small language of selectors

A selector maps a scalar sample and a live board to either a role proposal with a source Situation and trial orders, or no result. Combinations are selectors too, following the closure property of Abelson and Sussman, *Structure and Interpretation of Computer Programs* §2.2.4. [Source](../experiments/world-search/observatory/experiment.lain) · [Trial and comparison machinery](../experiments/world-search/observatory/orders.lain) · [Instrumented child Situations](../experiments/world-search/observatory/strategies.lain)

| Operation | Contract |
| --- | --- |
| `experiment:route branch label` | Read a named instrumented network in a disposable descendant. Keep the unbound source branch. |
| `experiment:prefer score rows a b` | Sample both selectors on the same board. A strictly higher score wins. Ties keep the left selector. |
| `experiment:grant choice b` | Intersect its order with current eligibility and preserve outstanding workers. The ledger validates the offer. |
| `experiment:adopt choice b next` | Propose a plan, trial orders, retained source and a continuation constructed from the winning Situation. |
| `experiment:use branch label sample` | Turn a retained rule into a policy of the current board. Resample before proposing any grant. |

The earlier [fixed agenda](2026-12-26-agenda.md) used `(agenda:fixed tasks reports)`. A later author can instead use the selected policy without repeating a worker name.

```clojure
(define choose (experiment:use strategy:prior "route" (network [b] (data:get b :refutations))))
(define accepted (choose strategy:observations))
(define wake-on (data:vector))
(define on-wake (portfolio:repeat choose))
```

[Continuation capture](../experiments/world-search/observatory/worker.clj) keeps the live network in isolation. [The allocator](../experiments/world-search/observatory/allocation_runtime.clj) accepts retention only with a valid current decision. A new author receives the portable source actions through `strategy:prior`. A process replacement reconstructs the original computation from source and recorded inputs.

## What happened

1. The [opening program](../experiments/world-search/observatory/deepswe/experiment_open.lain) started two probes, an independent measurement and a pending derivation. It forked two sibling routing networks. One probe found the value and the other obtained an exit of 1. The same three public results were available for each decision. Both trials were scored on that invocation's observations. The location changed between repositories. Neither program received the expected winner.
2. The [repair program](../experiments/world-search/observatory/deepswe/experiment_repair.lain) issued the next request through the retained route. A scripted worker committed 41. The [DDB runner](../experiments/world-search/observatory/portfolio_runner.lain) learned the candidate digest from one supporting assumption, backjumped and skipped rechecking the same digest. The measurement of 7 remained available.
3. The next comparison scored an alternative reviewer above the worker that repeated the patch. This is a soft preference designed by the script. The contradiction applied to the exact candidate. The branch winning this second comparison contained one load and one rewrite. The [next revision](../experiments/world-search/observatory/deepswe/experiment_reuse.lain) recovered the reviewer without naming any worker.
4. The reviewer submitted 42. A fresh repository check agreed. The three-premise proof withdrew the remaining request, its late reply was discarded and all four slots became idle.

### Cumulative seconds from local setup

| Event | Right input first | Left input second |
| --- | ---: | ---: |
| First planner grant | 13.388 | 12.805 |
| Four workers | 15.513 | 14.824 |
| First comparison | 20.365 | 19.355 |
| First revision using winner | 22.266 | 21.148 |
| Backjump | 26.118 | 24.668 |
| Duplicate pruned | 28.312 | 26.668 |
| Revised route selected | 36.674 | 34.450 |
| Later revision using reviewer | 38.825 | 36.436 |
| Verified proof | 44.300 | 41.333 |
| Late reply retired | 44.383 | 41.408 |
| Fresh check and cleanup | 44.487 | 41.522 |

Each trial used 12 scripted requests, five commands and three accepted programs. Orders took 16.803 and 16.012 s in total, included in wall. The two comparisons took 1.529 and 8.106 s on the right, 1.480 and 7.559 s on the left. The second comparison included evaluator replacement. Solver request intervals overlapped for 4.216 and 3.804 s, including a deliberately parked peer. The [fixture](../experiments/world-search/observatory/deepswe/experiment_control.py) controls the replies, shell operations and answer, with local Git and simulated character counts. It exercises adaptation and delivery, not model reasoning. There is no matched no-experiment control here. These times cannot establish a speed advantage, quality gain or reliability rate.

## Verification

- [Read-only audit](../experiments/world-search/observatory/deepswe/audit_experiment.py) verified 203 events in each trial, direct evidence delivery, ordered trial results, retained actions, exact recovery, no repeated check and retirement. The first audit expected a single-line rewrite. The World API puts a newline before the closing parenthesis. The corrected assertion matches the exact source. [Six mutations](/home/lain/reports/lain-deepswe-20261225/loop/rejections.log) each failed.
- [Forced reconstruction](../experiments/world-search/observatory/deepswe/check_experiment.clj) re-evaluated all 22 orders from recorded inputs, using a fresh worker on each comparison by reducing the replay pool limit to four. Both 36-entry ledgers and all proposed grants, retained actions and trials matched. The [log](/home/lain/reports/lain-deepswe-20261225/loop/cold.log) also covers the literal example in the planner prompt and a later callback closing over the winning branch.
- [Focused suite](/home/lain/reports/lain-deepswe-20261225/loop/suite.log) passed 94 tests including [scope, bounds and rejected proposals](../experiments/world-search/observatory/deepswe/test_experiment.py). The first attempt failed under [socket restrictions](/home/lain/reports/lain-deepswe-20261225/loop/suite-sandbox.log). The successful run used local mock servers.
- The [fixture exporter](../experiments/world-search/observatory/deepswe/experiment_replay.clj) attaches the known source to a copy of the validated ledger. The [existing inspector](../experiments/world-search/observatory/web/app.js) links revisions to their previous choice. The ordinary public trace stays redacted. [Firefox](/home/lain/reports/lain-deepswe-20261225/loop/browser.log) checked decisions, code, prior links, evidence, proof and timing at 1344 and 390 pixels. The local export includes full wall clocks in the final menu entry. The allocation clock starts at ledger opening.

Heuristic 55e2c88 with [local pins](/home/lain/reports/lain-deepswe-20261225/loop/sources.sha256), Lain 9f8516b, zero kernel changes. Local controls allowed 24 scripted requests and four slots. [Twenty offline bindings](/home/lain/reports/lain-deepswe-20261225/loop/bindings.json) preserved task identity and [live settings](/home/lain/reports/lain-deepswe-20261225/loop/settings.json) apart from the assembly, library and prompt. The dormant profile uses qwen3.8-flash-next, temperature 1, thinking on, xhigh, 12,288 completion, 131,072 context, 512 calls, 67,108,864 aggregate tokens and four slots. No benchmark was launched. SCC remains interrupted.

[Audit saved data](/home/lain/reports/lain-deepswe-20261225/loop/check.sh) · [Reproduce in a temporary directory](/home/lain/reports/lain-deepswe-20261225/loop/controls.sh)
