# Planner review during a pending tool

Follow-up on December 26. [Per-grant generation limits](2026-12-26-turn-limits.md) tested separate output bounds on concurrent authors. Both limits reached the provider. All ten replies ended during reasoning. The interrupted review below was left untouched.

December 26, 2026. **Interrupted during the first review arm. Zero of five pairs completed.** The worker obtained an internal proof. The solve failed during cleanup before returning the patch for the independent check. There was no fixed arm, completed pair or speed estimate. No retry.

## What happened

| Seconds | Recorded event |
|---:|---|
| 16.068 | First grant to the scripted author |
| 20.022 | Scripted plan admitted |
| 21.474 | Left launched its command with a 50 s receipt delay |
| 22.860 | Lain granted a 60 s review to the original author |
| 23.167 | Review context included the addressed progress note |
| 23.194 | Local Flash reservation began on the meter clock |
| 71.479 | The original worker received its result |
| 77.614 | Its patch was promoted |
| 79.041 | The three-premise check verified the candidate and withdrew the reviewer |
| 210.032 | Retirement had not arrived by the task deadline. The meter recorded cancellation |
| 607.528 | The provider finished with complete usage and released its reservation |

Flash used 2,305 prompt tokens and 18,809 completion tokens, including 18,779 reasoning tokens. Its response eventually proposed adding right and keeping left. The harness never accepted or applied it. This was the sole provider call. The scripted worker proved the product before the review deadline. Provider settlement came about 528.5 s after that proof. [Service log](/home/lain/reports/lain-deepswe-20261225/review/flash.log) shows exit 1, 10m 7.727s runtime and 963.4 MiB peak memory. [Journal](/home/lain/reports/lain-deepswe-20261225/review/flash/1/review/events.jsonl), [grant history](/home/lain/reports/lain-deepswe-20261225/review/flash/1/review/leases.jsonl), [meter](/home/lain/reports/lain-deepswe-20261225/review/flash/1/review/meter.jsonl), [settled balance](/home/lain/reports/lain-deepswe-20261225/review/flash/1/review/balance.json).

The [allocation runtime](../experiments/world-search/observatory/allocation_runtime.clj) keeps reading remote calls for terminal evidence. Withdrawing the inference at proof time suppresses the obsolete payload. The [adapter](../experiments/world-search/observatory/effect_port.py) waited for an actual retirement until the task deadline. The [meter](../experiments/world-search/observatory/meter.py) continued to account for the provider after the consumer closed. A bounded decision window alone does not bound generation or free a remote slot. The final supply record shows no active or held calls, while the interrupted solver ledger has one undelivered retirement.

[Private replay](/home/lain/reports/lain-deepswe-20261225/review/planner.html) · [Audited interruption](/home/lain/reports/lain-deepswe-20261225/review/audit.json) · [Desktop graph](/home/lain/reports/lain-deepswe-20261225/review/journal-0-1344.png) · [Mobile graph](/home/lain/reports/lain-deepswe-20261225/review/journal-0-390.png)

The [read-only audit](../experiments/world-search/observatory/deepswe/audit_review.py) checks the interrupted journal against the lease ledger, the exact request and response stream, account balances and detached owner. It verified that the note was in the actual prompt and that the patch digest matched the expected product. The remote payload was never applied. The four allocation decisions took 7.374 s in total, including two while a command or review was pending. Their durations are already inside the elapsed times. The meter starts just before the solve journal. The reservation, cancellation and settlement timestamps use its clock, so differences across the two clocks are approximate.

[Launch](/home/lain/reports/lain-deepswe-20261225/review/flash.started) at 15:22:13 CET. The [browser checks](/home/lain/reports/lain-deepswe-20261225/review/browser-planner.log) exercised 24 local replays at widths of 1,344 and 390 pixels. The two parallel branches in this replay show what the reviewer received and what the original worker submitted. Six [damaged copies](/home/lain/reports/lain-deepswe-20261225/review/negative.log) were rejected, including a missing note, a fabricated terminal file and a mismatched account. The original audit reproduced unchanged.

The blocked receipt is a limitation of the experiment. A five-pair mean would be misleading. A future short review needs a generation budget the provider will actually enforce or a supported way to stop upstream generation with a terminal receipt. Preserve the time of internal proof even if resource cleanup fails. Never recycle capacity before confirmation.

## Research question

Can the original planner use partial evidence to change a running plan quickly enough to improve verified wall time? The [earlier partial feedback test](2026-12-26-partial-progress.md) asked separate workers to pick a repair. In this test the author can keep the current plan or write replacement Lain, subject to normal admission and verification.

## Planned comparison

* The [five paired trials](../experiments/world-search/observatory/deepswe/review_live.py) use disposable Git copies, fixed worker actions and an independent clean application check. Every workspace can compute 6 × 7. A successful patch must change only `result.txt` to 42 with a newline and satisfy the three-premise verification. Each pair has identical inputs, scripts, clocks and resource ceilings except for the review trigger. Order alternates, starting with review.
* The left worker sends an addressed note while starting a command. Its receipt is deliberately delayed by 50, 7, 45, 9 or 55 s. A new copy takes 12 s. Both estimates appear in the note. Delays affect when results are visible. No slow build, model-generated worker or real SWE task is involved.
* The fixed plan watches for a different signal. The review plan matches the emitted signal and can spend one spare slot for up to 60 s. Only that [one turn](../experiments/world-search/observatory/deepswe/review_transport.clj) can use real local Flash. The opening policy and worker replies are scripted. This measures the decision after a configured invitation. It cannot establish how often Flash would independently install the invitation.
* Compare elapsed seconds from opening the session through first verified solution, then through release and reapplication. Report failures separately, include cold setup, decisions and pending work, and count model calls separately from scripted grants. A useful revision needs to pass admission and improve paired verified time. A fast worker may finish before a review returns.

## Reproducibility

Workspace base `55e2c88` with local changes, runtime `9f8516b`, no kernel changes. [Private frozen sources](/home/lain/reports/lain-deepswe-20261225/review/flash.tar.gz) and [614 checksums](/home/lain/reports/lain-deepswe-20261225/review/flash.sha256) with manifest SHA-256 `fc5c11caa0995254501ed6bd67712ac273875e9f770ac058ab00b10f465c0dd6`. Local `qwen3.8-flash-next`, 131,072 context, 32,768 output override, thinking enabled, xhigh effort, temperature 1.0, four slots, twelve logical grants and 1,572,864 tokens per arm. The diagnostic allows at most one real completion per pair. Task deadline 210 s. Watchdog `lain-test-5332c3f6a8ff4507a9484a71e5089ee4.service`, 6,144 MiB and four CPUs. [Wake receipt](/home/lain/reports/lain-deepswe-20261225/review/wake.log). No campaign, retry or SCC restart.

## How to compose the return

The [delegated author interface](../experiments/world-search/observatory/deepswe/delegated_prompt.txt) exposes a condition, a budget in milliseconds and a plan. The first grant is unchanged. For example, a plan already selecting the left worker can be wrapped as follows.

```clojure
(define team (plan:team (data:vector "left")))
(define progress (plan:seen (data:record :kind "signal-checkpoint" :source "left")))
(define plan (plan:consult-once progress 15000 team))
```

As in SICP §1.3, the trigger is a caller-supplied procedure. The result remains a plan that other operators can wrap, the closure property illustrated with painters in §2.2.4. The [Lain continuation](../experiments/world-search/observatory/delegation.lain) retains the wrapped plan's next handler and the current deadline. A restart or accepted replacement is a new plan entry. The wrapper grants at most one review per entry. Authors can use the normal offer interface for other arrangements. Ordinary worker credits come first. The lease ledger remains authoritative for actual capacity.

The [Lain runner](../experiments/world-search/observatory/portfolio_runner.lain) routes a later architect response to a separate choice. Only yield and a full revision are allowed. The [codec](../experiments/world-search/observatory/dialogue.py) rejects any other action, including an attempted shell command, and prevents a response based on an older policy version from overriding a newer one. A proposal must pass the same isolated allocation checks as a worker revision. The author sees existing policy, clocks, budget, the visible history index and selected authorized evidence. A review has no workspace or archive paging action. The index alone cannot recover every old record on this turn. A worker can send a note explicitly to the author. A private probe remains inaccessible to other roles.

## Controlled checks

[Recorded clock cases](/home/lain/reports/lain-deepswe-20261225/review/review1-check.log) in [the isolated plan evaluator](../experiments/world-search/observatory/deepswe/check_delegation.clj) show that the earlier of a review deadline and a job deadline wins. With 7 s left for work and 2 s for review, the policy preserved the worker across review expiry with 5 s left. With a single call available the worker kept its credit. The next job received the remembered observation after its predecessor expired.

The [scripted endpoint](../experiments/world-search/observatory/deepswe/review_control.py) exercised [replacement](/home/lain/reports/lain-deepswe-20261225/review/fourth/result.json), [yield](/home/lain/reports/lain-deepswe-20261225/review/yield/result.json), [forbidden action](/home/lain/reports/lain-deepswe-20261225/review/invalid/result.json), [rejected proposal](/home/lain/reports/lain-deepswe-20261225/review/reject/result.json), [timeout](/home/lain/reports/lain-deepswe-20261225/review/expiry/result.json), [no spare slot](/home/lain/reports/lain-deepswe-20261225/review/busy/result.json) and [unmatched signal](/home/lain/reports/lain-deepswe-20261225/review/silent/result.json). All seven verified the expected Git patch. Only replacement admitted a second authored plan. The planner received the addressed note and did not receive the sender's private probe. The last two controls granted no consultation. The expiry case used an intentionally unresponsive model stub. A 3 s alarm fired at 24.753 s, the withdrawal decision finished at 26.468 s and the retired receipt arrived at 44.526 s. A requested stop cannot be treated as available capacity.

[Focused Python tests](/home/lain/reports/lain-deepswe-20261225/review/python1.log) passed 298 tests. [Context tests](/home/lain/reports/lain-deepswe-20261225/review/context.log) passed 23 tests and 315 assertions. These checks cover protocol and state transitions. Only measured responses can establish how Flash behaves.
