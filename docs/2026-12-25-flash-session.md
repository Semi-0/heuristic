# Flash through the shared solve interface

## Final result

December 25, 14:47 CET. **Six deliveries out of six within two hours. Zero agent-authored allocation revisions took effect.** Construct and integrate solved all six under the initial Lain rule, with an allocation author running alongside them. The accepted program in the earlier scripted test establishes that a revision can change grants. The live comparison leaves the benefit of that behavior open.

[Private replay](https://100.83.165.122:8451/#session) · [Per-assignment CSV](/home/lain/reports/lain-flash-port-20261225/times.csv) · [Full audit](/home/lain/reports/lain-flash-port-20261225/verified.json) · [Timing and authors](/home/lain/reports/lain-flash-port-20261225/summary.json)

All times are seconds from the assignment start. Setup ends at first dispatch. First is the first public pass anywhere. Selected is the first public pass of the submitted bytes by the winning worker. Submit marks its explicit ready reply. Freeze includes planning, the author, other concurrent exploration, tools, checks, scheduling, synchronization, cancellation and final public rechecking. Graded adds cleanup, independent grading and the driver's trace check. The two check columns count passed cases across the four groups. There were no failed cases on any submitted version.

| Block | Winner | Public | Held out | Setup | First | Selected | Submit | Freeze | Graded |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Aplenty 1 | Construct | 16/16 | 148/148 | 19.65 | 292.51 | 292.51 | 313.48 | 314.72 | 314.90 |
| Snailfish 1 | Integrate | 12/12 | 144/144 | 3.69 | 149.95 | 149.95 | 156.90 | 158.04 | 158.57 |
| Almanac 1 | Integrate | 8/8 | 184/184 | 3.66 | 246.12 | 311.57 | 334.19 | 335.32 | 335.46 |
| Aplenty 2 | Construct | 16/16 | 148/148 | 3.76 | 180.65 | 521.10 | 560.79 | 561.89 | 562.08 |
| Snailfish 2 | Integrate | 12/12 | 144/144 | 3.68 | 358.45 | 358.45 | 487.62 | 488.75 | 489.46 |
| Almanac 2 | Integrate | 8/8 | 184/184 | 3.70 | 272.12 | 272.12 | 380.30 | 381.51 | 381.73 |

### Matched deliveries

Each row matches project and repetition on deliveries by both arms. Speedup is the geometric mean of baseline time divided by session time through freeze. The new session delivered all six. Time sums only cover the matches in each row.

| Baseline | Baseline delivered | Session wins / matches | Baseline s | Session s | Speedup |
| --- | ---: | ---: | ---: | ---: | ---: |
| Historical Heuristic | 4/6 | 4/4 | 8,983.63 | 1,363.62 | 6.713× |
| Historical Autolith | 4/6 | 1/4 | 1,703.14 | 1,746.87 | 0.949× |
| Fixed pair | 6/6 | 3/6 | 2,301.40 | 2,240.23 | 1.041× |
| Four slots | 6/6 | 2/6 | 2,621.69 | 2,240.23 | 1.082× |
| Eight slots | 5/6 | 3/5 | 2,277.97 | 2,082.19 | 1.010× |

Heuristic's four shared successes cover Snailfish and Almanac twice each. Both Aplenty trials remain in the resolution denominator. Autolith won three of the four shared deliveries. Including grading yields 1.041× versus the pair, 1.082× versus four and 1.010× versus eight. The historical Heuristic and Autolith records lack a separate comparable grading clock. The [earlier slot study](2026-12-25-flash-slots.md#final-results) and the [pinned controls](#research-question-and-controls) describe budget and design differences. These are three projects repeated twice with different sampled trajectories. This small, historical comparison cannot isolate a strategy effect.

### What the author did

December 25 follow-up. The [saved requests](/home/lain/reports/lain-context-runner-20261225/verify_author.py) show that the author was told how to request another turn and write an adaptive rule on all eight calls. None showed the incumbent program or explicitly explained replacement. The [driver](../experiments/world-search/observatory/flash/pilot_projects.py) offered a direct revision instruction only after acceptance, which never happened. Both extra turns came from the [fallback](../experiments/world-search/observatory/flash/authored.lain). Both [correction boards](/home/lain/reports/lain-context-runner-20261225/author.json) still showed zero rejections and one public pass. The driver took its board before the rejection, supplied a fresh board to the fallback order and reused the older board in the request. The [offline follow-up](2026-12-25-context.md) tests explicit replacement and post-order counters. It cannot establish how the original model understood the prompt.

| Block | Calls | Consumed | Author calls | Rejected | Policy s | Feedback seen / logged | Backjumps |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Aplenty 1 | 15 | 13 | 1 | 0 | 32.20 | 13/13 | 3 |
| Snailfish 1 | 9 | 7 | 1 | 0 | 19.17 | 7/7 | 1 |
| Almanac 1 | 21 | 19 | 1 | 0 | 37.98 | 19/19 | 5 |
| Aplenty 2 | 39 | 37 | 2 | 1 | 73.01 | 38/38 | 7 |
| Snailfish 2 | 12 | 11 | 2 | 2 | 41.69 | 11/12 | 2 |
| Almanac 2 | 12 | 10 | 1 | 0 | 32.93 | 10/10 | 2 |

Five of eight author calls remained in flight at verification. On Aplenty 2 and Snailfish 2 the initial author used all 8,192 completion tokens for reasoning and returned no program. Snailfish 2's second reply was a directory listing expression, missing the required allocation definitions. The three invalid inputs each produced the generic diagnostic `Unknown world cell`. No order deployed an authored program. The [author system prompt](../experiments/world-search/observatory/flash/architect.md) asked for a policy. Its next message also contained the solver's instruction to submit a ready reply. That conflict merits a controlled test. The traces establish the conflict and failed outputs, without establishing why the author generated them.

All 137 scheduled orders left at least one of four slots unused. Three additional orders were rejected. Peak outstanding calls and sampled provider concurrency were three on every assignment. There were no mid-solve withdrawals or replacements. The verified proof cancelled 11 outstanding leases, five author and six solver. All 11 transport error records occurred during final verification, before the driver logged selection. The [reconciliation](/home/lain/reports/lain-flash-port-20261225/summarize_session.py) matched their exact leases to the proof cancellation set. All 97 consumed responses returned HTTP 200 and reported 667,685 total tokens. Cancelled usage is unknown.

All 88 solver feedback messages and 10 of 11 author messages reached a subsequent prompt. The final rejection on Snailfish 2 had no later author turn. [Prompt sizes](/home/lain/reports/lain-flash-port-20261225/session-context.json) peaked at 43,941 serialized characters and 16,019 reported prompt tokens. No trim fired. The journal includes 85 shell commands, 124 check receipts and 20 backjumps. These assignments used parallel solution attempts and parallel checks. The adaptive diagnostic probe policy was inactive.

### Where the seconds went

The [campaign](/home/lain/reports/lain-flash-port-20261225/run/terminal.json) ran from 14:00:50 to 14:43:52 CET. Wall time was **2,581.76 s** including 339.08 s cooling, 2,242.19 s across graded assignments and 0.49 s between phases. The assignments reached freeze in 2,240.23 s in total. Setup took 38.12 s. Allocation callbacks occupied 226.41 s and other policy work 10.57 s. Of 217.49 post-setup policy seconds, 216.39 overlapped open model requests. Overlap can still delay a particular worker. The longest response trace to driver interval was 1.46 s.

Author and solver transports overlapped for 2,145.68 s. Two solver transports overlapped for 1,995.11 s. Pending tool intervals overlapped each other for 6.60 s. Open dispatches occupied 6,382.52 client slot-seconds, leaving 2,574.07 unused through closure including setup. These intervals include waiting and cannot measure GPU utilization. No provider queue or preemption appeared in the two-second samples.

The winning public pass to freeze took 334.53 s across six submissions. Four extra model turns used 36.83 s. The six final submission calls alone took **260.17 s**. Snailfish 2 and Almanac 2 spent 122.56 and 106.13 s on their final ready replies, with 2,461 and 2,107 reported reasoning tokens respectively. All six workers received the pass instruction. [Earlier handoff delays](#where-time-went-after-a-public-pass) were mostly in additional calls. This run points to a different cost in the final submission call itself.

### Completion evidence

The [wrapper](/home/lain/reports/lain-flash-port-20261225/finished.json), watchdog `a1f27cf91a814c2395f91b32acc44df8` (receipt expired) and [launcher](/home/lain/reports/lain-flash-port-20261225/launch.log) reported a clean exit with no interruption. All 406 frozen source hashes passed. The [audit](../experiments/world-search/observatory/flash/audit_session.py) checked all six frozen package hashes, selected public receipts, independent grade records, request settings, feedback histories, proof tickets, leases and matched controls. This was read-only. No model or grader reran. The original four-sequence container remained running on the loopback binding and returned HTTP 200. No provider swap or restoration was needed.

The independently rebuilt replay matched the [served JSON](/home/lain/reports/lain-flash-port-20261225/view/final/served.json) except publication time. [Firefox](/home/lain/reports/lain-flash-port-20261225/view/final/browser.log) checked all 30 served rows including the six new grades, timestamps, lane counts, selection, replay and mobile width. The earlier scheduler admission was still queued after completion. The active thread detected the launcher exit directly. Queue diagnostics showed a separate task with an ambiguous acknowledgement. No second wake or queue repair was attempted.

The comparison used a frozen source copy. Local replay checks and a low-priority, single-processor [OpenSession test suite](/home/lain/reports/lain-continuation-runner-20261225/repl.log) ran on the same host during parts of the campaign. They issued no model requests. Their performance impact is unmeasured, so small timing differences deserve caution.

## Live checkpoint

The [final result](#final-result) supersedes this launch checkpoint.

The [Meshnet graph](https://100.83.165.122:8451/#session) shows worker lanes, grants, withdrawals, public checks and backjumps. Its [publisher](../experiments/world-search/observatory/flash/observe.py) refreshes every four seconds while active. It omits source, prompts, shell contents and private cases. [Firefox](/home/lain/reports/lain-flash-port-20261225/view/browser.log) verified the live graph, allocation replay, mobile width and navigation. The [scheduler receipt](/home/lain/reports/lain-flash-port-20261225/wake.json) confirms a single completion check for this job.

December 25, 14:01 CET. One authorized six-assignment campaign started under `lain-test-a1f27cf91a814c2395f91b32acc44df8.service`. The [watchdog launcher](/home/lain/reports/lain-flash-port-20261225/launch.log) used the original four-slot provider. The [plan](/home/lain/reports/lain-flash-port-20261225/run/plan.json) covers Aplenty, Snailfish and Almanac twice in the historical order. Aplenty began after the first cooling interval. The first three [requests](/home/lain/reports/lain-flash-port-20261225/run/model-traces) matched the [journal](/home/lain/reports/lain-flash-port-20261225/run/1-aplenty-session/events.jsonl) and the model settings below. Construct, integrate and architect started at 19.647, 19.649 and 19.649 seconds. The solver was already acting while the author worked. Grading and matched timing remain open. [Completion check](/home/lain/reports/lain-flash-port-20261225/wake.json).

## Replay the submission interval

December 25, 14:32 CET. Open [agent allocation](https://100.83.165.122:8451/#session) or the [slot comparison](https://100.83.165.122:8451/#slots). Click a time above the graph to jump to the first public pass, the public pass on the selected revision, the winning submission or the independent grade. **Latest event** returns to the end of the selected assignment. The graph shows the active allocation revision, last order budget, worker lanes and selected path. Rewinding hides later milestones and decisions in the graph. The assignment table retains the campaign snapshot.

The [viewer](../experiments/world-search/observatory/flash/view.html) reads only the existing redacted events. It clears the current pass on an edit and counts model calls before the submission call and shell commands between pass and submission. A later exact reversion could make the displayed pass later than the private audit's earliest pass of identical bytes. The private audit can use digests. The replay has no digests. The public goal proof and independent grade remain separate.

The [Firefox check](/home/lain/reports/lain-flash-port-20261225/view/milestones/final-browser.log) matched all four timestamps and both extra action counts to the private timing audit for all 24 historical assignments and the scripted session. It checked the selected path, lane connections, rewind, return to latest event and widths from 320 to 1,250 pixels. [Eight-slot replay](/home/lain/reports/lain-flash-port-20261225/view/milestones/slots.png) · [Scripted mobile replay](/home/lain/reports/lain-flash-port-20261225/view/milestones/session-mobile.png). A separate fetch of the [privately served HTML](/home/lain/reports/lain-flash-port-20261225/view/milestones/served.html) matched the browser fixture byte for byte. Only the HTML changed. No live assignment results entered this browser test.

## Context and agent turns

The [pinned Flash driver](/home/lain/reports/lain-flash-port-20261225/source/experiments/world-search/observatory/flash/pilot_projects.py) maintains a separate chat per role. At feedback time it drops messages 3 and 4 repeatedly while the JSON serialization exceeds 108,000 characters and more than four messages remain. It retains the system and task messages, without summarization or a hard token limit. A solver receives its own shell output, checks and time remaining. The author receives a fresh board when granted a turn. Proof state, the lease ledger, checkout and public result cache survive a chat trim. The public graph shows worker activity rather than a full decomposition into program modules.

December 25, 14:08 CET. [Three offline controls](../experiments/world-search/observatory/flash/test_context.py) checked repeated removal, oversized short conversations and the author's extra board message. The [viewer](../experiments/world-search/observatory/flash/observe.py) now accepts compaction events and exposes only the time, role and kind. [Firefox](/home/lain/reports/lain-flash-port-20261225/view/trim/browser.log) verified the counter and replay label with a synthetic event. Only the publisher changed after launch. These tests do not establish that a live worker reached the threshold.

## Historical context pressure

The [archive audit](/home/lain/reports/lain-flash-port-20261225/archived_context.py) checked the pinned trim rule in both earlier drivers, counted journal events and joined every model request to its serialized trace by ID. [Per-assignment counts](/home/lain/reports/lain-flash-port-20261225/archived-context.json) cover only the completed historical arms. Each ran three projects twice.

| Arm | Trims | Requests traced | Largest message array in JSON characters | Responses with prompt usage | Largest reported prompt in tokens |
| --- | ---: | ---: | ---: | ---: | ---: |
| Adaptive | 0 | 193 | 57,926 | 187 | 17,395 |
| Fixed pair | 0 | 116 | 54,008 | 110 | 17,553 |
| Four slots | 0 | 191 | 45,309 | 174 | 16,916 |
| Eight slots | 0 | 308 | 39,983 | 266 | 14,273 |

Across 24 assignments, no worker triggered the 108,000-character rule. The largest of 808 outgoing arrays was 54% of that threshold. Token maxima cover 737 calls with reported usage. Character and token maxima can come from different calls. These observations cannot establish which details a model used or whether the current campaign triggered trimming. Keeping the same history rule removes one change from the allocation comparison.

In the November 26 live Heuristic recall test with a policy-selected dependency index, an authored policy retrieved the right values and their origins. The first prompt shrank from 2,923 to 1,396 tokens. Setup, retrieval and answer together cost 9,079 tokens against 3,076 for full history. A [separate overlapping test](2026-11-26-dependency-context.md#final-measured-comparison-with-callable-feedback) saved tokens but lost two provenance points. Both were small tasks outside this benchmark. The [next milestone](PLAN.md#context-selection-after-the-flash-comparison) measures the entire solve and checks the evidence that survives.

## Auditing context and grants

The [read-only audit](../experiments/world-search/observatory/flash/audit_session.py) matched all 25 requests in the [scripted fixtures](/home/lain/reports/lain-flash-port-20261225/audit-preflight.json) to their grants. The authored fixture accepted one revision, then issued six grants under that revision. Six of seven feedback entries reached a subsequent prompt. The author had no later turn for its acknowledgement. [Eleven focused tests](/home/lain/reports/lain-flash-port-20261225/audit-tests-2.log) passed. These checks cover saved fixtures only.

The [handoff](/home/lain/reports/lain-flash-port-20261225/NEXT.md) records the audit commands and the next offline context milestone.

## Where time went after a public pass

The [historical timing audit](/home/lain/reports/lain-flash-port-20261225/archived_timing.py) matched 808 requests to the two earlier archives. It used the [transport timestamps](../src/lain_harness/model_trace.clj) and [journal intervals](../experiments/world-search/observatory/flash/solve_timing.py). The [saved breakdown](/home/lain/reports/lain-flash-port-20261225/archived-timing.json) contains no missing requests or unterminated traces. These are measurements of earlier campaigns.

For each assignment, locate the first public pass of the **eventually submitted files by the submitting worker**. Check the actual next serialized prompt for that worker against the feedback event. In all 24 assignments it included the pass and explicit instruction to submit. Eight workers submitted on the very next turn. The other 16 took 54 additional model turns and issued 51 shell commands in total before the submission turns. No subsequent checkout observation showed a change to the submitted files in those intervals.

| Historical arm | Submitted immediately, out of six | Additional model turns | Additional model transport, s | First public pass on any branch matched submitted bytes, out of six |
| --- | ---: | ---: | ---: | ---: |
| Adaptive | 2 | 19 | 726.01 | 1 |
| Fixed pair | 2 | 17 | 323.54 | 3 |
| Four slots | 2 | 6 | 61.13 | 2 |
| Eight slots | 2 | 12 | 435.62 | 4 |

The following split holds the [five matched slot deliveries](2026-12-25-flash-slots.md#time-from-passing-checks-to-submission) fixed. It counts only the submitting role between its selected public pass and freeze. A transport interval starts with the request record and ends with the response record. This includes client and server overhead. Other roles may still have been active.

| Disjoint seconds within handoff | Four slots | Eight slots |
| --- | ---: | ---: |
| Pass to first dispatch event | 0.003 | 0.002 |
| Additional calls before the submission call | 61.129 | 427.767 |
| Submission call itself | 21.052 | 39.675 |
| Remaining time from dispatch to explicit submission, including tools and scheduling | 1.334 | 1.569 |
| Explicit submission to freeze | 3.074 | 3.244 |
| Total handoff | 86.592 | 472.258 |

The additional calls account for 366.64 s of the 400.29 s difference through grading (91.6%). The first Almanac pair alone contributed 299.93 s of this additional call time difference. These are observed intervals. Slot count, model variability and independent checking could all affect them.

The submitted version is known only in hindsight. First public success on any branch matched the submission in 10 of 24 assignments. Two of those ten failed independent grading on Snailfish, in the [adaptive](/home/lain/reports/lain-flash-ddb-20261225/run/1-snailfish-adaptive/result.json) and [eight-slot](/home/lain/reports/lain-flash-slots-20261225-finish/run/1-snailfish-slots8/result.json) arms. The other 14 first passes differed from the submission and lack a corresponding independent grade in this analysis. Keep the explicit submission and independent checks. A context policy should distinguish a current public pass, outstanding evidence and an already verified objective.

## Clock and receipt controls

The [audit](../experiments/world-search/observatory/flash/audit_session.py) now checks each receipt against a pending request by the same role for that exact candidate and port. It reconciles the selected receipts with frozen public grades, and reports changes of solver membership separately from accepted source revisions. In the [scripted authored solve](/home/lain/reports/lain-flash-port-20261225/audit-timeline-fixture.json), six grants followed the revision, two went to a solver outside the original pair and the solver team changed once.

The [timeline](../experiments/world-search/observatory/flash/solve_timing.py) partitions elapsed time through grading into setup, solver or author transport including their intersection, pending tools without a model, policy work with neither, remaining time, shutdown, final public grading and the interval after freeze. Pending tool intervals include receipt processing. Separate overlap counters must never be added to wall time. Response trace to driver delay includes time until the driver consumes the batch. It can exceed the bridge's internal queue measurement. These measurements do not identify GPU execution time.

[Seventeen focused tests](/home/lain/reports/lain-flash-port-20261225/audit-timeline-tests-3.log) passed. They cover overlap, late and missing transport records, an impossible completion timestamp, a competing earlier pass, repeated receipts and altered result totals. The initial swapped-role mutation hit a candidate mismatch first. A duplicate receipt for the same role and candidate now isolates the pending-request check. The audit ran against saved fixtures and historical data only.

## Research question and controls

Can agents revise Lain allocation policies during a solve and improve time to verified submission while maintaining or improving resolution? The [shared interface](../experiments/world-search/observatory/solve_session.py) accepts Lain source. The [Flash driver](../experiments/world-search/observatory/flash/pilot_projects.py) supplies observations, isolated files and shell effects. The [initial policy](../experiments/world-search/observatory/flash/authored.lain) starts a pair alongside an [author](../experiments/world-search/observatory/flash/architect.md). A valid source can choose its own continuation and offer itself another turn. If the starting rule receives invalid code it allows one correction. The log distinguishes model replies, accepted programs and grants. An accepted author can keep the starting team.

The [snapshot](/home/lain/reports/lain-flash-port-20261225/source.sha256) includes local changes after Heuristic `55e2c88`. Runtime `9f8516b`, Wired `a0ee540` and the existing four-sequence Blazux deployment were checked. No kernel changes. The model is qwen3.8-flash-next, snapshot `fc694b54fb0174e0913e6adf86691ef85a4ead47-fp8hybrid`. Temperature 1.0, thinking enabled, xhigh and 8,192 completion tokens per call match the [slot comparison](2026-12-25-flash-slots.md#final-results). The new ledger allows 512 total calls per assignment including author turns. The historical comparison did not have this additional limit. The benchmark uses its pinned 7,200 s team clock including planning and public rechecking. A clean delivery needs explicit submission within that clock and all public and held-out groups passing. Show independent grading separately. Cooling between assignments is reported outside solve time. No automatic retries.

Compare the same blocks with the historical fixed pair, slots4, slots8, Heuristic and Autolith. Compute the geometric mean of paired time ratios only where both delivered. Keep every attempted block in the resolution accounting. The six blocks cover three unique projects. Historical arms differ in planning, tools and launch order. This test cannot establish general superiority or isolate the effect of worker count.

## Offline controls

The [pinned preflight](/home/lain/reports/lain-flash-port-20261225/preflight.log) used a loopback streaming fixture, real shell isolation and a scripted marker verifier. It never contacted Blazux. The shared driver and 24-turn budget produced the following results on the same controlled task. These times include different compiler startup costs and are unsuitable for speed comparisons.

| Lain source | Distinct solvers | Calls including author | Accepted revisions | Backjumps | Verified |
| --- | ---: | ---: | ---: | ---: | --- |
| [Pair](../experiments/world-search/observatory/flash/pair.lain) | 2 | 6 | 0 | 1 | Yes |
| [Expansion](../experiments/world-search/observatory/flash/expand.lain) | 4 | 10 | 0 | 1 | Yes |
| [Authored](../experiments/world-search/observatory/flash/authored.lain) | 3 | 9 | 1 | 1 | Yes |

The [port control](../experiments/world-search/observatory/flash/test_port.py) also exercised rejection, continued independent work, retirement, suppression of a late payload, turn exhaustion and a two-premise OpenSession verdict. The [original controlled preflight](/home/lain/reports/lain-flash-port-20261225/reference.log) passed both ceilings and its probe choices. During development the first bridge compile had an unmatched delimiter, the first port test missed a module import and one fixture replaced the public checkout cases. Those were corrected before pinning. [Earlier controlled logs](/home/lain/reports/lain-flash-port-20261225) remain separate from provider evidence.
