# Delivering a planner instruction across a withdrawn turn

[A subsequent allocation replay](2026-12-27-first-receipt.md) sampled an earlier review while the second direct command was still in flight. It did not repeat the interrupt or any inference.

[The paired viewer](2026-12-27-paired-observer.md) reproduced this handoff in a private browser check alongside two earlier live traces.

[Open the private goal graph](/home/lain/reports/lain-deepswe-20261225/interrupt-20261227/replay.html). Follow **Private note**, **Late · Withdrawn**, **Late · Reply retired** and **Late · Note received**. Right kept its original grant throughout the handoff.

| Solver clock | Event |
| --- | --- |
| 34.939 s | Both direct commands launched. The original failed operation and a second independent candidate ran in separate checkouts. |
| 52.002 s and 58.951 s | Right and Late each received a grant. Both were outstanding during the review. |
| 103.502 s | The planner request contained the dispatch, both command statuses and the option to send a note. |
| 104.281 s | A scripted reviewer sent a private instruction for Late with the interrupt signal. |
| 110.939 s | Lain withdrew only Late's old authorization. Right stayed on the team. |
| 111.375 s | The old reply retired. Its proposed command never launched. |
| 118.117 s | The replacement request contained both the original error and the new note. Right had no access to the note. |
| 118.598 s | Right completed its original request while the replacement was running. |
| 119.607 s | The new Late turn returned the recorded corrective action. |
| 128.962 s | The same patch passed the independent verifier. Both deadlines remained 934.938 s from the solver origin. |

The [audit](/home/lain/reports/lain-deepswe-20261225/interrupt-20261227/report.json) records 13.836 s from signal to the receiving request. This includes 6.658 s to withdrawal, 0.437 s until retirement and 6.742 s to the next request, rounded individually. The [reader](../experiments/world-search/observatory/deepswe/audit_interrupt.py) verified the leases, matching context IDs, surviving error, note audience and patch. The [private renderer](../experiments/world-search/observatory/deepswe/interrupt_replay.py) projects 55 events. [All 143 prefixes](/home/lain/reports/lain-deepswe-20261225/interrupt-20261227/projection.log) preserved the checked links. [Firefox](/home/lain/reports/lain-deepswe-20261225/interrupt-20261227/browser.log) checked both 390 and 1,344 pixel views. No private message text, original command or diagnostic was in the export.

## Using the capability

The [planner reference](../experiments/world-search/observatory/interrupt_review.txt) describes a private note without interruption and a separate option to discard an obsolete generation. For example, a planner could send `{"action":"signal","name":"interrupt-late","to":["late"],"message":"Check the new failing case before editing."}`. The worker gets a new request only after retirement and an available grant. Neither shell execution nor unfinished model reasoning is resumed at a saved instruction. The durable state is the checkout, prior journal and original deadline. A simple note waits for the next turn. The previous default behavior remains available.

The [focused checks](/home/lain/reports/lain-deepswe-20261225/interrupt-20261227/focused.log) covered 74 cases, including [permission checks](../experiments/world-search/observatory/deepswe/check_interrupt_permissions.py) for expired authorization, stale revisions, invalid receivers and inaccessible evidence. [Twenty offline client bindings](/home/lain/reports/lain-deepswe-20261225/interrupt-20261227-bindings/binding.log) matched the previous ten task pairs. The preflight was evaluated in a sibling of the archive inventory after a nested staging directory failed to locate that inventory.

This demonstrates the optional mechanism on an intentionally delayed local fixture. No live model made the interrupt decision. The controlled transport used three scripted participants, four slots, nine possible grants, 131,072 context tokens, a 32,768 output ceiling and 1,179,648 total tokens. Sizes were estimated locally. No provider sampling or billing. The enclosing controlled deadline was 1,100 s. Workspace base `55e2c88` plus local work. Kernel `9f8516b3706a2eaa6b1f8816fc4395dc9ff4af16` clean. [Inputs and evidence hashes](/home/lain/reports/lain-deepswe-20261225/interrupt-20261227/sources.sha256).

**Passed at 18:15:20 CET.** [The corrected watchdog receipt](/home/lain/reports/lain-deepswe-20261225/interrupt-20261227/short-watchdog.json) recorded exit 0 without interruption. Service runtime 129.407 s with a 1.3 GiB peak and no swap use. Solver wall 129.199 s. All five grants settled and the independent clean checkout produced the [same patch](2026-12-27-early-opening.md). The planner choice and receipt timing were controlled. No model or benchmark started.

## 18:13 CET corrected fixture

Started the same controlled handoff in `/home/lain/projects/lain-interrupt-notes-20261227` with the shortened question. Unit `lain-test-ef2db6c10bc543feb28ed894798cabe0.service`. No change to scheduling, the validation limit or the test's conditions.

## 18:12 CET first attempt

Both workers launched, with the original 900 s deadlines. The review question contained 188 characters. Allocation rejected the brief against the existing 160-character limit before any planner reply or interrupt. The first watchdog recorded exit 1 after 103.954 s. [Failure log](/home/lain/reports/lain-deepswe-20261225/interrupt-20261227/check.log) and [receipt](/home/lain/reports/lain-deepswe-20261225/interrupt-20261227/first-watchdog.json) preserved. The replacement question contains 150 characters. The full message instructions remain in the review reference.

## 18:11 CET checkpoint

Started one [controlled handoff](../experiments/world-search/observatory/deepswe/check_interrupt.py) under `lain-test-5e3ea6b6bc794a9eb8b5e53f3a3b9846.service` with 3 GiB and two CPUs. The [live planning result](2026-12-27-early-opening.md) had one worker request. A later hint never reached that worker. This check uses the recorded opening and correction, adds one independent worker and supplies a planner signal. No model or benchmark traffic.

The old worker response waits for withdrawal. The independent worker waits for the replacement request. The replacement can return the saved correction only if it actually sees the private note. Require one retired stale reply, a new turn under the original deadline, uninterrupted independent work, an identical verified patch, closed leases and no private text in the replay. A bounded escape releases fixture waits after 185 s and invalidates the result.

Evidence path `/home/lain/reports/lain-deepswe-20261225/interrupt-20261227`. [The installer](../experiments/world-search/observatory/deepswe/stage_interrupt.py) creates a separate portfolio. [The Lain edit](../experiments/world-search/observatory/interrupt.lain) changes the lease fence of one active task. [An optional message channel](../experiments/world-search/observatory/deepswe/review-messages.patch) reuses the ordinary peer observation and its support checks. [The opening instructions](../experiments/world-search/observatory/interrupt_author.txt) spell out that the first command runs before any worker model turn. The reviewer chooses whether to send a note, interrupt, issue another signal, yield or replace the plan.
