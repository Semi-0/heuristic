# Time spent applying the Lain supervisor

[A later scheduling check](2026-12-27-deferred-review.md) uses these 14 offers as regression cases and exercises the last worker's deadline while a slot is occupied.

December 27, 2026. **Applying the supervisor to 14 fixed boards took 45.789 s instead of 105.491 s** with common preparation, policy opening and validation included. That is a 56.6% reduction in this offline sequence. The first worker result took 4.145 s to process instead of 7.694 s. Opening the prepared policy cost an additional 0.859 s. All 14 validated offers matched, as did a separate set of 24 archived decisions.

[Inspect the controlled interruption](/home/lain/reports/lain-deepswe-20261225/offer-cost-20261227/view/replay.html) · [Inspect the guarded order](/home/lain/reports/lain-deepswe-20261225/offer-cost-20261227/view/layout/replay.html#event-3) · [Compare every timing](/home/lain/reports/lain-deepswe-20261225/offer-cost-20261227/compared.json)

## Where the feedback time went

Select a receiving context in the private graph. The view links back to the original tool result, backjump or posted note. A later context that still includes the same evidence shows its age and links to the first delivery for that recipient. A retired reply links to the exact earlier request context. No action is credited to a discarded reply.

| Archived interval | First delivery | Inside allocation | Of which offer policy | Outside allocation |
| --- | ---: | ---: | ---: | ---: |
| [Early Flash, output to worker](/home/lain/reports/lain-deepswe-20261225/feedback-cost-20261227/flash.html#event-19) | 5.440 s | 4.668 s | 3.925 s | 0.772 s |
| [Early Flash, same exit to planner](/home/lain/reports/lain-deepswe-20261225/feedback-cost-20261227/flash.html#event-23) | 61.092 s | 14.899 s | 13.220 s | 46.193 s |
| [Backjump to planner](/home/lain/reports/lain-deepswe-20261225/feedback-cost-20261227/backjump.html#event-27) | 7.168 s | 6.556 s | 5.944 s | 0.612 s |
| [Same backjump to replacement worker](/home/lain/reports/lain-deepswe-20261225/feedback-cost-20261227/backjump.html#event-32) | 52.314 s | 16.510 s | 14.332 s | 35.804 s |
| [Controlled interrupt, planner note to worker](/home/lain/reports/lain-deepswe-20261225/feedback-cost-20261227/interrupt.html#event-38) | 13.836 s | 12.708 s | 11.006 s | 1.128 s |

All rows use the original policies. The first two share one output, and the next two share one backjump. The offer column is part of allocation. Never sum the rows to estimate wall time. A delivery means the evidence was in context. The records alone cannot identify which evidence caused a model decision.

**Why optimizing decisions alone has limits.** [The clock intersection](/home/lain/reports/lain-deepswe-20261225/feedback-cost-20261227/intervals.json) shows that the worker's model call was in flight for 55.635 s of the 61.092 s before planner delivery, including 10.231 s of overlapping allocation work. That leaves only 4.668 s of allocation outside provider calls in this interval. [A second review](/home/lain/reports/lain-deepswe-20261225/feedback-cost-20261227/flash.html#event-30) saw the same exit at age 166.451 s. [The reply retired](/home/lain/reports/lain-deepswe-20261225/feedback-cost-20261227/flash.html#event-44) 37.095 s after that context. The [older Flash sessions](2026-12-27-early-opening.md) used the periodic review policy.

The [refutation run](2026-12-27-refutation-review.md) used a scripted opening followed by live Flash calls. The planner's 34.068 s in inference, 16.510 s in allocation and 1.736 s in other elapsed time account for all 52.314 s through replacement context. No provider interval overlapped either decision. In contrast, [the controlled interrupt](2026-12-27-interrupt.md) used scripted replies and two allocation decisions to withdraw and replace a turn. These different paths warrant separate measurements on a real assignment.

[The older SCC projection](/home/lain/reports/lain-deepswe-20261225/feedback-cost-20261227/timings.json) linked all 66 outputs to first worker contexts. Median delivery took 4.833 s, maximum 9.700 s. The median time in allocation during those intervals was 1.130 s. There were 1,341 additional inclusions of earlier results. Those are repeated references in requests and do not imply repeated commands. No offer duration was available. The old timeout and incomplete accounting stand. There is no new grade.

## Scope and clocks

Two fresh processes each used two CPUs, a 3,072 MiB watchdog limit and an 896 MiB JVM heap. Each opened one installed policy and evaluated the same boards in the same order. The original process ran first. Times are elapsed seconds. The rows overlap, so use the total corresponding to the boundary of interest.

| Measured interval | Original | Prepared |
| --- | ---: | ---: |
| Shared compiler and allocator preparation | 1.464 | 1.520 |
| Open offer policy | 4.873 | 5.732 |
| Launch decision | 9.757 | 5.789 |
| First result decision | 7.694 | 4.145 |
| Open policy and process launch and first result | 22.324 | 15.666 |
| Repeat the first result | 7.665 | 2.503 |
| Accept a guarded request for one worker | 9.820 | 5.162 |
| Reassign the slot | 10.226 | 5.557 |
| Return to the first result after other inputs | 7.551 | 2.452 |
| Transform all 14 offers | 99.150 | 38.532 |
| Prepare, open and finish all 14 through validation | 105.491 | 45.789 |
| Whole watchdog process including startup and output | 110.085 | 50.449 |

Peak process memory reported by the watchdog fell from 906.2 to 767.6 MiB. All 14 individual transformations took less time. Repeating one fixed sequence in each process gives no estimate of timing variance. These numbers exclude actual worker dispatch, language model inference, execution, proof and settlement. Neither a speedup over Autolith nor an improvement in resolution rate has been measured here.

## What changed

[Four Lain combinators](../experiments/world-search/observatory/prepared.lain) apply a two-input operation or map it across an ordered roster using the existing `query:fold` port. [The prepared offer](../experiments/world-search/observatory/deepswe/prepared-offer.patch) registers the decision, launch, guarded selection and direct resumption operations as reducers. Only the empty applications are reusable. Every invocation receives the current board and fresh arguments, including the accepted registers. The existing policy still chooses the workers, controls and deadlines.

[The installer](../experiments/world-search/observatory/deepswe/stage_prepared.py) adds the optional `prepared` portfolio in a fresh sibling of the workspace. It keeps `arrival` available. Workspace base `55e2c88` with local changes, kernel `9f8516b3706a2eaa6b1f8816fc4395dc9ff4af16` unchanged. The two staged copies have identical query bytes for each respective policy. [Source hashes](/home/lain/reports/lain-deepswe-20261225/offer-cost-20261227/sources.sha256) include the staged sources, records and outputs. No provider, kernel, running service, hosted graph or existing campaign was changed.

## What was tested

[Input construction](../experiments/world-search/observatory/deepswe/prepared_inputs.py) takes the recorded opening, launch and receipt boards and builds additional controlled edits. [The timing probe](../experiments/world-search/observatory/deepswe/check_prepared.clj) supplies a fixed answer at the author port and calls the usual proposal and validation path. [The audit](../experiments/world-search/observatory/deepswe/audit_prepared.py) compares every output field except phase timings, checks three visits to the original receipt and verifies the effects of commands, deadlines and authority. The refutation asks for a review and pauses the worker. The worker's own stop signal lacked planner authority and left it active. Reorientation replaces the current turn with a five-minute milestone. The guarded worker changes from Right to Left.

[The separate check](/home/lain/reports/lain-deepswe-20261225/offer-cost-20261227/results.jsonl) used the installed isolated author path on the [24 earlier controls](2026-12-27-first-receipt.md). Both [receipt projections](/home/lain/reports/lain-deepswe-20261225/offer-cost-20261227/report.json) matched, including a sibling still in a tool. The 900 s worker allowance and 60 s and 120 s review intervals were unchanged. [All 20 mocked assignments](/home/lain/reports/lain-deepswe-20261225/offer-cost-20261227/bindings.json) retained the same ten goal digests, task inputs, order and resource limits. In the [staged configuration](/home/lain/reports/lain-deepswe-20261225/offer-cost-20261227/frozen.json), only the portfolio name, manifest and offer differ from the adjacent `arrival` configuration. Four slots, 512 calls, 131,072 context tokens and a shared 32,768 completion ceiling were checked as configuration only. No campaign, retry or grade.

[The viewer changes](../experiments/world-search/observatory/deepswe/prepared-view.patch) expose the offer time inside each allocation. The redacted view exports a checked integer duration in milliseconds when present. The general replay separates it from the residual outside evaluator time. The two pages above show original recorded times, including 10.055 s of the 40.004 s guarded allocation. Neither page projects the new timings onto old work.

## Using the prepared policy

From `experiments/world-search/observatory/deepswe`, run `python3 stage_feedback_timing.py /path/to/unused-sibling` with a new directory beside the workspace. This stages the policy and viewer together. The normal portfolio selector is `--assembly prepared`. The [existing configuration](/home/lain/reports/lain-deepswe-20261225/offer-cost-20261227/frozen.json) used `--grants objects --output 32768` for both clients. Staging starts no model or benchmark. The tested offline tree is `/home/lain/projects/lain-feedback-cost-20261227`.

## 19:46 CET feedback verification

[The observer installer](../experiments/world-search/observatory/deepswe/stage_feedback_timing.py) applies the new [timing view](../experiments/world-search/observatory/deepswe/receipt_cost.js) and [styles](../experiments/world-search/observatory/deepswe/receipt_cost.css) to the prepared profile in a new sibling. [The private renderer](../experiments/world-search/observatory/deepswe/receipt_cost_replay.py) checks historical event identities, recipients, links and clocks against the projection before adding measured phase values. [The receipt checks](../experiments/world-search/observatory/deepswe/check_receipt_cost.cjs) compare full and prefix-only results at every cursor, verify the first matching request for each recipient, and guard against missing audiences and overlapping order intervals. An unknown phase suppresses the policy figure. Durations use individually rounded milliseconds from the task clock.

[Firefox](/home/lain/reports/lain-deepswe-20261225/feedback-cost-20261227/browser.log) passed both 390 and 1,344 pixel views with [exit 0](/home/lain/reports/lain-deepswe-20261225/feedback-cost-20261227/browser-watchdog.json). It followed the source and first-context links, checked the timing bars and backjump recipients, and replayed an intercepted refresh from a pending note to its actual receiving context. [The split calculation](/home/lain/reports/lain-deepswe-20261225/feedback-cost-20261227/intervals.py) counts overlapping provider spans once using archived provider timestamps. [Evidence hashes](/home/lain/reports/lain-deepswe-20261225/feedback-cost-20261227/sources.sha256) include the staged observer and private outputs. No live endpoint was contacted.

## 19:43 CET timing projection

[The offline projection](/home/lain/reports/lain-deepswe-20261225/feedback-cost-20261227/projection.log) matched 227 events in the two older Flash sessions, the prior refutation trace and the controlled interrupt. It carried forward 36 measured durations. [The observer rollover](/home/lain/reports/lain-deepswe-20261225/feedback-cost-20261227/rollover.log) also preserved all 592 older SCC events on a disposable copy. Those orders lack a measured offer phase. No site or session was changed. Verify the partition of each interval and the display on replay and a simulated feed.

## 19:41 CET feedback timing

Separate the time inside recorded scheduling decisions from other elapsed time between a tool result, note or backjump and its delivery. Only count a documented evidence link in the receiving context. Identify repeated evidence and retired replies, and check old traces with missing phase measurements. Offline copies only.

## 19:38 CET verification

The installed profile passed the offline catalog and mocked client checks. The bindings were byte-identical to the earlier 20 rows. All eight local watchdog receipts matched their log identities and recorded clean exits. The stored comparison reproduced exactly from the recorded outputs.

## 19:37 CET journal and browser

[The comparison](/home/lain/reports/lain-deepswe-20261225/offer-cost-20261227/view/times.py) preserved all 55 events and other fields. All [eight durations](/home/lain/reports/lain-deepswe-20261225/offer-cost-20261227/view/times.json) matched the source order clocks. The ninth order had no duration. [Offline Firefox](/home/lain/reports/lain-deepswe-20261225/offer-cost-20261227/browser.log) passed at 390 and 1,344 pixels, including the absent measurement, labels, widths, residuals, final proof, guarded order, retained source and rewinding. [The watchdog](/home/lain/reports/lain-deepswe-20261225/offer-cost-20261227/browser-watchdog.json) recorded exit 0. Check paired input bindings with the provisioner, clients and grader mocked.

## 19:36 CET replay checks

[The observer tests](/home/lain/reports/lain-deepswe-20261225/offer-cost-20261227/view/unit.log) passed all 36 checks, including invalid durations, missing observations and private fields. [The offline renderer](/home/lain/reports/lain-deepswe-20261225/offer-cost-20261227/render.log) exported four events from the guarded ledger and [exited successfully](/home/lain/reports/lain-deepswe-20261225/offer-cost-20261227/render-watchdog.json). The second page uses the previously recorded controlled interruption. Check each label against its journal, including events with no duration, then verify both displays on narrow and wide screens.

## 19:31 CET matched results

[The prepared process](/home/lain/reports/lain-deepswe-20261225/offer-cost-20261227/prepared.log) finished with [exit 0](/home/lain/reports/lain-deepswe-20261225/offer-cost-20261227/prepared-watchdog.json). Its full watchdog wall was 50.449 s. [The comparison](/home/lain/reports/lain-deepswe-20261225/offer-cost-20261227/compared.json) passed all 14 cases including the original board after unrelated controls. The new module took 0.859 s more to open. Aggregate processing time fell by 56.6% including common compiler work, module opening and validation. This is a fixed sequence of offer queries with no provider or solver run. Check how the viewer exposes the measured transformation on saved events.

## 19:30 CET original policy

[The original process](/home/lain/reports/lain-deepswe-20261225/offer-cost-20261227/arrival.log) completed in 110.085 s with [exit 0](/home/lain/reports/lain-deepswe-20261225/offer-cost-20261227/arrival-watchdog.json). Its 14 calls and module opening used 104.023 s. A refutation pauses Late and invites the planner on the supplied board. A pause alone leaves both without a grant. The authority check requires a worker's stop label to leave Late active. The comparator runs separately with the same two CPUs, memory limit and board sequence.

## 19:28 CET installed comparison

[The 24-decision check](/home/lain/reports/lain-deepswe-20261225/offer-cost-20261227/decisions.log) passed with [exit 0](/home/lain/reports/lain-deepswe-20261225/offer-cost-20261227/watchdog.json). Its projected outputs matched every saved result. The [independent review audit](/home/lain/reports/lain-deepswe-20261225/offer-cost-20261227/report.json) also matched. Check elapsed time on the same board sequence in two fresh JVMs. Compare every validated field for launch, first feedback, repeated input, planner controls, a refutation, a worker posing as the planner, a guarded offer, reassignment and the original feedback again. The author answer is supplied to the port. No actual lease is issued.

## 19:25 CET resuming

[The second variant](/home/lain/reports/lain-deepswe-20261225/offer-cost-20261227/resume.log) bound the direct poll and guarded assignment. The direct sample exercised only the former. It needed 5.802 s to launch, 4.137 s for first return and 2.479 s for a repeated return. The first return includes 1.581 s spent preparing the poll. All three raw replies matched. The next check compares the installed portfolios, without a stack sampler. Include the cost to open the policy, guarded selections, commands and complete outputs.

## 19:24 CET inner decision

[The first variant](/home/lain/reports/lain-deepswe-20261225/offer-cost-20261227/inner.log) used `query:fold` for the scheduling step and for mapping the launch operation over the same roster. Launch took 5.747 s, first result 4.397 s and repeated result 4.349 s. All three returned the complete original offers. Try binding the resume operation and the guarded assignment separately. Measure lazy first-use cost as well as subsequent responses.

## 19:22 CET repeat cost

[Sampling](/home/lain/reports/lain-deepswe-20261225/offer-cost-20261227/profile.log) recorded 1.196 s for common preparation and 4.781 s to open the policy. Only 0.300 s went to installing the outer application on first use. Running it cost 9.120 s, followed by 7.457 and 7.394 s on two identical first-result inputs. [Stack samples](/home/lain/reports/lain-deepswe-20261225/offer-cost-20261227/profile.jsonl) include task scheduling, access to compound data and lexical resolution. They are indicative only. Test the existing prepared reducer mechanism for the inner scheduling network and repeated per-worker initialization.

## 19:21 CET checkpoint

[The guarded order](2026-12-27-revisit.md) took 10.055 s in the offer transformation. In the [earlier Flash journal](2026-12-27-live-first-receipt.md), the same phase used 9.905 s on direct dispatch and 8.214 s on first return. Profile the installed query on fixed input boards. Distinguish preparation, first use and recurring cost. Any replacement must preserve the complete decisions, scheduling and evidence handling. No new benchmark, model, scheduler job or kernel changes.
