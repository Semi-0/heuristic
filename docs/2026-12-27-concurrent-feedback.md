# Acting on a refutation during planner review

December 27, 11:30:43 CET. **A live Flash worker received the rejection, started work and verified the patch while a live Flash planner was still reviewing it.** The worker started its command 79.449 s after Right failed. Verification took 106.610 s from session start. The outstanding planner request kept one slot occupied and the owner closed at 363.007 s. Both calls settled, all four slots returned and the provider was idle.

[Interactive replay with Lain source and evidence edges](/home/lain/reports/lain-deepswe-20261225/concurrent-feedback-20261227/replay.html) · [Live audit](/home/lain/reports/lain-deepswe-20261225/concurrent-feedback-20261227/live-audit.json) · [Terminal](/home/lain/reports/lain-deepswe-20261225/concurrent-feedback-20261227/live/terminal.json) · [Watchdog](/home/lain/reports/lain-deepswe-20261225/concurrent-feedback-20261227/live-watchdog.json) · [Evidence pins](/home/lain/reports/lain-deepswe-20261225/concurrent-feedback-20261227/sources.sha256)

## What reached the agents

The opening issued a direct command to Right with a saved Lain continuation. Right's check failed at 24.700 s. DDB removed one supporting assumption at 25.370 s. One order at 26.520 s offered Late and the architect. Both provider packets carried the same scoped rejection and the same Lain plan. The first worker's private command output stayed private. The [auditor](../experiments/world-search/observatory/deepswe/audit_concurrent_feedback.py) matched each packet to the saved context, lease, client trace, raw metered stream and final usage by request content. The shared digest also matches the previous failed candidate.

| From session start | Worker Late | Planner |
| --- | ---: | ---: |
| Context ready | 26.882 s | 27.462 s |
| Time from public refutation | 1.512 s | 2.091 s |
| Provider slot reserved | 26.902 s | 27.501 s |
| Provider usage settled | 103.192 s | 362.679 s |
| Reply accepted or retired | 103.278 s | 362.770 s |
| Prompt tokens | 2,250 | 2,634 |
| Completion tokens | 2,001 | 10,417 |
| Of which reasoning | 1,986 | 10,385 |

**The two provider reservations overlapped for 75.691 s.** Late requested `inspect+submit`. Its command started at 104.148 s, 77.266 s after receiving context. The regression passed at 104.675 s. The export matched the previous patch byte for byte, and the independent clean check verified three supporting premises. The active plan used four grants including the two scripted turns. Four Lain decisions took 6.189 s total, already included in wall time. The two live calls cost 17,302 tokens.

At proof the ledger sealed the result and marked the planner lease for withdrawal. Three of four slots were idle. The [original provider](2026-12-26-slot-release.md) does not expose per-request chat cancellation. The 300 s bound controls the review decision and cannot enforce physical retirement of the provider request. The planner finished normally with 10,385 reasoning tokens. The solver discarded its reply without further action 256.159 s after proof. It returned at 362.993 s and the account closed 256.397 s after proof. [The final balance](/home/lain/reports/lain-deepswe-20261225/concurrent-feedback-20261227/live/recovery/balance.json) has no held tokens or unresolved work. The original SCC ledger was untouched.

## What this comparison establishes

| Existing negative-count fixture | Failed check to command | First proof | Full wall |
| --- | ---: | ---: | ---: |
| [Wait for a live planner, scripted worker](2026-12-27-plan-transfer.md#one-live-planner-check) | 146.525 s | 172.981 s | 173.103 s |
| Saved order, concurrent live planner and worker | 79.449 s | 106.610 s | 363.007 s |
| [Saved order, scripted replies](/home/lain/reports/lain-deepswe-20261225/concurrent-feedback-20261227/control-audit.json) | 3.219 s | 29.183 s | 29.393 s |

The live overlap check reached proof 66.370 s earlier and closed 189.904 s later than the previous session. The active plan, worker transport, prompt and interpreter startup differ. The plan was already known to solve this example. Counting the earlier planning work matters on a cold task. These are individual observations, with no speedup or generalization estimate. The planner made no useful revision in the overlapping session. The measured result concerns whether a worker can act without waiting. The short delivery interval did not make the worker's own inference instantaneous.

## Method

The [previous review](2026-12-27-plan-transfer.md#one-live-planner-check) spent 139.23 s deciding what should run next. Its accepted plan ordered Late before Tool, with one active candidate. The [local fixture](../experiments/world-search/observatory/deepswe/concurrent_feedback.py) checks the source digest against the archived decision and reuses the entire expression in a lexical cell. This is a warm start on the same negative-count repair. It excludes the cost of the earlier planning call. No benchmark, new SCC pair or retry.

The [Lain composition](../experiments/world-search/observatory/deepswe/concurrent_feedback.lain) uses the existing `plan:handoff` to install the approved continuation and `plan:consult-once` to invite a reviewer if capacity permits. In the sense of SICP §2.2.4, both transforms take and return an ordinary plan. The trigger takes recent public events and the board. The builder returns a plan. The application supplies the trigger and the 300 s review bound. The model chose the order in the previous session. The experiment chose the timing. A new accepted revision can replace that order.

The [transport](../experiments/world-search/observatory/deepswe/participant_transport.clj) records each actual request and uses the metered provider only at positions marked live by the local fixture. No model text selects a provider or a shell command outside the fixed lookup table. The opening and Right's failed candidate are scripted. The same refutation should reach the first replacement and planner in the same order. Only the scripted control fixes both replies. The live check lets Flash decide the consultation and replacement worker actions. Each worker can commit only its assigned expression to a disposable Git copy. Independent regression and clean patch checks still own proof.

Workspace base `55e2c88` plus [source pins](/home/lain/reports/lain-deepswe-20261225/concurrent-feedback-20261227/inputs.sha256), embedded runtime `9f8516b`. The current recovery assembly and ordinary counted OpenSession interpreter use four model slots. The session has a 7,200 s wall limit, nine available grants and 1,179,648 tokens. Local qwen3.8-flash-next uses a 131,072 context window, 12,288 output tokens per call, temperature 1, thinking enabled and xhigh effort. The separate scripted control has a 180 s outer bound and counts characters. Both watchdogs limit the test process to three CPUs and 4,096 MiB. The external provider is separate.

## Independent checks

The [capacity check](../experiments/world-search/observatory/deepswe/check_concurrent_feedback.clj) replayed the actual rejection board in an isolated evaluator. It reproduced Right before rejection and both grants afterwards. In separate counterfactuals with only one slot, one call or one remaining grant, the worker took priority. Injecting a further rejection of Late with the planner still running offered Tool, retained the planner and did not repeat either failed candidate. These [six proposals](/home/lain/reports/lain-deepswe-20261225/concurrent-feedback-20261227/capacity.log) created no worker grant. The [capacity watchdog](/home/lain/reports/lain-deepswe-20261225/concurrent-feedback-20261227/capacity-watchdog.json) and [control watchdog](/home/lain/reports/lain-deepswe-20261225/concurrent-feedback-20261227/control-watchdog.json) recorded clean exits.

The graph uses the existing journal projection and offline Observatory view. [The first browser check](/home/lain/reports/lain-deepswe-20261225/concurrent-feedback-20261227/browser-initial.log) detected two nodes for the same unused review, once as a planner receipt and once as a billed reply. The [private view](/home/lain/reports/lain-deepswe-20261225/concurrent-feedback-20261227/render.py) now renders one node and retains the charge in its details. [Browser checks](/home/lain/reports/lain-deepswe-20261225/concurrent-feedback-20261227/browser.log) passed for live and scripted sessions at 1,344 and 390 pixels. The hosted SCC view and all 731 frozen inputs are unchanged.

Run the read-only auditor from the observatory's `deepswe` directory with the evaluation Python, `PYTHONPATH=.:..`, `audit_concurrent_feedback.py PRIOR RUN`, and `--live` for the live archive. Use the [prior directory](/home/lain/reports/lain-deepswe-20261225/plan-transfer-20261227) and either [live](/home/lain/reports/lain-deepswe-20261225/concurrent-feedback-20261227/live) or [control](/home/lain/reports/lain-deepswe-20261225/concurrent-feedback-20261227/control). Both archived audits reproduced exactly on a second read. The separate evidence manifest uses the same working directory. No benchmark or official grade resulted.
