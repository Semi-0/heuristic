# What Flash sees during its first worker command

Follow-up · [The revised planner question reached Flash](2026-12-27-questioned.md). It produced no action before expiry. The worker independently verified the same repair.

## What changed after the live check

**The live worker solved the fixed repair. The live planner saw its dispatch but chose an unavailable action.** [Private interactive replay](/home/lain/reports/lain-deepswe-20261225/dispatch-history-20261227/replay.html) · [Desktop and mobile checks](/home/lain/reports/lain-deepswe-20261225/dispatch-history-20261227/browser.log) · [Source and evidence hashes](/home/lain/reports/lain-deepswe-20261225/dispatch-history-20261227/sources.sha256). The review reached Flash 66.288 s after launch. Its answer arrived 14.137 s after the held result came back. A 60 s review interval cannot guarantee a timely intervention.

The shared task text showed a worker-only `inspect+submit` example to the planner, even though its system prompt disallowed commands. That is a plausible contributor. A single observed answer cannot establish the cause. The new [questioned profile](../experiments/world-search/observatory/deepswe/stage_review_action.py) removes action examples from the shared control task. The [question channel](../experiments/world-search/observatory/review_question.py) puts the Lain policy's question and the active review menu after the evidence, before counting. It applies only to an authorized consultant on a question turn. It leaves an explicit trailing message untouched. A revised diagnostic describes the valid action set when the attempted action is unavailable. The [staged changes](../experiments/world-search/observatory/deepswe/review-action.patch) preserve the earlier control for auditing.

[Recorded role checks](/home/lain/reports/lain-deepswe-20261225/dispatch-history-20261227/role-check.log) replayed the two review headers and the worker header through the installed ports. [The check](../experiments/world-search/observatory/deepswe/check_dispatch_review.py) also verifies privacy, idempotence, prior client behavior, malformed histories and the invalid-action diagnostic. [64 focused Python tests](/home/lain/reports/lain-deepswe-20261225/dispatch-history-20261227/offline-tests.log) covered dialogue, observer and portfolio ports. The [second catalog](/home/lain/reports/lain-deepswe-20261225/dispatch-history-20261227/questioned-catalog.json) resolved the [same 20 bindings](/home/lain/reports/lain-deepswe-20261225/dispatch-history-20261227/questioned-bindings.json). This change has no new model result. Measure real action validity, whether a useful decision reaches a worker before receipt, and the 4.858 s between worker settlement and delivery during a later scheduling order.

The [graph reader](../experiments/world-search/observatory/deepswe/dispatch_replay.py) checks 105 journal rows against 41 projected events. The observer now accepts one private dispatch entry between the opening reply and the direct selection. A diagnostic, a duplicate entry or another reader fails the check. The initial renderer reused an existing command field and created a duplicate node. Separate fields now identify the private record and its reference. The graph shows the decision and its effects without rendering command contents or private notes. Browser checks verified unique nodes, preceding parents, time scrubbing, evidence details, proof and layout at 1,344 and 390 px, with no external requests.

## Verified repair, rejected planner action

[Terminal](/home/lain/reports/lain-deepswe-20261225/dispatch-history-20261227/live/terminal.json) · [Watchdog receipt](/home/lain/reports/lain-deepswe-20261225/dispatch-history-20261227/live-watchdog.json) · [Independent audit](/home/lain/reports/lain-deepswe-20261225/dispatch-history-20261227/report.json) · [Audit code](../experiments/world-search/observatory/deepswe/audit_dispatch.py) · [Balance](/home/lain/reports/lain-deepswe-20261225/dispatch-history-20261227/live/remembered/balance.json). The watchdog exited zero with no signals. Both live responses finished normally and the engine was idle at 527 completed calls.

| Elapsed | Evidence |
| ---: | --- |
| 25.359, 26.277 s | The planner's private request is recorded, then Late starts the fixed operation |
| 86.337 s | The 60 s timer fires while the result is pending |
| 92.565 s | Flash receives the review and private dispatch |
| 176.286, 176.316 s | Result arrives after the fixed delay, then becomes available in Late's own journal |
| 184.341 s | Late sees that result. The planner's private dispatch is absent |
| 190.423, 190.962 s | Planner reply arrives before cutoff. The worker-only action is rejected |
| 198.983 s | Follow-up planner grant uses a scripted yield |
| 202.271, 207.129 s | Late's provider stream settles, then the scheduler takes its reply |
| 208.217, 209.844 s | Independent check passes, then the proof is complete |
| 210.102, 210.116 s | Solver release and account closure |

The planner returned `inspect+submit` for `coral`. This was the sole live review. No worker command, signal, revision or additional verification was admitted from that answer. The worker asked to submit the existing commit. Only one operation ran. The known patch matched the independent reference, with no backjump or change to the original 926,277 ms deadline. Two live requests overlapped for 5.944 s. Planner input and completion were 2,576 and 3,187 tokens, including 3,172 reasoning tokens. Worker input and completion were 2,129 and 573, including 565 reasoning tokens. Combined use was 8,465 tokens.

Six orders cost 45.005 s including 12.310 s for the initial watch. At least one Flash reservation was active for 109.688 s. Reservation and order times overlap by 16.546 s. The remaining 71.969 s include uncovered wait, startup, tool handling, context, verification and cleanup. The 150 s artificial wait overlaps both. This demonstrates concurrent progress and context delivery. It supplies no evidence that the planner improved the result or that DDB beats Autolith.

The old projector required an immediate model reply before a direct assignment. It rejected the new intervening dispatch evidence. The archived journal and provider records are complete.

## Endpoint compatibility

The read-only [catalog](/home/lain/reports/lain-deepswe-20261225/dispatch-history-20261227/remembered-catalog.json) and [20 bindings](/home/lain/reports/lain-deepswe-20261225/dispatch-history-20261227/remembered-bindings.json) resolve the ten archived DeepSWE tasks with identical DDB and Autolith goal digests per pair. This used [pilot.py](../experiments/world-search/observatory/deepswe/pilot.py) and [test_pilot.py](../experiments/world-search/observatory/deepswe/test_pilot.py) with assembly `remembered` and the archived 32,768 output ceiling. The task identities, order, disks, supply policy, runner, checkpoint, grader, model, template, temperature and limits agree with the SCC freeze. The installed Lain program and policy differ. No assignment was provisioned, solved or graded. The [SCC timeout and unsettled reservations](2026-12-27-scc-pair.md) remain unchanged.

## First live request

The [journal](/home/lain/reports/lain-deepswe-20261225/dispatch-history-20261227/live/remembered/events.jsonl) archives the request at 25.359 s, starts the command at 26.277 s and samples at 26,285 ms. The timer fired at 86.337 s. The planner grant at 92.019 s included the original command, a pending tool age of 60,200 ms, the active policy, the goal, the question and the Lain reference. The [trace](/home/lain/reports/lain-deepswe-20261225/dispatch-history-20261227/live/remembered/model-traces) matches the saved messages with temperature 1, thinking, xhigh and 12,288 maximum completion tokens. Counted context was ready at 92.565 s. Task deadline 926,277 ms, planner cutoff 206,477 ms. Only the planner can read `turn-1`. No command output or worker signal had yet arrived.

## Start

December 27, 15:36 CET. [Log](/home/lain/reports/lain-deepswe-20261225/dispatch-history-20261227/live.log) for `lain-test-3503ad4a2bf548be8dace0ee8e75c7c4.service` · [Wake](/home/lain/reports/lain-deepswe-20261225/dispatch-history-20261227/wake.json) · [Input hashes](/home/lain/reports/lain-deepswe-20261225/dispatch-history-20261227/launch.sha256). The [staged client](/home/lain/projects/lain-dispatch-history-20261227/experiments/world-search/observatory/deepswe/dispatch_flash.py) started with an idle local Blazux and 525 completed calls. Workspace `55e2c88` with local changes, kernel `9f8516b`, three CPUs and 4,096 MiB under the watchdog.

The [previous control](2026-12-27-open-choice.md) showed an active tool and its age. Its planner saw no record of the command it had requested. The [Lain option](../experiments/world-search/observatory/dispatch_history.lain) asks the [dialogue port](../experiments/world-search/observatory/deepswe/dispatch-history.patch) to record the opening once in the sender's private memory. A request has no exit code or proof. [Installation](../experiments/world-search/observatory/deepswe/stage_dispatch.py) leaves the watched profile intact and adds `remembered` in a fresh sibling.

The [local fixture](../experiments/world-search/observatory/deepswe/dispatch_flash.py) reuses the saved Flash opening on the same three fixed expressions. It withholds only the first result for 150 s irrespective of the planner's response. Later commands return normally. The first planner review and up to two turns for each granted candidate use Flash. Later reviews yield and additional turns leave. The script cannot submit or create a new command. Only named operations can change the disposable checkout. A review may keep, signal or replace the plan. No response is required for delivery of the pending result.

[Settings](/home/lain/reports/lain-deepswe-20261225/dispatch-history-20261227/live/settings.json) include a two-hour outer window through the local supervisor, nine grants, four slots, 1,179,648 tokens, 131,072 context tokens and a 12,288 completion ceiling. Flash uses temperature 1, thinking enabled and xhigh reasoning. The Lain policy sets a 60 s review interval, 120 s response window and 900 s worker deadline. Keep measured command age, request time, provider time, selected evidence, review decision, dispatch, proof and settlement separate. Credit a live intervention only if admitted and applied. Check the original dispatch is visible only to its author, the actual result reaches the worker, and the final patch passes independent verification. A replayed opening and artificial delay cannot measure end-to-end speed against Autolith.
