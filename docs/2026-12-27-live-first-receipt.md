# Flash and the first direct command

[Open the private comparison graph](/home/lain/reports/lain-deepswe-20261225/live-first-receipt-20261227/replay.html). Switch between **First receipt** and **Periodic review**. Select **Architect · Exit received** to inspect the planner context or **Architect · Note retired** to see why no instruction reached the worker.

## Outcome

Flash chose one worker, Late. Both sessions produced the same independently verified patch. The direct command succeeded this time, while the earlier command failed. The worker submitted the existing commit and finished before the planner's reply arrived. The earlier review reduced the wait to reach the planner. Its proposed instruction never affected the repair.

| Solver clock or resource | [Earlier live check](2026-12-27-early-opening.md) | First receipt |
| --- | ---: | ---: |
| Opening model time | 135.021 s | 129.332 s |
| First command launched | 163.361 s | 161.127 s |
| First output | 173.520 s, exit 1 | 173.062 s, exit 0 |
| Output to planner context | 61.092 s | 9.826 s |
| Output to worker context | 5.440 s | 10.393 s |
| Time to proof | 360.739 s | 213.374 s |
| Wall through settlement | 377.328 s | 223.449 s |
| Provider time with overlap counted once | 333.022 s | 169.509 s |
| Scheduling outside provider time | 22.733 s | 30.174 s |
| Other wall time | 21.572 s | 23.767 s |
| Total scheduling including overlap | 51.406 s | 30.174 s |
| Model calls and total tokens | 4 / 25,024 | 3 / 16,105 |
| Peak occupied slots | 2 | 2 |

[Receipt timings](/home/lain/reports/lain-deepswe-20261225/live-first-receipt-20261227/comparison.json) show 51.266 s less wait for the planner and approximately 4.95 s more for the worker. Total wall fell by 153.878 s (40.8%). These are two observations with different first results, different instructions and an added interruption capability. The planner had no opportunity to cause the faster proof. There was no revision, backjump or applied planner instruction. No comparison to Autolith or Heuristic follows.

## What reached each model

The scheduler recorded the first result for the planner in 16 ms. It sampled the board at 173.174 s and granted the planner and worker at 182.213 s, before the 221.139 s timer. The next check remained 281.139 s. Late kept the original 1,061.127 s deadline. At 182.887 s the architect had both its dispatch and the exit receipt. At 183.455 s Late had the full private result. The worker's request had neither the policy source nor the planner question. Both grants came from turn 7. Their actual provider intervals overlapped for 26.148 s.

Late submitted at 210.178 s. The independent check passed at 211.096 s, withdrawal started at 211.804 s and all four workspaces were released by 212.142 s. Promotion came at 212.162 s and proof at 213.374 s. The reviewer used 3,834 prompt and 1,048 completion tokens. Its response proposed a private note to Late. The stream settled at 223.081 s and the reply retired at 223.184 s. There was no publication or worker delivery. The 10.075 s tail after proof is included. Full watchdog runtime including process startup and exit was 223.669 s.

## Reproduction and notification

[Verification](/home/lain/reports/lain-deepswe-20261225/live-first-receipt-20261227/verify.sh) regenerated both graphs and the report byte for byte. It checked the grant audiences, retired note, unchanged patch and deadlines. The first comparison export used the wrong argument count for a viewer assertion. Correcting it required no new inference. [Firefox](/home/lain/reports/lain-deepswe-20261225/live-first-receipt-20261227/browser.log) checked both sessions at 390 and 1,344 pixels, event links, rewind, latest, timestamps and proof. [Evidence hashes](/home/lain/reports/lain-deepswe-20261225/live-first-receipt-20261227/sources.sha256) cover the inputs, audit, timing export and results. The historical hosted SCC replay is unchanged.

[The isolated completion worker](/home/lain/reports/lain-deepswe-20261225/live-first-receipt-20261227/notification.json) matched the real watchdog receipt and acknowledged one CLI submission without a warning after 11.956 s. The [watchdog for the observer](/home/lain/reports/lain-deepswe-20261225/live-first-receipt-20261227/wake-watchdog.json) exited 0. The active session also waited on the original process handles. This verifies submission and leaves independent thread resumption unproven. At 18:48 CET the original Blazux instance was idle at 555 completed calls. No test units remained.

## 18:47 CET terminal

The [job receipt](/home/lain/reports/lain-deepswe-20261225/live-first-receipt-20261227/live-watchdog.json) recorded exit 0. [The independent audit](/home/lain/reports/lain-deepswe-20261225/live-first-receipt-20261227/report.json) matched the repair, lease journal, evidence, client messages, streams and supply. Three real Flash calls used 16,105 tokens. [Accounting](/home/lain/reports/lain-deepswe-20261225/live-first-receipt-20261227/live/arrival/balance.json) closed at 223.449 s with zero active calls, reservations or missing usage. The old and new checks used the same local repair. The new first command succeeded. No additional attempt or official grade.

## 18:43 CET opening and watch

[The opening trace](/home/lain/reports/lain-deepswe-20261225/live-first-receipt-20261227/opening.json) matched the planner role, grant, request ID, journal context, provider settings, request digest and reservation. The clock sampled at 19.701 s, request at 29.172 s and context at 29.686 s. The first call reserved 4,260 prompt and 6,144 completion tokens. [The private scheduler](/home/lain/reports/lain-deepswe-20261225/live-first-receipt-20261227/admission.json) admitted one watch under `lain-test-95a5a05004c445e894dd7522d8aec9e5.service` and recorded the live unit before completion. Admission alone cannot establish notification delivery.

## 18:42:51 CET launch

One unscripted local Flash check of the [earlier review policy](2026-12-27-first-receipt.md). The [launcher](/home/lain/reports/lain-deepswe-20261225/live-first-receipt-20261227/live_pace.py) uses the same fixed local repair, candidate operations and independent verifier as [the previous live run](2026-12-27-early-opening.md), with the revised direct instructions, private notes, interrupt and new Lain eligibility test. The planner controls dispatch, worker count and actions. Count actual delivery, review and worker overlap, useful edits, proof, wall through retirement and any unfinished accounting. No DeepSWE job or retry.

The original Blazux instance was idle at 552 completions. [Settings](/home/lain/reports/lain-deepswe-20261225/live-first-receipt-20261227/inputs.json) use temperature 1, thinking with xhigh effort, four slots, nine calls including planning, 131,072 context tokens, a 32,768 completion ceiling, 1,179,648 total tokens and 7,200 s session limit. The Lain opening has 900 s and requests 6,144 tokens including 4,096 thinking. A direct worker has 900 s from launch. The local watchdog `lain-test-7f0685b2ebe74c04ae73a757fa4d515c.service` limits this check to three CPUs and 4,096 MiB.

[Launch hashes](/home/lain/reports/lain-deepswe-20261225/live-first-receipt-20261227/launch.sha256) cover the staged tree, launcher and inputs. Workspace base `55e2c88` with local work and unchanged kernel `9f8516b3706a2eaa6b1f8816fc4395dc9ff4af16`. Preflight rejected an import of the default profile before any call. Explicit path ordering selected the intended `arrival` assembly and verified it against the prepared endpoint settings.
