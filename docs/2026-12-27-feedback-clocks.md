# How long until the planner can act on feedback?

December 27, 2026. **In ten archived Flash consultations, a DDB refutation took a mean 3.000 s to reach planner context.** The interval from context to reply or retirement was much longer. Only one review resulted in an accepted policy that dispatched a worker. All work here used saved journals. No new model requests, benchmark attempts or official grades.

[Timing audit](/home/lain/reports/lain-deepswe-20261225/feedback-clocks/audit.json) · [Scripted graph replay](/home/lain/reports/lain-deepswe-20261225/feedback-clocks/review.html) · [Flash study with recorded decisions](2026-12-26-live-review.md) · [Stopped SCC pilot](2026-12-26-open-blazux.md)

## What happened on the original five repairs

Each row describes means in seconds across five local repairs. The planner used Flash for review. The workers and initial plans were scripted. Proof is the first checked local repair. Wall includes waiting for the outstanding review and closing the session. The response interval starts at the context receipt and ends at the recorded reply or retirement. It includes transport and queueing.

| Dispatch policy | Backjump to planner context | Context to reply or retirement | Review with worker requests in flight | Proof | Wall |
|---|---:|---:|---:|---:|---:|
| Wait for planner | 2.783 | 114.288 | 0.000 | 148.773 | 148.898 |
| Keep working during review | 3.218 | 119.453 | 1.396 | 35.126 | 147.064 |
| Skip review | — | — | — | 31.776 | 31.901 |

All 15 repaired the same target within each group. Four waiting reviews exhausted the 4,096-token cap. In [the other waiting case](/home/lain/reports/lain-deepswe-20261225/live-review/review.html#event-27), the backjump came at 24.414 s, context at 27.239 s, reply at 90.528 s, revision intent at 90.884 s, acceptance and Late's first request at 92.697 s. The two latter events round to the same millisecond. All five concurrent replies were retired after proof. Continuing let workers reach proof sooner than waiting, but the review still had to settle. Skipping it was the fastest policy on average in these fixtures. This evidence does not establish how autonomous workers would perform.

The [original study](2026-12-26-live-review.md#design) used local Blazux qwen3.8-flash-next, temperature 1, thinking on with xhigh effort, 131,072 context tokens, four slots, five grants, 655,360 total tokens and a 180 s review window. The explicit review cap was 4,096 tokens. The [stopped SCC setup](2026-12-26-open-blazux.md) allowed 32,768 output tokens. These observations cannot be used to estimate a matched speedup on SCC.

## What the real task and the new controls establish

The [interrupted SCC archive](/home/lain/reports/lain-deepswe-20261225/pilot-open-32k/baseline/index.json) reproduced all 787 visible events exactly. The first command started 295.014 s into the assignment and returned at 295.198 s. No worker note was addressed to the architect. There was no consultation, candidate check or proof. Workers did share some outputs with peers. The original 4,373.277 s wall remains interrupted and ungraded.

Three [scripted endpoint controls](2026-12-26-responsive-entry.md) cover the correction, yield and revision paths. The one-slot case delivered the note to the planner in 1.726 s and the planner yielded. In the four-slot revision case it took 1.802 s to deliver the note and 2.872 s from context to receipt. Worker requests overlapped the consultation for 0.486 s. The accepted revision dispatched Tool 0.001 s after acceptance. These timings describe the control, including its scripted response delays.

## How to read the clocks

The [observer](../experiments/world-search/observatory/deepswe/observe_pilot.py) and [scorer](../experiments/world-search/observatory/deepswe/pilot_metrics.py) share a reducer over the existing redacted events. Timestamps are milliseconds since assignment start. First command, return, check, backjump, pruning and verification are recorded only when observed. A command returning says nothing about its usefulness. Distinct addressed notes are counted separately from notes selected into architect context. A policy seeing a public signal is a separate observation.

For each consultation, the reducer links evidence, grants, requests, receipts, author intent and its actual allocation decision. A request counts toward the new policy only if it links to that exact accepted order. A first dispatch means the role had neither launched a command nor requested a model turn earlier. Worker overlap counts the union of worker request intervals during the review. It excludes tool activity and cannot establish simultaneous device execution. Neither selection into context nor a later decision establishes why the model chose it.

The [graph](../experiments/world-search/observatory/deepswe/pilot_view.html) shows the latest consultation visible at the cursor. Selecting an evidence node rewinds to the original item. When replaying older events the graph hides subsequent replies, decisions and starts. The scorer retains ungraded terminals for diagnosis and keeps them outside matched success timings. These changes do not modify any scheduling decisions or publish private prompts, note contents or tool arguments.

## Verification

The [read-only check](/home/lain/reports/lain-deepswe-20261225/feedback-clocks/check.py) re-audited all 15 archived study histories, matched decisions and clocks against the original audit, independently merged worker intervals and checked the three controls. An initial comparison treated an invalid action and a truncated response as different outcomes. It now distinguishes a specific cutoff by the linked diagnostic. The [browser check](/home/lain/reports/lain-deepswe-20261225/feedback-clocks/browser.cjs) initially assumed the first arm was selected. It now selects the desired recording explicitly. [Firefox](/home/lain/reports/lain-deepswe-20261225/feedback-clocks/browser.log) passed at 1,344 and 390 px with intercepted local data, including rewind, timeline and the real observer page. [120 focused tests](/home/lain/reports/lain-deepswe-20261225/feedback-clocks/focused.log) passed. The private website was left unchanged.

Workspace base `55e2c888b9c5ddcfd344da0d9bb95767b8db8915` plus local work, [source hashes](/home/lain/reports/lain-deepswe-20261225/feedback-clocks/sources.sha256), clean runtime `9f8516b3706a2eaa6b1f8816fc4395dc9ff4af16`. Zero kernel changes.
