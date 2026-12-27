# Can a planner respond to a worker setback in time?

**December 27, 12:38 CET. No live planner response reached a worker.** The one local author request ended at the length limit with zero visible characters. The standalone [SCC feedback replay](/home/lain/reports/lain-deepswe-20261225/policy-prefix-20261227/feedback.html) shows all nine earlier rejections and the seven immediate inspection commands. The separate [offline comparison](#what-an-existing-plan-could-do) invited the planner alongside the worker. A shorter live feedback loop is unproven.

## Live result

[Terminal](/home/lain/reports/lain-deepswe-20261225/policy-prefix-20261227/live/terminal.json) · [Request and meter audit](/home/lain/reports/lain-deepswe-20261225/policy-prefix-20261227/audit.json) · [Balance](/home/lain/reports/lain-deepswe-20261225/policy-prefix-20261227/live/window/balance.json) · [Watchdog receipt](/home/lain/reports/lain-deepswe-20261225/policy-prefix-20261227/watchdog.json) · [Evidence pins](/home/lain/reports/lain-deepswe-20261225/policy-prefix-20261227/sources.sha256)

The author request began at 15.487 s and context was ready at 16.003 s. The reply arrived at 980.613 s. Reservation to settlement took 964.391 s. The account closed at 980.8005 s, including 16.409 s outside the reservation. The service took 980.940 s. The model consumed 2,668 prompt and 32,768 completion tokens, all completion tokens classified as reasoning. A normal service exit confirms clean execution of the diagnostic. The policy test failed. There was no proposed source, worker, revision, proof or speed comparison.

The prompt included both the historical snapshot in the assignment and the current one-call author envelope with the active checkpoint policy. The [standard briefing](../experiments/world-search/observatory/flash/revision.lain) requested a complete policy. This is a more demanding request than selecting a continuation or giving a worker short advice. The [manual](../experiments/world-search/observatory/window.txt) also describes direct starts even though this driver cannot execute them. The experiment cannot determine why Flash ran out of tokens. It does show the risk of making a full policy rewrite a prerequisite for each response.

The audit matched the request and response traces, metered stream, prompt projection, one grant, supply and charge records. The [before](/home/lain/reports/lain-deepswe-20261225/policy-prefix-20261227/live/before.json) and [after](/home/lain/reports/lain-deepswe-20261225/policy-prefix-20261227/live/after.json) checks showed an idle provider and a change of one completed request. All four slots were idle on close, with zero held or unresolved usage in the new account. No retry or benchmark. The two unresolved calls of the stopped SCC account remain separate.

## Launch checkpoint

December 27, 12:21 CET. [One local call](/home/lain/reports/lain-deepswe-20261225/policy-prefix-20261227/watchdog.log) to qwen3.8-flash-next began under a 4,096 MiB, three-CPU watchdog. The model service runs separately. The [driver](../experiments/world-search/observatory/deepswe/policy_prefix.py) supplied the [first public invalid action](/home/lain/reports/lain-deepswe-20261225/policy-prefix-20261227/live/prefix.json) from [the stopped SCC assignment](2026-12-27-scc-pair.md). It included the worker names, readiness, recent durations, time and budget. No code, worker output, task instructions, future actions or access to the benchmark. A rejected action means the command never ran. It does not refute the underlying hypothesis.

The request used the [window profile](../experiments/world-search/observatory/portfolios/window.toml) and the standard metered Lain author port. The client trace shows a 2,668-token prompt, 131,072 context, temperature 1, thinking on with xhigh effort and 32,768 completion tokens. This overrides the local default of 12,288 to match SCC. One author grant, four available slots and no workers. The [manual](../experiments/world-search/observatory/window.txt) includes an optional worked example. Selection of that example would show reuse. The five earlier [opening attempts](2026-12-26-measured-opening.md) used different inputs, instructions and budgets.

[Launch hashes](/home/lain/reports/lain-deepswe-20261225/policy-prefix-20261227/launch.sha256). Workspace base `55e2c888b9c5ddcfd344da0d9bb95767b8db8915` with local work and embedded cells `9f8516b3706a2eaa6b1f8816fc4395dc9ff4af16`. The test asks whether Flash returns an evaluable policy and how soon it could change an offer. A usable plan alone cannot show shorter worker feedback. That requires an observed planner response delivered to a worker, the next action and its verification. Count waiting for the response and observe when its slot actually retires.

## Observed worker feedback in SCC

The [read-only audit](../experiments/world-search/observatory/deepswe/audit_policy_prefix.py) matched 76 archived provider requests to the task journal. For all nine invalid actions, it retrieved the diagnostic from the worker’s own memory and found its exact text as the final user message in that worker’s next request. The public timeline contained the event kind and source. **The planner made only its opening request. None of the nine events produced a planner follow-up.** There was also no candidate verification or DDB backjump. Public knowledge of an invalid action is distinct from a refutation.

[Observed intervals and five policy inputs](/home/lain/reports/lain-deepswe-20261225/policy-prefix-20261227/archive-checked.json). Start is the diagnostic’s time on the task journal clock. Each other column is seconds since that diagnostic on the same clock. The off-policy comparison uses the unmodified board clocks. Event timestamps and board elapsed time have different origins.

| Event | Worker | Start | Order | Context | Reply | Command launched | Next action |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- |
| 2 | Tool | 1039.287 | 2.620 | 3.214 | 33.559 | 34.202 | Inspect |
| 3 | Late | 3669.686 | 2.604 | 5.909 | 170.081 | 176.003 | Inspect |
| 4 | Late | 5674.445 | 2.734 | 6.584 | 366.705 | 370.487 | Inspect |
| 5 | Tool | 5926.798 | 2.745 | 5.846 | 995.785 | 999.474 | Inspect |
| 6 | Late | 8288.117 | 3.173 | 7.584 | 229.133 | 233.309 | Inspect |
| 7 | Tool | 9163.343 | 3.164 | 6.589 | 1128.971 | — | Invalid again |
| 8 | Late | 9365.624 | 3.417 | 8.069 | 588.685 | 593.129 | Inspect |
| 9 | Tool | 10294.752 | 6.053 | 9.548 | 485.192 | 489.829 | Inspect |
| 10 | Late | 10492.786 | 3.277 | 8.038 | — | No reply before timeout |

Median context delivery was 6.589 s over nine requests. Eight replies took a median 425.949 s. The seven immediate inspection commands launched after a median 370.487 s. These medians have different denominators. Event 7 led to event 9, so the subsequent inspection counts once. The last interval is censored at timeout. Intervals overlap across workers. An inspection alone provides no measure of repair quality.

The live [concurrent review](2026-12-27-concurrent-feedback.md) on a separate local repair showed delivery within 2.091 s of a DDB refutation to both participants, then a worker command at 79.449 s from the failed check. The planner answer arrived after proof and was discarded. Four [previous live reviews](2026-12-27-plan-transfer.md#where-the-feedback-loop-stalls) did change a subsequent scripted assignment, averaging 194.940 s waiting for the reply. A fifth expired. These are different protocols. They motivate measuring separate intervals from evidence to planner, planner to accepted revision, revision to worker action, proof and release.

## Where the time went

[Open the indexed private replay](/home/lain/reports/lain-deepswe-20261225/policy-prefix-20261227/feedback.html) · [Metered intervals](/home/lain/reports/lain-deepswe-20261225/policy-prefix-20261227/archive-metered.json) · [Desktop and mobile checks](/home/lain/reports/lain-deepswe-20261225/policy-prefix-20261227/browser.log)

The audit encoded each request with the archived model settings and matched its hash to a unique meter count and reservation. In the seven cases where the next action was an inspection, the **median of individual ratios** of provider reservation time to diagnostic-to-launch time was 97.07% (range 88.43% to 99.03%). For example, the first diagnostic preceded the next command by 34.202 s, of which 30.246 s were spent with a provider reservation. This measures a held slot, including any service-side waiting. It does not isolate decoding. The 1,122.183 s reservation that ended in another invalid response is excluded from that ratio, as is the unsettled request. No claim follows about whether any particular worker needed a second opinion.

The standalone copy preserves all 592 events of the private SCC Observatory graph. A new index links the rejection, delivered context, reply and command. All 33 links selected their intended events at 1,344 and 390 px. The original website and replay are unchanged. The separate local author call adds no event to the SCC timeline.

## What an existing plan could do

A separate [hand-written Lain policy](../experiments/world-search/observatory/deepswe/prefix_control.lain) reacts to a new invalid action without waiting for a worker to request help. It gives the affected worker a short correction, offers the planner a simultaneous review, and returns to the available team after ten seconds. These are control settings chosen for this comparison. The agent can define other triggers, intervals and allocations.

The [isolated evaluator](../experiments/world-search/observatory/deepswe/check_policy_prefix.clj) used the window library and the normal continuation transition. The candidate input was null. Only the control ran. [Proposals and timings](/home/lain/reports/lain-deepswe-20261225/policy-prefix-20261227/replay.json) · [Watchdog](/home/lain/reports/lain-deepswe-20261225/policy-prefix-20261227/replay-watchdog.json)

| Recorded turn | Actual grant | Control offer | Isolated evaluation |
| --- | --- | --- | ---: |
| 23, before rejection | Tool | Tool | 6.438 s, first evaluation |
| 26, first rejection | Tool | Tool and architect, corrective brief and 10 s alarm | 2.078 s |
| 29, 34.329 s later | Tool | Tool without the correction | 1.863 s |

The replay uses recorded readiness and clocks. At the rejection, Late already had a pending tool. Left and Right were outside the direct team. The offer diverges at turn 26. The next recorded observation carries no pending architect and arrives after the proposed alarm. It tests the continuation on that observation only. The control did not issue a grant, fire a real timer or deliver a message. The 2.078 s is local evaluation time, not live feedback latency. The evaluator's separate candidate and expanded-readiness paths were not exercised.

The priority is to shorten the time from new evidence to a useful change in worker behavior. Existing Lain continuations can act immediately while the planner considers a revision. A bounded planning decision can keep, redirect or stop work, with arbitrary new Lain still available. Demonstration requires a live planner decision that changes a real worker’s next action, plus verification and release timing against an independent continuation. This diagnostic leaves that gate open.

The auditor accepts the saved SCC task journal and `--receipt ROOT/live` under the evaluation Python with `PYTHONPATH=.:..` from the Observatory's `deepswe` directory. [ROOT](/home/lain/reports/lain-deepswe-20261225/policy-prefix-20261227) is private. All 731 frozen SCC inputs matched. No changes were made to the original solver, scheduler, model configuration, account or kernel.
