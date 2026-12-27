# Automatic reviews during direct work

December 27, 2026. **Flash recovered four of five failed starts in the [live planner check](#live-planner-check).** The review reached Flash without a worker message. The fifth review exhausted its output allowance. In a separate silent-worker check a scripted architect reassigned work before the original worker returned. The [SCC timeout](2026-12-27-scc-pair.md) remains ungraded. Autolith has not run.

[Private replay](/home/lain/reports/lain-deepswe-20261225/checkpoint-20261227/replay.html) · [Measured outcomes](/home/lain/reports/lain-deepswe-20261225/checkpoint-20261227/checks.jsonl) · [SCC proposal checks](/home/lain/reports/lain-deepswe-20261225/checkpoint-20261227/board1.log) · [Candidate catalog](/home/lain/reports/lain-deepswe-20261225/checkpoint-20261227/catalog.json)

## What changes on the recorded SCC problem

The earlier [direct policy](../experiments/world-search/observatory/deepswe/responsive_initial.lain) waited for an explicit review signal. The [new policy](../experiments/world-search/observatory/checkpoint.lain) can use an invalid action, a cut reply, a rejected plan, a refutation, a pruned candidate or an explicit review signal. An elapsed-time alarm works even if nobody reports progress.

The [isolated check](../experiments/world-search/observatory/deepswe/check_checkpoint.clj) loaded the actual opening and first follow-up observations. At 923.958 s, Lain set the first review for 1,223.958 s. A quiet follow-up at 933.948 s retained that deadline. At **1,039.505 s** the first recorded invalid action caused a joint proposal for Tool and the architect. The historical run issued only Tool on that board. These are replayed proposals. No grant was issued and no Flash decision can be inferred.

## Policy and interface

The decision type is `(rows, board) -> {plan, wake, then}`. A continuation can return another such continuation. A trigger has type `(fresh rows, board) -> boolean`, and the dispatcher takes a board and the number of credits to reserve. As in the parameterized split in SICP §2.2.4, the fixed wiring accepts interchangeable operations. The board remains a Lain input through each continuation.

The [installation](../experiments/world-search/observatory/portfolios/checkpoint.toml) uses the same [OpenSession program](../experiments/world-search/observatory/deepswe/open.lain), library, task API and grant ledger as `responsive`. Select `client("ddb", assembly="checkpoint")` for the new entry. Only the initial strategy and [planner instructions](../experiments/world-search/observatory/checkpoint.txt) change. The agent chooses its team, can supply Lain at the start and can replace the policy later. A replacement chooses its own review rules.

```clojure
(define plan
  (checkpoint:plan checkpoint:open checkpoint:dispatch checkpoint:trigger 300000 300000))
```

- A direct start begins the review clock on the first worker allocation after an opening tool returns. The planner and first tool are outside that interval. Both still count against total wall time. Every ordinary resample keeps the absolute due time.
- New failures or elapsed time reserve one available credit for review. Remaining eligible workers proceed. A one-slot team lends its slot to the reviewer. With every slot busy the next receipt must release capacity. The policy leaves the last call or grant for work, skips new reviews in the final 30 s and arms a timer only if it can fit before that reserve.
- A review gets up to five minutes within the enclosing budget. Expiry withdraws just the reviewer. A withdrawal cannot free a provider reservation by itself. A yielded review starts another interval. The invitation board becomes the next replay base via `plan:restart`. Earlier events cannot reissue the same review. A new review signal remains eligible.
- Recipients see clocks, public event types, sources, budgets, policy and any addressed notes. A private rejection tells the planner that the action failed. Its JSON and shell contents stay private. A review does not itself constitute DDB refutation or verification. The existing proposal and proof checks still apply.

## Executed controls

[Fixture driver](../experiments/world-search/observatory/deepswe/checkpoint_control.py) · [Independent journal and lease checks](../experiments/world-search/observatory/deepswe/audit_checkpoint.py)

| Scripted case | Slots | Calls | Reviews | Proof, s | Wall, s |
| --- | ---: | ---: | ---: | ---: | ---: |
| [Direct success](/home/lain/reports/lain-deepswe-20261225/checkpoint-20261227/direct.log) | 4 | 2 | 0 | 27.589 | 27.687 |
| [Duplicate action field](/home/lain/reports/lain-deepswe-20261225/checkpoint-20261227/reject.log) | 4 | 5 | 1 | 38.268 | 38.365 |
| [Yield, then new request](/home/lain/reports/lain-deepswe-20261225/checkpoint-20261227/repeat.log) | 1 | 7 | 2 | 44.719 | 44.820 |
| [Silent worker](/home/lain/reports/lain-deepswe-20261225/checkpoint-20261227/clock.log) | 4 | 4 | 1 | 330.419 | 330.612 |

The duplicate-field command never ran. The reviewer received its public diagnostic 2.124 s after rejection in the concurrent case and 1.894 s later with one slot. Only the second single-slot invitation included the worker's addressed note. The silent-worker case used the full 300 s interval. The timer fired 77 ms after the due time, the next board was sampled 250 ms after it and the architect request began 2.103 s after it. The replacement worker started at 326.589 s and proved the product at 330.419 s. The first request retired at 330.503 s.

The fixtures ran against temporary Git copies with fixed tools and replies. Each allowed 24 calls, context 131,072, output 12,288 and total 3,145,728 tokens. The time limit was 120 s for the first three and 450 s for the timer. No sampling or provider costs were involved. All four proofs covered product 42 with three supports and the same patch. The early [development trace](/home/lain/reports/lain-deepswe-20261225/checkpoint-20261227/first.log) predates the bounded restart and is excluded. The [browser check](/home/lain/reports/lain-deepswe-20261225/checkpoint-20261227/browser.log) covers all four replays at widths 1,344 and 390. A test previously assumed every invitation received a peer note. The [updated check](../experiments/world-search/observatory/deepswe/journal_replay.cjs) verifies actual evidence links on every review and still passes the [earlier controls](/home/lain/reports/lain-deepswe-20261225/checkpoint-20261227/browser-previous.log).

The catalog retains all ten task pairs, order, library and budgets from the SCC comparison. Proposed DeepSWE settings remain qwen3.8-flash-next, thinking enabled, xhigh, temperature 1, four slots, 512 calls, 131,072 context, 32,768 output and 67,108,864 aggregate tokens. [14 assembly and caller checks](/home/lain/reports/lain-deepswe-20261225/checkpoint-20261227/assembly.log) passed. Workspace base `55e2c88` plus [local edits](/home/lain/reports/lain-deepswe-20261225/checkpoint-20261227/sources.sha256), clean runtime `9f8516b`. Zero kernel changes. The five local repairs below use a separate budget. DeepSWE performance remains unmeasured.

## Live planner check

**Four verified recoveries with automatic review, zero with voluntary review.** [Private paired replay](/home/lain/reports/lain-deepswe-20261225/checkpoint-20261227/flash-replay.html) · [Measured times and grants](/home/lain/reports/lain-deepswe-20261225/checkpoint-20261227/flash-audit.json) · [Independent audit](../experiments/world-search/observatory/deepswe/audit_checkpoint_flash.py) · [Terminal](/home/lain/reports/lain-deepswe-20261225/checkpoint-20261227/flash/terminal.json).

December 27, 10:16 CET. [Local check](../experiments/world-search/observatory/deepswe/checkpoint_flash.py) started under [watchdog c735b1b940cb410f887df5d6e8582231](/home/lain/reports/lain-deepswe-20261225/checkpoint-20261227/flash-watchdog.log). The [scripted preflight](/home/lain/reports/lain-deepswe-20261225/checkpoint-20261227/control.log) stopped unverified under responsive and passed after a two-worker revision under checkpoint.

The five existing repair fixtures each start with one worker and one wrong candidate. The worker submits the candidate, then leaves without sending a note. Both policies receive the same goal, test examples and worker choices. Order alternates by case. Only the first planner consultation can reach Flash. Later invitations yield. Workers use a fixed lookup table of edits in isolated Git repositories. The initial candidate must fail, the planner must receive the refutation to act on it, and any claimed recovery must reach a fresh, clean application and proof. A failed control has no time to solution. The design measures whether automatic feedback can recover a stranded team. It cannot measure a matched speedup or how often a real team gets stranded.

The [source pins](/home/lain/reports/lain-deepswe-20261225/checkpoint-20261227/flash-inputs.sha256) supplement the frozen SCC manifest. Each session has a 7,200 s outer budget, four slots, nine grants, 1,179,648 tokens, 131,072 context and a 12,288 output limit. The review deadline is five minutes. The provider is local qwen3.8-flash-next with thinking enabled, xhigh and temperature 1.

All times below are seconds. Delivery and the next grant start at the first backjump. Delivery ends when the planner context is ready. The grant column ends at the first replacement worker request. Flash time spans provider reservation through settlement. Proof starts at session entry. Wall time includes opening, policy decisions, model and worker time, verification where applicable and cleanup. The timings overlap.

| Repair | Voluntary wall | Delivery | Flash | Next grant | Replacement | Proof | Automatic wall |
| --- | ---: | ---: | ---: | ---: | --- | ---: | ---: |
| Page count | 28.15 | 2.72 | 382.43 | — | None | — | 414.98 |
| Normalize a label | 28.82 | 2.82 | 183.16 | 188.25 | Tool | 218.78 | 218.90 |
| Handle negative counts | 28.22 | 2.80 | 148.65 | 153.69 | Late | 183.98 | 184.09 |
| Keep a suffix | 28.46 | 2.71 | 161.66 | 166.62 | Late | 196.11 | 196.22 |
| Convert seconds | 28.39 | 2.82 | 285.80 | 290.86 | Tool | 320.32 | 320.44 |

The auditor matched the initial patch digests, failed checks and single-support backjumps in every pair. Each automatic review shared the original planner identity. The transmitted request included the specific rejected candidate, regression failure, clock, active Lain policy, planner reference, goal and examples. Private shell output stayed with the worker. The original worker received a repair grant alongside the planner and left. All four usable replies defined a Lain `plan:attempt` of width one. On negative counts the plan listed two additional alternates. The first replacement passed in each case. Each promoted patch matched the expected bytes and passed a fresh application with three proof premises. No rejected candidate was checked twice. No two replacements ran concurrently.

**Time cost.** Mean feedback delivery was 2.77 s. The four adopted reviews took a mean 199.85 s from backjump to replacement request. Mean time to proof on those four was 229.80 s. Across all five the mean wall time was 266.93 s, median 218.90 s. Flash occupied 1,161.71 of 1,334.63 combined seconds (87.0%). Lain order evaluation totaled 55.28 s and partly overlapped inference. The five provider requests used 14,475 input and 37,612 output tokens, including 37,490 reasoning tokens. The control averaged 28.41 s to stop without a solution. There are zero matched successes and no speed ratio.

**Page count.** The review was due at 326.186 s. Lain withdrew it at 327.743 s. Its lease retired at 411.328 s, another 83.584 s later. All 12,288 output tokens went to reasoning. There was no action and no remaining worker. This distinguishes a request deadline from a released slot. The result motivates keeping independent work available during a review when the author permits it. The fixtures cannot establish whether a live author would choose that strategy.

**Completion.** The [watchdog receipt](/home/lain/reports/lain-deepswe-20261225/checkpoint-20261227/flash-watchdog.json) recorded exit 0 without interruption at 10:40:47 CET after 24 min 36.903 s. All ten owners detached, five calls settled, and no new balance remained held. Blazux went from [505](/home/lain/reports/lain-deepswe-20261225/checkpoint-20261227/flash/before.json) to [510](/home/lain/reports/lain-deepswe-20261225/checkpoint-20261227/flash/after.json) completed requests and was idle on the original container at 10:41:54 CET. The [private view changes](/home/lain/reports/lain-deepswe-20261225/checkpoint-20261227/view/changes.patch) and [renderer](/home/lain/reports/lain-deepswe-20261225/checkpoint-20261227/view/render_checkpoint_flash.py) use the existing journal graph separately from the frozen site. [Browser checks](/home/lain/reports/lain-deepswe-20261225/checkpoint-20261227/flash-browser.log) covered all ten sessions, evidence navigation, adopted code and pair switching at widths 1,344 and 390. All 731 frozen checksums still matched. The two missing historical SCC receipts remain unresolved. No benchmark, retry or new official grade.

## Operational follow-up

**Scheduler.** A prior notification was queued by the CLI with a warning that its thread already had an active writer. A failed acknowledgment then repeatedly failed session cleanup. The [adapter](../tools/scheduler/reactive_scheduler/adapter.clj) now parks matching ambiguous claims in the blocked queue for reconciliation. The [process test](../tools/scheduler/reactive_scheduler/test_process.py) used a recorder and a separate one-worker queue. It [quarantined the warning and completed the next job exactly once](/home/lain/reports/lain-deepswe-20261225/checkpoint-20261227/queue1/result.json). No real messages were sent. The running service still uses the old adapter. Restarting it would expose 135 pending jobs to delivery, including stale instructions. No live queue records were changed.

**Accounting.** The gateway originally closed the upstream socket at the same instant the solver expired. The [isolated patch](/home/lain/reports/lain-deepswe-20261225/checkpoint-20261227/settlement.patch) gives already admitted requests up to 30 minutes to drain after cutoff. No new request or late model answer is admitted. Outstanding usage stays held until the provider returns valid final usage and a terminator. A truncated stream or a second timeout stays unresolved. Drain time counts toward release. [33 transport, meter and supervision tests](/home/lain/reports/lain-deepswe-20261225/checkpoint-20261227/drain-test3.log) passed on HTTP and Unix fixtures. The earlier attempts hit a sandbox socket restriction and an incorrect test exception type. The patch passes `git apply --check` and remains in the [separate development copy](/home/lain/reports/lain-deepswe-20261225/checkpoint-20261227/drain/experiments/world-search/observatory/) to preserve the frozen handoff. All 731 SCC checksums matched. This cannot recover the two missing historical receipts. No provider reservation was cleared.
