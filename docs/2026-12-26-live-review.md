# Can workers reach proof while Flash reviews a failure?

December 26, 21:56:02 CET. [All 15 local sessions](/home/lain/reports/lain-deepswe-20261225/live-review/flash/terminal.json) verified the same patch within each comparison. Working during review cut mean time to proof by **113.647 s** versus waiting. Mean full wall fell by only **1.834 s**. Skipping the consultation was fastest on all five repairs. These are harness results with scripted workers. There was no official benchmark, grading or Heuristic arm.

[Private goal graph](/home/lain/reports/lain-deepswe-20261225/live-review/review.html) · [Adopted revision](/home/lain/reports/lain-deepswe-20261225/live-review/review.html#event-27) · [Proof and late response](/home/lain/reports/lain-deepswe-20261225/live-review/browser/drain-390.png) · [Audited trials](/home/lain/reports/lain-deepswe-20261225/live-review/audit.json) · [Timings](/home/lain/reports/lain-deepswe-20261225/live-review/timing.log)

## Matched outcomes

All times in the table are **first verified proof / full owner wall** in seconds. Each row has three fresh sessions. Right failed in each one. The final column shows the worker whose checked patch was promoted.

| Repair | Work during review | Wait for review | Skip review | Winner |
|---|---:|---:|---:|---|
| [Page count](/home/lain/reports/lain-deepswe-20261225/live-review/flash/1) | 31.511 / 153.936 | 161.265 / 161.369 | 29.148 / 29.277 | Tool |
| [Normalize a label](/home/lain/reports/lain-deepswe-20261225/live-review/flash/2) | 31.852 / 152.686 | 165.314 / 165.438 | 29.917 / 30.024 | Tool |
| [Handle negative counts](/home/lain/reports/lain-deepswe-20261225/live-review/flash/3) | 40.760 / 151.305 | 166.598 / 166.715 | 35.070 / 35.223 | Late |
| [Keep a suffix](/home/lain/reports/lain-deepswe-20261225/live-review/flash/4) | 39.469 / 125.946 | 96.031 / 96.152 | 34.575 / 34.691 | Late |
| [Convert seconds](/home/lain/reports/lain-deepswe-20261225/live-review/flash/5) | 32.039 / 151.449 | 154.658 / 154.816 | 30.168 / 30.288 | Tool |
| **Mean** | **35.126 / 147.064** | **148.773 / 148.898** | **31.776 / 31.901** | |

Compared with waiting, work during review reached proof sooner on 5/5 cases, by a median 125.838 s. It finished the full session sooner on 4/5, by a median 7.433 s. Full differences ranged from 29.794 s slower to 15.409 s faster. Compared with skipping, joint dispatch added 3.351 s to proof and 115.164 s to wall on average. Five small repairs with one stochastic sample per condition cannot establish a general speed advantage. These workers have unusually cheap fixed alternatives.

## Where the time went

| Per-session mean in seconds, except counts | During | Wait | Skip |
|---|---:|---:|---:|
| Backjump to next worker grant | 2.614 | 119.950 | 2.448 |
| Policy decisions including opening | 8.340 | 9.404 | 7.584 |
| Inference reservation | 119.346 | 114.174 | 0 |
| Wall outside that reservation | 27.718 | 34.724 | 31.901 |
| Proof to session close | 111.925 | 0.107 | 0.108 |
| Total Flash calls | 5 | 5 | 0 |
| Total tokens charged | 25,101 | 23,884 | 0 |
| Total grants including fixtures | 22 | 21 | 17 |
| Single-support backjumps | 7 | 6 | 7 |
| Accepted revisions that dispatched work | 0 | 1 | 0 |

Intervals overlap. [All five concurrent proofs](/home/lain/reports/lain-deepswe-20261225/live-review/after-proof.log) left one slot busy and three idle. Lain sealed the proof and withdrew that review immediately. The [HTTP transport](../experiments/world-search/observatory/allocation_runtime.clj) kept reading for terminal usage and the [owner](../experiments/world-search/observatory/effect_port.py) waited through retirement. The average time between proof and retirement was **111.810 s**. Each review then released its slot without exposing the obsolete action. The provider reported zero physical cancellations. The next measurement should distinguish work withdrawn in Lain, confirmed provider release and capacity available for another request.

## Flash chose Late twice on the suffix repair

Eight of ten calls used all 4,096 tokens for reasoning. The other two [returned the same Lain program](/home/lain/reports/lain-deepswe-20261225/live-review/after-proof.log) with different whitespace.

```clojure
(define plan (plan:attempt 1 (data:vector "late")))
```

In the [waiting session](/home/lain/reports/lain-deepswe-20261225/live-review/flash/4/wait/events.jsonl) Flash replied at 90.528 s. Lain admitted the revision and granted Late at 92.697 s, avoiding Tool's failed check. The repair verified at 96.031 s. In the [concurrent session](/home/lain/reports/lain-deepswe-20261225/live-review/flash/4/during/events.jsonl), Tool failed at 28.674 s, another backjump arrived at 29.335 s and the incumbent granted Late at 34.007 s. Proof at 39.469 s preceded retirement at 125.825 s. The second program never acted. The waiting session finished sooner in this pair because the two independent calls held their slots for 63.174 s and 98.877 s respectively. The earlier [same-answer control](2026-12-26-author-context.md#working-during-the-review) holds latency fixed.

## Receipts

The [watchdog](/home/lain/reports/lain-deepswe-20261225/live-review/flash.log) ran from 21:28:43 to 21:56:02 CET under `lain-test-14ad967e5a104345becb0bd6a6d9fa44.service` with a [one-time wake](/home/lain/reports/lain-deepswe-20261225/live-review/wake.log) registered at launch. It exited successfully in 1,639.555 s, with 1,014.6 MiB peak memory and no swap. Total owner wall was 1,639.317 s. No retries. [Provider counts](/home/lain/reports/lain-deepswe-20261225/live-review/flash/after.json) advanced from 406 to 416 with [zero busy calls after completion](/home/lain/reports/lain-deepswe-20261225/live-review/idle-after.log). All 15 accounts detached and closed with zero unresolved charges. The [first request](/home/lain/reports/lain-deepswe-20261225/live-review/first.log) reproduced its prompt, scope and wire digest. All 729 source hashes matched through termination.

The initial offline reconstruction pointed to the [old archive](/home/lain/reports/lain-deepswe-20261225/live-review/path-error) and stopped on missing files. With the correct evidence path, [fresh evaluators](/home/lain/reports/lain-deepswe-20261225/live-review/reconstructed) reproduced all 55 orders and 200 lease events across 15 sessions. [Integrity checks](/home/lain/reports/lain-deepswe-20261225/live-review/integrity.log) reproduced the archive hashes, audit and page, and rejected seven altered receipts, including a removed withdrawal. [Browser checks](/home/lain/reports/lain-deepswe-20261225/live-review/browser.log) exercised all three plans, earlier events and same-task navigation at 1,344 and 390 pixels. The [private renderer](../experiments/world-search/observatory/deepswe/render_live_review.py) shows fixed source and only recognized revision forms. Raw prompts, private shell text and provider replies stay outside the page.

[All 229 focused tests](/home/lain/reports/lain-deepswe-20261225/live-review/final-focused.log) passed after the replay changes. The [revision bookmark](/home/lain/reports/lain-deepswe-20261225/live-review/bookmark.log) opens at event 27 before proof. The previous [ten live sessions](/home/lain/reports/lain-deepswe-20261225/live-review/previous-browser.log) and [two fixed-delay controls](/home/lain/reports/lain-deepswe-20261225/live-review/delay-browser.log) passed the same browser checks at both widths.

## Design

The [runner](../experiments/world-search/observatory/deepswe/live_review.py) uses the five [author context repairs](2026-12-26-author-context.md) and rotates three conditions across fresh OpenSession owners. The order is during / wait / skip, wait / skip / during, skip / during / wait, wait / during / skip, during / skip / wait. Each condition appears once or twice in each position. The [Lain plan](../experiments/world-search/observatory/deepswe/overlap_review.lain) composes a handoff and a single optional consultation. A fixed opening tests Right and learns a scoped rejection. Tool and Late have one independent candidate each. No generated shell commands run.

* **During** grants Tool and the architect together. The fallback can check Late while Flash reasons.
* **Wait** grants the architect first. The incumbent continues on the next decision unless Flash replaces it.
* **Skip** keeps the same handoff to Tool and Late with the invitation disabled. It has one more unused grant available. The [transport](../experiments/world-search/observatory/deepswe/review_transport.clj) can only use inference for a consultation.

The two review conditions invite one real Flash revision per task. The author sees the actual running plan, fixed candidates, regression examples, scoped failure, clock, grants and current allocation. This leaves one grant after joint dispatch and two after solo dispatch. As in compact review, both manuals are omitted. An accepted author program can change remaining work. Further invitations spend grants on a fixed yield. An obsolete answer must never affect the plan.

Local Blazux `qwen3.8-flash-next`, temperature 1, thinking on with xhigh effort, 131,072 context tokens, four slots, five grants including fixtures, 655,360 total token ceiling, two hours per owner and a 180 s Lain review window. The explicit 4,096-token cap including reasoning retains the prior diagnostic override of the 12,288 default. Workspace base `55e2c88` has local edits. Runtime `9f8516b` remains unchanged. The [729-file manifest](/home/lain/reports/lain-deepswe-20261225/live-review/flash.sha256) has SHA-256 `05b99fffb4aaadcb8b389bb3ac2898d44da6c64eb38f1a4afcea3ba260e31107`.

The [audit](../experiments/world-search/observatory/deepswe/audit_live_review.py) checks grant order, child histories, recall, exact model input and output, usage, provider ownership and all leases. It distinguishes a provider cutoff, logical withdrawal at proof, physical retirement, an admitted revision and subsequent grants. Compare time from first backjump to the next worker, first proof and full owner wall including planning, verification, release and settlement. Keep failed attempts in resolution counts. Match times only for identical verified patches. Proof and drain use the session clock. Wall starts at owner setup. A check must match the candidate bytes, selective recovery and clean reapplication.

## Scripted controls

[All three case 3 controls](/home/lain/reports/lain-deepswe-20261225/live-review/controls.json) verified the same patch after two single-support failures. With a scripted 18 s delay the joint plan reached proof at 33.278 s and retired the reply at 43.761 s. The owner finished at 43.918 s. An immediate yield in the waiting control took 36.123 s and skipping took 32.573 s. Those different delays check behavior only. [229 focused tests](/home/lain/reports/lain-deepswe-20261225/live-review/post-focused.log) passed. The previous ten live results reproduced with the shared audit and the [previous scripted replay](/home/lain/reports/lain-deepswe-20261225/live-review/checked-previous.html) reproduced byte for byte.
