# Response feedback and optional recovery

December 26, 2026. **The same malformed worker response can lead to different decisions.** One scripted Lain author kept the worker and another switched workers. Both solved the local fixture. No live task, model request, grade or hosted change was made during these checks.

[Private replay](/home/lain/reports/lain-deepswe-20261225/response-feedback/replay.html) · [Graph at the handoff](/home/lain/reports/lain-deepswe-20261225/response-feedback/handoff-1344.png) · [Phone](/home/lain/reports/lain-deepswe-20261225/response-feedback/handoff-390.png) · [Verified counts](/home/lain/reports/lain-deepswe-20261225/response-feedback/verified.txt)

## Evidence from the interrupted assignment

[Read-only classification](/home/lain/reports/lain-deepswe-20261225/response-feedback/history.json) matched the original [SCC journal](2026-12-26-pilot.md) against saved provider requests and responses. Times below span each request trace to its response trace. The assignment was interrupted and ungraded. There were 36 calls and 35 recorded replies. Four responses with a normal stop produced invalid worker actions.

| Call | Observed shape | Seconds | Current parser |
|---|---|---:|---|
| 1 | Single command inside matched tool tags | 2.375 | Accept |
| 23 | Opening tag without closing tag | 141.277 | Reject |
| 24 | Opening tag without closing tag | 187.208 | Reject |
| 27 | JSON string ended before its closing quote | 91.346 | Reject |

The original worker received a generic diagnostic on the next request in all four cases. These calls account for 422.206 seconds. The incomplete responses still rejected account for 419.831 seconds. The parser comparison used recorded data only. No command was executed, and no elapsed time saving can be inferred. Even the second call might have differed after a different first action.

## Harness behavior

The [open application](../experiments/world-search/observatory/deepswe/open.lain) opts into two capabilities on the [dialogue port](../experiments/world-search/observatory/dialogue.py). A single complete `<tool_call>…</tool_call>` envelope can carry a JSON action when the response finished normally. The existing validation still applies to the whole body, including command names, authorized recipients, duplicate fields and any combined proposal. The opening still accepts plain Lain. Extra text, multiple envelopes, invalid fields or truncated bodies never grant a tool through this extension.

A worker can receive a private correction, including the location of a JSON error. Other plans can observe `invalid-action`, `cut-action` or `rejected-plan` with the sender, time and event ID in the existing bounded timeline. No command, rejected program or diagnostic text is added to that timeline. These are transport and validation events. They provide no DDB proof about a candidate patch. The Lain author may ignore them, change the team or continue with the same worker. No new automatic model retry or strategy requirement was added.

## Scripted controls

[Seven scripts](../experiments/world-search/observatory/deepswe/response_control.py) ran the installed endpoint with fixed local replies, temporary Git repositories and a product check. Each produced the same independently reapplied one-file patch. Startup, planning, tool work, verification and settlement are included in wall time. Policy time sums order calls including evaluator overhead and is already included. Times are seconds.

| Case | Worker completing the task | Calls | Policy | Proof | Wall |
|---|---|---:|---:|---:|---:|
| Plain opening and submission | Left | 2 | 2.403 | 20.448 | 20.542 |
| Complete envelopes | Left | 2 | 2.208 | 20.420 | 20.512 |
| Unclosed tag, keep worker | Left | 4 | 3.597 | 23.127 | 23.218 |
| Same unclosed tag, hand off | Right | 4 | 3.969 | 22.639 | 22.739 |
| Truncated response | Right | 4 | 3.904 | 23.308 | 23.414 |
| Invalid plan | Right | 4 | 5.511 | 24.529 | 24.633 |
| JSON syntax error | Left | 4 | 3.476 | 22.437 | 22.538 |

In **Repair the response** and **JSON error**, the scripted correction required the actual diagnostic in the worker's context. In **Change worker**, the same rejected input led to Right without disclosing Left's private feedback. In **Rejected plan**, the original policy remained callable after the unsuccessful revision. Each case used only one tool launch. Cases ran in two local groups with shared host load. These timings show harness cost on this fixture. They cannot rank the policies or estimate the probability of recovery by a live model.

The [projector](../experiments/world-search/observatory/deepswe/observe_pilot.py) links each observation ID to a sender and category. The [viewer](../experiments/world-search/observatory/deepswe/pilot_view.html) distinguishes a category reaching a policy from diagnostic delivery to a worker. In **Change worker**, open event 14, then follow **Category on board** to event 16. The viewer also indicates when a complete tool envelope passed validation. A local intercepted refresh and replay passed at 1344 and 390 pixels. The hosted dashboard was unchanged.

## Verification and readiness

- The [audit](../experiments/world-search/observatory/deepswe/audit_responses.py) checked all contexts, claims, grants, tool recipients and patch digests. The [order verifier](../experiments/world-search/observatory/deepswe/check_timer.clj) rebuilt accepted continuations and independently reproduced a rejected proposal without replacing its incumbent. [24 accepted orders and 88 lease records](/home/lain/reports/lain-deepswe-20261225/response-feedback/orders.log), [122 effect receipts](/home/lain/reports/lain-deepswe-20261225/response-feedback/effects.log), 517 prefixes, seven altered histories and [275 Python tests](/home/lain/reports/lain-deepswe-20261225/response-feedback/python.log) passed. The [receipt check](/home/lain/reports/lain-deepswe-20261225/response-feedback/check.sh) also restores prior sources in a temporary tree.
- Heuristic base `55e2c88` plus [local sources](/home/lain/reports/lain-deepswe-20261225/response-feedback/sources.sha256), clean Lain runtime `9f8516b`, zero kernel changes. The local controls used four slots, 24 scripted calls available per case, a 300-second owner deadline, 131072 context units with a 12288 reserve, and a character counter. There was no provider usage. The [open configuration](/home/lain/reports/lain-deepswe-20261225/response-feedback/open.json) preserved all 20 task and arm bindings, the initial policy, author prompt, library and runner. The application and derived topology changed. The live configuration still specifies four slots, 512 calls, 131072 context, 12288 output, thinking on, xhigh and temperature 1.0.
- At 11:53:56 CET a read-only check found qwen3.8-flash-next idle with the expected context, all 18 distinct pinned ARM64 Docker images present, 19.31 GiB available memory and 234.12 GiB free disk. No calls, owners or tools remained outstanding in the cancelled pilot. These are point-in-time observations. The stopped launcher pins `foreground` and cannot be reused for `open`.
- A fresh matched comparison should preserve the recorded task order, model settings and budget, include unsuccessful attempts, and separate resolution from time on matched successes. A model can select different teams, plans or actions on different attempts. Frozen replay tests the harness response to recorded inputs. Live sampling is needed to measure behavior and variability. No campaign, retry or Autolith assignment was started.
