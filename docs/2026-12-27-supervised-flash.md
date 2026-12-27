# Can a standby worker act while the planner is still busy?

[A later live planner consultation and offline replay](2026-12-27-planner-context.md) separate the time to start a standby from the deadline to retire a pending review.

[Follow-up through the standard portfolio client](2026-12-27-portfolio-session.md) checks team replacement with a recorded decision. The live results below use the original local client and supplied timeout rule.

**Yes, on this controlled repair.** At 13:51:51 CET the [session](/home/lain/reports/lain-deepswe-20261225/supervised-flash-20261227/live/terminal.json) ended with a verified patch. The [watchdog receipt](/home/lain/reports/lain-deepswe-20261225/supervised-flash-20261227/live-watchdog.json) matches the launch, exit 0 and no interruption. The backup started while both earlier calls were running. It checked the patch at 198.660 s, reached proof at 200.792 s and closed the account at 438.520 s. [Audit](/home/lain/reports/lain-deepswe-20261225/supervised-flash-20261227/report.json) · [Ledger](/home/lain/reports/lain-deepswe-20261225/supervised-flash-20261227/live/supervision/balance.json) · [Provider health](/home/lain/reports/lain-deepswe-20261225/supervised-flash-20261227/live/after.json).

The first Flash planner response arrived too late to steer the worker. The supplied Lain rule initiated the transfer. The earlier [live check](2026-12-27-supervised-transfer.md) ended unverified in 538.560 s. This single changed outcome does not establish a speed ratio, a reliability estimate or autonomous strategy authorship.

## What caused the transfer

[Private four-session replay](/home/lain/reports/lain-deepswe-20261225/supervised-flash-20261227/replay.html) · [Task journal](/home/lain/reports/lain-deepswe-20261225/supervised-flash-20261227/live/supervision/events.jsonl) · [Lease ledger](/home/lain/reports/lain-deepswe-20261225/supervised-flash-20261227/live/supervision/leases.jsonl) · [Meter](/home/lain/reports/lain-deepswe-20261225/supervised-flash-20261227/live/supervision/meter.jsonl).

| Seconds from start | Event |
| --- | --- |
| 19.765, 23.220 | First planning grant and scripted opening command. |
| 39.164, 39.854 | Right failed the independent regression check. DDB backjumped and retained the rejection. |
| 40.011, 49.829 | Lain sampled the failure, then granted a planner review and Tool in one decision. Late stayed idle. No worker request was needed. |
| 50.145, 50.714 | Planner and Tool received the same scoped rejection. Only the planner received the review question and program. |
| 160.011, 160.067, 160.358 | Review deadline, alarm and decision sample. Both initial Flash calls were still running. |
| 173.592, 174.113 | Lain withdrew the planner and granted Late. Late received the rejection, its new milestone and the current board. Tool retained its 340.011 s deadline. Late was due at 460.358 s. |
| 174.143–197.015 | The third call ran alongside both earlier calls. Late chose its supplied command and submitted. |
| 198.049, 198.660 | Command launched and the independent fixture suite passed. |
| 199.571, 200.792 | Patch promoted and proof sealed. Both earlier leases were draining. |
| 354.804, 438.164 | Planner and Tool inference settled. Both late responses retired without acting. |
| 438.510, 438.520 | Solve returned and the provider account closed. Service wall was 438.722 s. |

In an [isolated replay](../experiments/world-search/observatory/deepswe/check_standby.clj) the original rejection still granted the planner and Tool after removing only `step:on-review-timeout`. On the recorded 160.358 s board with the rule, the proposal reproduced the actual offer and brief. Without it only Tool remained eligible and no grant was issued. The new rule caused this dispatch. This replay cannot establish the eventual result of the alternate plan. [Results](/home/lain/reports/lain-deepswe-20261225/supervised-flash-20261227/without-edit.json) · [Evaluator log](/home/lain/reports/lain-deepswe-20261225/supervised-flash-20261227/without-edit.log) · [Watchdog](/home/lain/reports/lain-deepswe-20261225/supervised-flash-20261227/without-edit-watchdog.json). Process wall was 51.763 s after the Flash session. It made no model requests.

## What took time

| Flash participant | Prompt tokens | Completion tokens | Of which reasoning | Inference reservation | Result |
| --- | ---: | ---: | ---: | ---: | --- |
| Planner | 1,686 | 7,944 | 7,929 | 304.638 s | Withdrawn before it could steer |
| Tool | 2,172 | 10,332 | 10,312 | 387.413 s | Retired after proof |
| Late | 2,254 | 518 | 503 | 22.872 s | Accepted, launched, verified |

Three real calls used **24,906 tokens** and peaked at three of four slots. Two other grants were scripted. The five orders took 42.172 s. The [audit](../experiments/world-search/observatory/deepswe/audit_standby.py) takes the union of measured intervals. Of 438.520 s total, 374.765 s were covered only by provider reservations, 13.233 s by both provider reservations and policy evaluation, 28.939 s only by orders, and 21.583 s by neither. The last category includes setup, prompt preparation, tool work, verification and release. Concurrent calls occupied 714.923 slot-seconds in total. The review deadline preceded the grant by 13.581 s, of which 13.233 s was order evaluation.

**237.728 s elapsed after proof**, 54.2% of full wall time. The last reservation settled 237.372 s after proof. The provider reported zero busy requests before and after the check and its success count moved from 520 to 523. A separate read of the running service’s API description at 13:52 CET found no advertised POST for `/inference/v1/abort_requests`. The [existing cancellation support](2026-12-26-slot-release.md) was disabled for this stream. No service change was made. Returning a slot before settlement would undercount the work.

## Limits and replay

The planner’s late response tried to run the backup command even though its protocol allowed only a signal, yield or revision. The shared fixture goal included worker instructions. That overlap is a possible source of confusion. The original worker returned a late revision. Neither response was applied. The available repair expressions, opening, fallback rule and first failure were supplied. A general planner still has to choose useful milestones and alternatives on its own. This is one mechanism check with no time-to-proof ratio against the earlier failure. No DeepSWE assignment, Autolith arm or matched comparison ran.

The [supervision projection](../experiments/world-search/observatory/deepswe/supervision_trace.py) joins the existing Observatory events to public task states and absolute deadlines. It separates queued replies, running leases, and grants. [Prefix checks](/home/lain/reports/lain-deepswe-20261225/supervised-flash-20261227/projection.log) verified 592 growing journal prefixes across the two live sessions and two scripted controls. Each prefix, including a partial next line, matched the corresponding slice of the final projection. [The exporter](../experiments/world-search/observatory/deepswe/supervision_replay.py) adds only fixed scripts to the private replay. Select **Review expired** to inspect the sampled team. Compare **Late · Standby grant** to the earlier idle state and **Tool · Queued reply discarded** to the old scripted command. [Firefox checks](/home/lain/reports/lain-deepswe-20261225/supervised-flash-20261227/browser.log) covered event selection, graph parents, scrubbing, timeline and source display at widths of 1,344 and 390 pixels. The private file is self-contained. The hosted benchmark feed is unchanged.

[Source and result hashes](/home/lain/reports/lain-deepswe-20261225/supervised-flash-20261227/sources.sha256). The 731 frozen SCC inputs and the embedded runtime were checked separately. Two unresolved reservations still block the historical SCC comparison. The successful account closure here belongs only to this new local session.

## Start

December 27, 13:44 CET. One local Flash check of the [revised supervision policy](2026-12-27-supervised-transfer.md) started under `lain-test-7ea640e4bec545cc986dd2cc7232a886.service`. The [watchdog log](/home/lain/reports/lain-deepswe-20261225/supervised-flash-20261227/live.log) and [completion wake](/home/lain/reports/lain-deepswe-20261225/supervised-flash-20261227/wake.json) are private. The scheduler admitted the wake. Admission does not guarantee prompt delivery.

The [fixture](../experiments/world-search/observatory/deepswe/supervised_transfer.py) supplies the opening plan and Right’s failed candidate on the same negative-count repair. Only a fixed menu of local commands can run in the temporary checkouts. The first planner consultation and the first two turns each of Tool and Late may call Flash. Additional invitations use scripted replies. The [Lain policy](../experiments/world-search/observatory/deepswe/supervised_transfer.lain) can activate Late on a timely signal, a refutation of Tool or an unanswered review. Distinguish those causes from a mere grant. Check the delivered context, command, independent verification and final release. This is a local mechanism check with no benchmark grade.

[Source pins](/home/lain/reports/lain-deepswe-20261225/supervised-flash-20261227/launch.sha256) · [Plan and library](/home/lain/reports/lain-deepswe-20261225/supervised-flash-20261227/program.json). Workspace base `55e2c88` with local changes, embedded cells `9f8516b`. The library and program match the previous timeout replay. Local Blazux qwen3.8-flash-next on four slots with temperature 1, thinking on, xhigh effort, 131,072 context tokens, 12,288 completion tokens, nine grants and 1,179,648 tokens total. The overall ceiling is 7,200 s, the initial milestone 900 s, each replacement 300 s and the review 120 s. The watchdog allows 4,096 MiB and three CPUs. No automatic repeat.
