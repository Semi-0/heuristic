# Evidence cited by a teammate

Follow-up on December 26. [Acting on partial test evidence](2026-12-26-partial-progress.md) measures whether a real Flash reviewer can choose a correct repair before the rest of the observations arrive.

**Flash selected the correct observation in 5/5 handoffs.** In all five pairs, the reader prioritizing citations received the original traceback and the note, then reported the correct missing dependency. Each recent-first reader received only the newest inventory and answered unknown. The writer received no target ID or descriptive label. The note never contained the module name. The model was explicitly invited to cite useful evidence.

[Private replay](/home/lain/reports/lain-deepswe-20261225/citations/handoffs.html) · [Read-only audit](/home/lain/reports/lain-deepswe-20261225/citations/audit.json) · [Terminal](/home/lain/reports/lain-deepswe-20261225/citations/flash/terminal.json) · [Watchdog](/home/lain/reports/lain-deepswe-20261225/citations/flash.log)

## Paired observations

Times are seconds. Writer and both verdict columns run from the session start. The verdicts include setup, ingestion, Lain policy evaluation, context construction, writing, handoff and independent reader inference. The two readers share a session. Pair wall covers both readers through release. Outside measures wall time outside the union of provider reservations. Overlap measures simultaneous reader reservations.

| Pair | Target | Citation reader | Writer done | Verified | Recent abstained | Overlap | Pair wall | Outside |
|---|---|---|---:|---:|---:|---:|---:|---:|
| 1 | E3 | Right | 45.616 | 60.172 | 63.511 | 8.065 | 63.765 | 21.343 |
| 2 | E2 | Tool | 34.121 | 47.283 | 61.316 | 6.719 | 61.552 | 20.828 |
| 3 | E1 | Right | 27.763 | 40.976 | 43.787 | 6.591 | 44.034 | 20.721 |
| 4 | E5 | Tool | 39.247 | 51.480 | 60.137 | 5.811 | 60.385 | 20.947 |
| 5 | E4 | Right | 39.838 | 50.414 | 86.194 | 4.199 | 86.386 | 21.410 |
| **Mean** | | | **37.317** | **50.065** | **62.989** | **6.277** | **63.225** | **21.050** |

The median verified time was 50.414 s, ranging from 40.976 to 60.172 s. Four answers verified within 60 s and all five within 120 s. After the writer finished, the citation readers needed a mean 12.748 s and the recent-first readers needed 25.672 s. Both readers were granted at once. The second reservation began a mean 1.737 s after the first. The first correct answer always came before the other reader finished. Waiting for the control and settling the session took another 13.160 s on average. This test intentionally observed both outcomes. It does not measure the savings from cancellation.

The writer occupied 37.317 of the 50.065 s to a verified answer on average. The first reservation began at 15.849 s. Across both decisions, allocation took 5.781 s and context preparation took 3.890 s on average. Those intervals overlap other measurements. The writer used 31,379 prompt and 3,398 completion tokens. Readers with the preference used 11,435 and 990. The others used 13,100 and 2,900. Total usage was 63,202 tokens over 15 calls. Each pair used one writer and two readers, with no lookup inference.

The [audit implementation](../experiments/world-search/observatory/deepswe/audit_citations.py) checked all final-hop streams against the request traces and original journal bytes, all grants and settlements against the meter, and the five pair receipts against the terminal. The local engine was idle at both boundaries. Completed calls rose from 274 to 289. The watchdog exited successfully at 14:43:52 CET with 1.3 GiB peak memory and no swap. Total pair wall was 316.123 s and service wall was 316.292 s. The second audit reproduced the same file byte for byte. All 608 frozen inputs matched their manifest.

This demonstrates optional evidence selection and retrieval in a small controlled case. It does not show general strategy selection, automatic use of citations on a repair, or faster SWE resolution than Heuristic. The author was given a handoff task, all five diagnostics fit its context, the two readers shared writing cost, and only one relevant traceback could fit each reader. The Lain policy and the reader assignment were supplied by the experiment. No pair had two successful readers, so there is no matched-success speed estimate.

December 26, 2026. Can a worker choose useful evidence for a successor, without a supplied label, a target ID or an extra lookup call? The [earlier diagnostic](2026-12-26-journal-index.md) supplied the descriptions and asked the reader to perform a separate lookup.

## Protocol

[Five paired Flash cases](../experiments/world-search/observatory/deepswe/citation_control.py) share one writer per pair. Local isolated Python processes produce five real import tracebacks for fictional modules, with fixed padding to control the context pressure. Each case requests a different file and puts its diagnostic in a different position. The writer sees the five receipts with their identities. It can send a short note to both readers, attach citations, send a bare signal or yield. It is told to help verify a specific file, keep the answer out of the note and choose whether to attach evidence. No model-selected command or source runs.

Two newer inventories arrive after the handoff. The Lain plan grants both readers together. They have identical evidence permissions, one decision each and the same task. One worker uses the usual recent view. The other prefers cited observations with their full support. The preference alternates between right and tool, starting with right. Both can see the plan. They receive no answers or progress from each other. Include all pairs, including abstentions and invalid actions. A reader succeeds only when its delivered prompt contains the correct original traceback and the answer exactly matches its module. Record any writer disclosure separately.

Measure elapsed time from session start to each checked answer, including the shared writing step, and also the time to drain both readers and settle the session. Count the writing step once in pair totals. Check actual provider overlap and account for time outside reservations using their union. The end of a reader's task is its local verdict. These are paired diagnostics with shared preparation and possible contention. There is no official SWE grader.

Local Blazux, `qwen3.8-flash-next`, temperature 1, thinking enabled, xhigh, 131,072 model context and 32,768 shared completion cap. Prompt limits are 12,000 tokens for the writer and 3,000 for each reader. Each pair gets four available slots, three calls, 393,216 aggregate tokens, 300 s per phase and a 7,200 s outer ceiling. No separate planning inference. The watchdog has four CPUs and 6 GiB. No retries.

[Scripted checks](/home/lain/reports/lain-deepswe-20261225/citations/dry1.log) exercised both assignments of the preference with a character counter. The [local tokenizer](/home/lain/reports/lain-deepswe-20261225/citations/dry1-count.log) measured 2,248 tokens with a citation and traceback, 2,609 with an inventory and 3,249 with two tracebacks. This informed the final reader cap before any live inference. [295 Python tests](/home/lain/reports/lain-deepswe-20261225/citations/python2.log) passed. These checks cover focused harness behavior.

[Private launch](/home/lain/reports/lain-deepswe-20261225/citations/flash.started) at 14:38:36 CET, unit `lain-test-0cef9366300c43ed8a324095f46e3172.service`. The [scheduler wake](/home/lain/reports/lain-deepswe-20261225/citations/wake.log) was queued. Heuristic base `55e2c88` plus [608 frozen inputs](/home/lain/reports/lain-deepswe-20261225/citations/flash.sha256), manifest SHA-256 `296c12020842895e3a1c910b41f8da94aca368a7015a8fe6089b48199ec94fe4`. [Private source archive](/home/lain/reports/lain-deepswe-20261225/citations/flash.tar.gz). Runtime `9f8516b`, no kernel changes.

## Carrying support across a handoff

The [dialogue boundary](../experiments/world-search/observatory/dialogue.py) places a stable `ref` on each stored observation. When the Lain action table permits a signal and names peers, a worker can add `"cite":["turn-3"]` to an addressed note. The same field can travel with a signal attached to an existing command or revision. The receiver can use the note as evidence for another handoff. No new planning or messaging call is required by the interface.

The [journal](../experiments/world-search/observatory/journal_tree.py) checks all premises for the sender and every addressee before any part of the action is admitted. Missing, private, unsupported or retracted IDs invalidate the entire action, including an attached command. A citation has the usual support links and cannot certify a claim or confer access. The [existing context packer](../experiments/world-search/observatory/context.lain) admits the note and its transitive support together when they fit. Withdrawing one source invalidates the dependent notes on later projections. The audit history survives.

The closed object remains a plan with an opening and a continuation. As in SICP §2.2.4, a combination can fill the same position again. The functions supplied to it play the role of the arguments in §1.3. An existing `assigned` plan can be reused by defining the following views.

```clojure
(define focused (plan:prefer-kinds (plan:always (data:vector "citation")) assigned))
(define plan (plan:kinds-for (plan:always (data:vector "right")) focused))
```

[Both operations](../experiments/world-search/observatory/delegation.lain) accept a network of the current event rows and board. Omitting `plan:kinds-for` applies the kind preference to every reader. An empty audience applies it to none. [SolveSession](../experiments/world-search/observatory/solve_session.py) passes those fields to the [turn boundary](../experiments/world-search/observatory/turn.clj), which binds the actual reader. [Lain](../experiments/world-search/observatory/turn.lain) ranks refutations first, then explicit labels, then preferred kinds for that reader, then remaining evidence by recency. Mandatory pins retain their existing priority. [Plan authors](../experiments/world-search/observatory/deepswe/delegated_prompt.txt) can choose different kinds, roles and timing or omit these views.

## Replay and checks

The [replay](../experiments/world-search/observatory/deepswe/journal_replay.py) adds the five parallel cases to the previous thirteen controls and handoffs. Select a parallel handoff in the menu. The [graph](../experiments/world-search/observatory/deepswe/pilot_view.html) shows cited observations, the later inventory, the records in each prompt and both outcomes. Click a record to follow its links. Select the writer to view the fixed Lain program. The HTML omits the private notes, original answers, commands and module names. [Firefox checks](/home/lain/reports/lain-deepswe-20261225/citations/browser-handoffs.log) covered all 18 assignments at desktop and mobile widths. No hosted instance was changed.

After the run, the [tracer](../experiments/world-search/observatory/deepswe/observe_pilot.py) gained support for links expressed as local event numbers. New receipt events include the reference IDs for the private projector. The frozen run predates this event field, so its replay restores the edges from the archived support graph. [Focused tests](/home/lain/reports/lain-deepswe-20261225/citations/python3.log) passed for 296 Python tests, including [recursive citations](../experiments/world-search/observatory/deepswe/test_citations.py) and [observer validation](../experiments/world-search/observatory/deepswe/test_observe_pilot.py). The [context suite](/home/lain/reports/lain-deepswe-20261225/citations/context.log) passed 23 tests and 315 assertions. The stopped SCC journal digest is unchanged.

A useful next test would attach evidence to work the agent already intended to perform and measure the time to verified recovery after a deadline. An assignment should be free to omit a citation, request another result, or revise its strategy. Include a misleading note, a withdrawn source, a multi-level dependency and live unrelated work. Measure whether the policy recovers without repeating a valid check or waiting for the slowest worker.

A compatibility check found that earlier scripted readers expected an exact body without a record ID. The [scripted transport](../experiments/world-search/observatory/deepswe/agenda_transport.clj) now recognizes those older values and still requires exact IDs for scripts that supply one. [Audit matching](../experiments/world-search/observatory/deepswe/audit_finished.py) checks the projected ID whenever present. A [nested handoff](/home/lain/reports/lain-deepswe-20261225/citations/nested1.log) verified the product after two plan revisions. A [concurrent handoff](/home/lain/reports/lain-deepswe-20261225/citations/compat1.log) granted the recipient at 19.863 s while the sender’s tool was pending from 19.295 s to 22.613 s. It used the existing uncited peer note and a scripted delayed result. It verified the product and withdrew the redundant work. [297 Python tests](/home/lain/reports/lain-deepswe-20261225/citations/python4.log) passed after the adjustment.
