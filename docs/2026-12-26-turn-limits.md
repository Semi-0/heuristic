# Per-grant generation limits

[Follow-up with short planner answers](2026-12-26-planner-questions.md) kept the plan in Lain and invited one live decision per session. Nine of ten consultations returned a choice. The remaining call exhausted 2,048 tokens in reasoning.

[Launched](/home/lain/reports/lain-deepswe-20261225/turn-caps/flash.started) on December 26, 2026 at 15:47:10 CET. [Watchdog exit 0](/home/lain/reports/lain-deepswe-20261225/turn-caps/flash.log) at 15:52:37 CET after 327.264 s. The [terminal receipt](/home/lain/reports/lain-deepswe-20261225/turn-caps/flash/terminal.json) records five complete pairs. All ten replies ended at the token ceiling. Neither allowance produced a verified policy.

Can a Lain plan assign different output limits to simultaneous requests? Can Flash write a working scheduling rule under the smaller allowance? The [interrupted review](2026-12-26-planner-review.md) showed why the difference between decision time and provider settlement matters. This experiment targets the provider limit directly.

## What counts

The [diagnostic](../experiments/world-search/observatory/deepswe/turn_caps.py) asks two policy authors for Lain networks that choose a useful review size or leave capacity idle. Each network must respond to the observed setup cost, per-token time, remaining time and free slots. The five pairs differ in the two allowed review sizes. In each pair both authors see the same goal. The smaller generation budget alternates between left and right. Left is dispatched first. Both can run at once.

The first Lain plan selects the two output bounds from the current board. The provider must receive exactly the assigned cap. Each reply must finish, parse and return the correct allowance on all nine isolated observations, including an exact fit, a missed deadline and no spare slot. A partial reply cannot run. A separate verifier computes the largest admissible value. Count all five attempts per allowance. Compare time to a verified rule on matched successes and include setup, model time, checking and cleanup. Time to a cut-off response is not a solution time.

This tests policy generation for a defined scheduling objective. The initial plan, tests and instructions to write Lain are supplied. There are no repository tasks, worker shell commands, official grades, changes to the earlier review or automatic retries.

## Measured result

The [independent audit](../experiments/world-search/observatory/deepswe/audit_caps.py) found 10 calls, 10 length stops and zero visible characters. Flash spent all 10,240 completion tokens reasoning. Neither author produced a candidate in any pair. No candidate entered the nine scheduling checks. With zero matched successes there is no estimate of time saved per verified solution.

| Output allowance | Verified | Cut off | Mean slot time | Mean time to verdict from start | Reasoning tokens in five calls |
|---:|---:|---:|---:|---:|---:|
| 512 | 0/5 | 5/5 | 18.385 s | 33.503 s | 2,560 |
| 1,536 | 0/5 | 5/5 | 50.294 s | 65.210 s | 7,680 |

Each row below represents a single session. The two authors share setup time. Slot times run from reservation through settlement. Outside time counts all seconds without a provider reservation, including opening and cleanup. The clock stops at owner close. Values are rounded individually.

| Pair | Smaller allowance on | 512 slot s | 1,536 slot s | Overlap s | Outside s | Wall s |
|---:|---|---:|---:|---:|---:|---:|
| 1 | Left | 18.176 | 50.525 | 18.074 | 15.176 | 65.803 |
| 2 | Right | 17.431 | 49.773 | 17.431 | 14.864 | 64.637 |
| 3 | Left | 19.339 | 50.010 | 19.238 | 14.686 | 64.797 |
| 4 | Right | 18.353 | 52.214 | 18.353 | 15.576 | 67.789 |
| 5 | Left | 18.626 | 48.948 | 18.502 | 14.973 | 64.045 |

The five owners account for 327.071 s. At least one slot was held for 251.796 s. Both were held for 91.598 s. The remaining 75.275 s includes 73.747 s before first reservation and 1.528 s after final settlement. Measured initial allocation took 12.722 s across the five pairs. Context preparation took 1.820 s, partly concurrent with inference. These are components of wall time. The watchdog adds 0.193 s outside the owners.

[Machine-readable results](/home/lain/reports/lain-deepswe-20261225/turn-caps/audit.json) reconcile each board, allocation, lease, journal, prompt, context reserve, client packet, final provider stream, usage, reported result, terminal and shared supply. No cancellations, refusals or outstanding reservations. [Before](/home/lain/reports/lain-deepswe-20261225/turn-caps/flash/before.json) and [after](/home/lain/reports/lain-deepswe-20261225/turn-caps/flash/after.json) show an idle provider with the finished count rising from 300 to 310. The audit rejected [seven independently modified copies](/home/lain/reports/lain-deepswe-20261225/turn-caps/negative.log), including altered limits, usage and outcomes.

## How to compose the limit

The [Lain combinator](../experiments/world-search/observatory/history.lain) wraps a strategy without changing its input or result type. For example, a plan can take the lower allowance on the current board for the left author.

```clojure
(define team (plan:team (data:vector "left" "right")))
(define low (network [rows board] (data:get board :output-min)))
(define plan (plan:map-offers (generation:for "left" low) team))
```

As in SICP §1.3, the caller supplies the rule as a procedure. As in the painter transformations in §2.2.4, the result can be wrapped again. The closure captures the role and the choice procedure. It reads observations when a grant is offered. A role without a credit does not invoke its rule. A later wrapper can change the same role without replacing another role’s allowance. A rule returning zero would violate a positive minimum. Leave a worker idle by withholding the credit.

The [allocation boundary](../experiments/world-search/observatory/allocation.clj) checks the selected roles and the permitted range. The [session](../experiments/world-search/observatory/solve_port.clj) binds limits to grant identities. The [context reader](../experiments/world-search/observatory/turn.clj), [transport](../experiments/world-search/observatory/swe/bridge.clj), [meter](../experiments/world-search/observatory/meter.py) and [inference boundary](../experiments/world-search/observatory/inference.py) use the selected allowance. Ordinary fixed-budget comparisons retain their exact limit. The [delegated prompt](../experiments/world-search/observatory/deepswe/delegated_prompt.txt) describes the optional choice. The diagnostic supplied the initial plan explicitly.

## Checks and limitations

All 616 launch checksums matched after completion, before follow-up edits. The [scripted control](/home/lain/reports/lain-deepswe-20261225/turn-caps/dry1/result.json) verified the supplied complete network on 9/9 observations and excluded the deliberately truncated one. The [Lain allocation checks](/home/lain/reports/lain-deepswe-20261225/turn-caps/budget2-check.log) exercise overrides, two roles and invalid requests. The [focused Python suite](/home/lain/reports/lain-deepswe-20261225/turn-caps/python3.log) passed 301 tests. An initial [context run](/home/lain/reports/lain-deepswe-20261225/turn-caps/context.log) found that the test session lacked the new grant table. The corrected [context tests](/home/lain/reports/lain-deepswe-20261225/turn-caps/context2.log) passed 23 tests and 327 assertions. Follow-up fixes keep the reader’s comparison bound to its original reserve and apply the reviewer’s own allowance to the separate request. These two paths were exercised by controls. The live authors were independent.

The [private replay](/home/lain/reports/lain-deepswe-20261225/turn-caps/limits.html) opens on the first pair. Select the objective to inspect the supplied plan, then follow each author to its reply and outcome. The [browser checks](/home/lain/reports/lain-deepswe-20261225/turn-caps/browser-limits.log) cover all 29 replay entries at desktop and mobile widths. The export excludes raw replies, prompts, arbitrary proposals and private identifiers.

An output ceiling bounds tokens. It cannot guarantee a wall deadline or a useful checkpoint. The two calls share a server and can affect each other’s rate. The supplied assignment required writing code on the first call, with thinking enabled. There was no live handoff, voluntary revision, task repair or test of selective recovery. This result cannot estimate the benefit of DDB against Heuristic or Autolith. The interrupted review and stopped SCC run remain separate.

The next acceptance test should measure time to the first usable observation and whether the planner can act on it while other work continues. Preserve each worker’s journal, allow it to share a result before finishing and give it enough room to answer. Count empty replies, aborted branches and cleanup. A time-to-solution comparison still requires independent verification on both sides.

## Reproducibility

Workspace base `55e2c88` with local changes, runtime `9f8516b`, no kernel changes. [Source snapshot](/home/lain/reports/lain-deepswe-20261225/turn-caps/flash.tar.gz) and [616 checksums](/home/lain/reports/lain-deepswe-20261225/turn-caps/flash.sha256), manifest SHA-256 `4a7054a07c013b024e7404debb459019df24be1beb79c416a6ccd86b30d8d6c3`. Watchdog `lain-test-19443538ab1741719d8ccc868dfe5379.service`, 6,144 MiB and four CPUs, with a [completion wake](/home/lain/reports/lain-deepswe-20261225/turn-caps/wake.log). Local `qwen3.8-flash-next`, 131,072 context, thinking enabled, xhigh effort, temperature 1.0. Explicit override of the normal 12,288 output limit. Each pair allows two calls, up to four provider slots and 262,144 tokens in total. Generation budgets include reasoning and the final reply together.
