# Can a planner recover after the first candidate fails?

The [timing follow-up](2026-12-27-paced.md) uses saved observations from this run. The live result below uses the original policy.

**Yes, on this repair.** [Open the private goal graph](/home/lain/reports/lain-deepswe-20261225/refutation-review-20261227/replay.html). Follow **Right · Backjump** to **Architect · Rejection received**, **Flash plan accepted** and **Late · Rejection received**. The first check failed. The original Flash planner wrote a Lain declaration that selected a different worker. That worker verified a correct patch without repeating the failed command.

## Matched board comparison

[The old actions policy](/home/lain/reports/lain-deepswe-20261225/refutation-review-20261227/previous-orders.jsonl) produced identical offers on the first three recorded boards. On the first board with a rejection, it offered credits to both Architect and Right. The new policy offered only Architect. The other differences were the team and Right's state in the brief and saved state column. [The replay watchdog](/home/lain/reports/lain-deepswe-20261225/refutation-review-20261227/previous-watchdog.json) exited 0 after 38.858 s. The [existing checker](../experiments/world-search/observatory/deepswe/check_watch_query.clj) evaluated each full offer against predeclared expectations. This isolates an avoided grant to the already refuted worker. The earlier policy never ran another model request here, so no counterfactual wall time is available.

## Limits and reproduction

The planner used 19,873 billed tokens across six calls and the replacement worker used 11,612 in one. All six reviews had the smaller JSON grant. The worker received the full 12,288 completion budget and chose `share+submit`. Four later planner answers yielded. The last call ended after proof and never affected the decision. Much of the inference overlapped. Reducing the number of reviews cannot be assumed to save their summed durations. The replacement worker could only commit a fixed expression. Free-form coding remains untested here. The [earlier DeepSWE attempt](2026-12-27-scc-pair.md) remains separate.

[The receipt check](../experiments/world-search/observatory/deepswe/refutation_receipts.py) verifies the original author, private dispatch, scoped rejection, board and timer. [The timing audit](../experiments/world-search/observatory/deepswe/refutation_timing.py) matches the proposed source digest and library to the admitted order, checks rejection delivery and counts repeated commands. [The private renderer](../experiments/world-search/observatory/deepswe/refutation_replay.py) shows the literal verified `plan:attempt` declaration only when it matches the restricted constructor form. General model text remains private. [Firefox](/home/lain/reports/lain-deepswe-20261225/refutation-review-20261227/browser.log) checked the graph and timeline at 1,344 and 390 pixels. [A clean staging audit](/home/lain/reports/lain-deepswe-20261225/refutation-review-20261227/final.log) reproduced this replay and report, the preceding live-review audit and a shared profile restoration. [Evidence hashes](/home/lain/reports/lain-deepswe-20261225/refutation-review-20261227/sources.sha256). No hosted feed or benchmark state changed.

## Result

[Watchdog](/home/lain/reports/lain-deepswe-20261225/refutation-review-20261227/live-watchdog.json) exited 0 without interruption. Service runtime 442.921 s. The [terminal](/home/lain/reports/lain-deepswe-20261225/refutation-review-20261227/live/terminal.json), [audit](/home/lain/reports/lain-deepswe-20261225/refutation-review-20261227/report.json) and [recovery timing](/home/lain/reports/lain-deepswe-20261225/refutation-review-20261227/recovery.json) show one supported backjump, one accepted revision and a verified replacement. The original command never repeated. This is one local case with a controlled start and a real Flash recovery.

| Event | Seconds from start |
| --- | ---: |
| Rejected check | 43.336 |
| Backjump | 44.041 |
| Planner context | 51.209 |
| Flash proposed a replacement | 85.759 |
| Lain scheduled it | 96.049 |
| New worker received the rejection | 96.355 |
| Replacement check passed | 430.249 |
| Verified proof | 432.903 |
| Last provider settlement | 442.406 |
| Solver returned | 442.701 |
| Accounting closed | 442.713 |

All nine grants were used. Two fixture turns were followed by six Flash planner calls and one Flash worker call. Peak two concurrent, 31,485 tokens. The worker used 9,419 completion tokens including 9,404 reasoning tokens in 331.511 s. The planner used 230.123 s of provider time. Four follow-up reviews yielded. The last review retired without applying a decision. A total of 181.529 s of review overlapped the worker. Planner inference occupied 48.594 s outside both worker inference and scheduling.

Union of provider intervals 380.105 s, scheduling 123.020 s, intersection 86.575 s and remaining wall 26.163 s. Time from proof to full settlement 9.810 s. [Ledger closed](/home/lain/reports/lain-deepswe-20261225/refutation-review-20261227/live/refutation/balance.json) with no holds or unresolved calls. [Blazux](/home/lain/reports/lain-deepswe-20261225/refutation-review-20261227/live/after.json) was idle at 543 completions.

At 16:54 CET a separate [offline comparison](/home/lain/reports/lain-deepswe-20261225/refutation-review-20261227/previous.log) started with the [predeclared expectations](/home/lain/reports/lain-deepswe-20261225/refutation-review-20261227/previous-inputs.json) for the earlier actions profile on the identical first four boards. No model or task execution.

## Replacement

At 85.759 s Flash chose `revise`. Its complete declaration was `(define plan (plan:attempt 1 (data:vector "late")))`. The ordinary isolated policy evaluator scheduled only Late at 96.049 s. The new worker received the rejected candidate digest at 96.355 s and a deadline of 986,094 ms. A second planner consultation at 157.454 s showed the accepted declaration and a sampled worker model age of 50,400 ms. The two requests overlapped. These are measurements of actual grants and contexts, independent of the final result.

## Receipt

The [journal](/home/lain/reports/lain-deepswe-20261225/refutation-review-20261227/live/refutation/events.jsonl) records dispatch at 26.663 s and command launch at 27.518 s. The first deadline is 927,518 ms. Check failed at 43.336 s. DDB backjumped at 44.041 s. The next order granted only the planner. Its context at 51.209 s contained both the private opening and the matching candidate rejection, with the original worker paused. The request used JSON object syntax and the stated 1,536 and 1,024 token budgets.

## Protocol

December 27, 16:46 CET. One bounded repair under [watchdog](/home/lain/reports/lain-deepswe-20261225/refutation-review-20261227/live.log) `lain-test-1a6c142d5f8141b08ed4c0ecbbe8cfbf.service`, 4,096 MiB and three CPUs. Active at launch with one [wake](/home/lain/reports/lain-deepswe-20261225/refutation-review-20261227/wake.json) queued. [Blazux](/home/lain/reports/lain-deepswe-20261225/refutation-review-20261227/live/before.json) idle at 536 completions. No benchmark tasks or retries.

The [previous redirection](2026-12-27-live-reviews.md) started from a correct expression. The [new control](../experiments/world-search/observatory/deepswe/refutation_review.py) reuses the wrong `right` worker command and its first submission from [the earlier supervision check](2026-12-27-supervised-flash.md). It strips the previous fallback policy. The repair uses isolated disposable checkouts and only fixed named commands. There is no artificial wait. Every grant after the opening and first submission goes to Flash.

The [evidence combinator](../experiments/world-search/observatory/deepswe/../evidence_edits.lain) composes a per-source edit with a milestone controller. [This policy](../experiments/world-search/observatory/deepswe/../pause_refuted.lain) pauses a fixed hypothesis on fresh refutation. It leaves the next team decision open. [The installer](../experiments/world-search/observatory/deepswe/stage_refutation_review.py) binds the declaration and query together, retaining the shared endpoint and existing live evidence channel. An agent can choose other controllers for repairable work.

[Inputs](/home/lain/reports/lain-deepswe-20261225/refutation-review-20261227/inputs.json) and [launch hashes](/home/lain/reports/lain-deepswe-20261225/refutation-review-20261227/launch.sha256). Runtime `9f8516b`. Up to nine grants including the two fixture turns, four slots, two hours outer wall, 1,179,648 tokens, context 131,072. Temperature 1, thinking on with xhigh effort, 12,288 maximum completion tokens. Short review profile requests 1,536 including a thinking budget of 1,024 and JSON object syntax. Check the actual grants in the trace.

Require a real rejection and selective backjump, a matching planner context and a visible choice that changes the search. Check any replacement on a clean copy. Count repeated rejected work, verification, actual settlement and full elapsed wall. Planner receipt alone is insufficient to establish recovery.
