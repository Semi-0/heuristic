# What the returning planner reads after a failed check

December 26, 21:10:20 CET. [All five Flash pairs](/home/lain/reports/lain-deepswe-20261225/author-context/flash/terminal.json) finished. Both versions verified 5/5 repairs. Flash revised the compact plan once. The other nine consultations spent all 4,096 tokens on reasoning, and the scripted fallback solved those tasks. Compact finished sooner in three pairs, with a 10.308 s mean and 6.083 s median advantage. [All ten calls reconciled](/home/lain/reports/lain-deepswe-20261225/author-context/audit.json). This measures the harness with fixed workers. A speed advantage over Heuristic remains open.

[Private goal graph](/home/lain/reports/lain-deepswe-20261225/author-context/review.html) · [Adopted Lain revision](/home/lain/reports/lain-deepswe-20261225/author-context/review.html#event-27) · [Mobile example](/home/lain/reports/lain-deepswe-20261225/author-context/browser/revision-3-390.png) · [Audited timing](/home/lain/reports/lain-deepswe-20261225/author-context/timing.log)

## Matched outcomes

All five pairs promoted identical bytes within each pair. The cells show seconds to first verified proof / full owner wall in seconds. Positive differences favor compact review. Differences use unrounded times.

| Repair | Compact | Full | Wall difference | Next workers, compact / full |
|---|---:|---:|---:|---|
| [Page count](/home/lain/reports/lain-deepswe-20261225/author-context/flash/1) | 163.050 / 163.159 | 161.425 / 161.550 | −1.609 | Tool / Tool |
| [Normalize a label](/home/lain/reports/lain-deepswe-20261225/author-context/flash/2) | 158.756 / 158.930 | 164.994 / 165.106 | +6.176 | Tool / Tool |
| [Handle negative counts](/home/lain/reports/lain-deepswe-20261225/author-context/flash/3) | 125.243 / 125.348 | 166.230 / 166.347 | +40.998 | Late / Tool then Late |
| [Keep a suffix](/home/lain/reports/lain-deepswe-20261225/author-context/flash/4) | 166.664 / 166.787 | 172.760 / 172.870 | +6.083 | Tool then Late / Tool then Late |
| [Convert seconds](/home/lain/reports/lain-deepswe-20261225/author-context/flash/5) | 160.252 / 160.364 | 160.131 / 160.255 | −0.108 | Tool / Tool |

The first proof difference averaged 10.315 s, median 6.096 s, range −1.625 to +40.987 s. Wall differences ranged from −1.609 to +40.998 s. Four pairs used the identical fallback on both sides. Their mean wall difference was 2.635 s. Five cases with one stochastic sample per condition cannot separate prompt effects from run variability.

## One accepted program

The [compact case 3 journal](/home/lain/reports/lain-deepswe-20261225/author-context/flash/3/compact/events.jsonl) recorded a rejected candidate, one supporting premise and a backjump at 24.173 s. At 26.888 s the planner's context included the candidate digest, failed worker and scope of the rejection. At 120.025 s Flash returned an actual revision. The isolated evaluator accepted it at 122.082 s and the corresponding grant went to Late.

```clojure
(define plan (plan:attempt 1 (data:vector "late")))
```

This selected the correct candidate alone and left the fifth grant unspent. The [full case 3 journal](/home/lain/reports/lain-deepswe-20261225/author-context/flash/3/full/events.jsonl) recorded a cutoff. The original Lain plan sent Tool, learned a second exclusion and then sent Late. On the compact side, 34.439 s of the 40.998 s wall advantage was a shorter model reservation. The remaining 6.560 s includes the skipped candidate, evaluation and other timing differences. Attributing the entire difference to better scheduling would overstate the evidence.

Across all ten sessions, Flash authored one policy and changed the first grant once. No review picked a parallel team. The nine other streams contained no visible response. DDB recorded 13 backjumps and the two arms spent 21 and 22 grants including fixtures. The result establishes one working revision through the normal endpoint. It does not show general strategy learning or faster SWE resolution.

## Where the time went

| Per-session mean | Compact | Full |
|---|---:|---:|
| Prompt tokens | 1,047.6 | 3,671.0 |
| First backjump | 24.093 s | 24.367 s |
| Backjump to review context ready | 2.729 s | 2.926 s |
| Provider reservation | 120.760 s | 129.257 s |
| Author receipt to next worker grant | 2.761 s | 3.001 s |
| Backjump to next worker grant | 126.362 s | 135.286 s |
| All policy decisions, including opening | 9.201 s | 10.131 s |
| Wall outside the reservation | 34.158 s | 35.969 s |
| Proof | 154.793 s | 165.108 s |
| Full owner wall | 154.918 s | 165.226 s |

The intervals overlap. Proof uses the session clock. Wall starts at owner setup and includes planning, controlled workers, inference, checks, clean reapplication, release and provider settlement. The mean wall less proof was 0.125 s and 0.118 s respectively, including the small offset between those clocks. Summed owner wall was 1,600.715 s. The [watchdog](/home/lain/reports/lain-deepswe-20261225/author-context/flash.log) recorded 1,600.923 s and a 1,013.3 MiB memory peak.

Compact inputs averaged 71.5% fewer tokens. Output hit the cap on 4/5 compact and 5/5 full consultations. Those nine calls spent 4,096 tokens each on reasoning. The accepted program took 3,081 reasoning tokens and 29 other completion tokens. Flash occupied a slot for 1,250.082 s, 78.1% of total owner wall. The opening policy leaves the candidate workers idle during consultation. This test did not price the same review alongside ongoing independent work. The next comparison should measure how early a plan can release independent checks, which decisions still arrive in time to help, and how much provider work remains after proof.

## Working during the review

[Private control replay](/home/lain/reports/lain-deepswe-20261225/author-context/overlap.html) · [Control receipts](/home/lain/reports/lain-deepswe-20261225/author-context/overlap/verified.json) · [Decision replay](/home/lain/reports/lain-deepswe-20261225/author-context/overlap-replay.log) · [Browser checks](/home/lain/reports/lain-deepswe-20261225/author-context/overlap-browser.log)

Can the existing endpoint continue to test hypotheses while an author thinks? In a follow-up on case 3, the [control](../experiments/world-search/observatory/deepswe/overlap_review.py) supplied the same previously accepted Flash reply after **18 seconds** in both sessions. Both received the exact initial refutation. Only the Lain choice of what to start at the consultation changed. These two sessions made zero new model calls and are excluded from the five live pairs. Clock and available capacity naturally differ when the plan starts another worker.

| Decision | Grants | Backjumps | Proof | Owner wall | Wall less proof |
|---|---:|---:|---:|---:|---:|
| [Start Tool alongside review](/home/lain/reports/lain-deepswe-20261225/author-context/overlap/concurrent/events.jsonl) | 5 | 2 | 32.968 s | 43.672 s | 10.704 s |
| [Wait for the recorded answer](/home/lain/reports/lain-deepswe-20261225/author-context/overlap/serial/events.jsonl) | 4 | 1 | 47.888 s | 47.986 s | 0.098 s |

In the concurrent session the same decision granted Tool and the architect. Tool failed at 26.635 s. The plan kept the reviewer in flight through a second backjump and started Late at 29.935 s. Verification preceded the reviewer's retirement at 43.522 s. The late answer had no effect. In the other session the recorded revision took effect and sent Late at 45.047 s. The three-premise proofs and promoted bytes matched the original repair in both cases. Fresh evaluators reproduced eight orders and 29 lease records.

The 14.920 s advantage at proof narrowed to 4.314 s through release. Starting work sooner spent one extra grant on an unsuccessful candidate. Neither the imposed delay nor the scripted workers measure what Flash would decide with work in flight. No real cancellation latency can be inferred from this control.

The [Lain composition](../experiments/world-search/observatory/deepswe/overlap_review.lain) maps a trigger, time bound, successor builder and current plan to a plan. The same predicate decides when to switch and offer the consultation. The builder chooses whether to start a search immediately or defer it. [plan:consult-once](../experiments/world-search/observatory/delegation.lain) still requires a free slot and grant. The dispatcher preserves busy workers. A timely revision can replace the successor. This uses the higher-order composition of SICP §1.3 without a new host operation or an unconditional launch rule.

```clojure
(define during-review
  (network [trigger ms build current]
    (plan:consult-once trigger ms (plan:handoff trigger build current))))

(define plan (during-review failed 180000 (plan:always fallback) first-check))
```

## Verification and replay

- The [service journal](/home/lain/reports/lain-deepswe-20261225/author-context/unit-final.log) and [watchdog receipt](/home/lain/reports/lain-deepswe-20261225/author-context/flash.log) record a clean exit. [Before](/home/lain/reports/lain-deepswe-20261225/author-context/flash/before.json) and [after](/home/lain/reports/lain-deepswe-20261225/author-context/flash/after.json) counters advanced from 396 to 406 with no other activity recorded. A [fresh health check](/home/lain/reports/lain-deepswe-20261225/author-context/idle-after.log) confirmed the same idle provider. The ten detached owners, requests, response streams and final balances reconcile. No retries or benchmark restarts.
- [Launch files](/home/lain/reports/lain-deepswe-20261225/author-context/terminal-hashes.log) matched before any replay edits. [Fresh evaluators](../experiments/world-search/observatory/deepswe/check_timer.clj) reproduced [21 compact orders and 73 leases](/home/lain/reports/lain-deepswe-20261225/author-context/reconstructed/compact.log) and [22 full orders and 76 leases](/home/lain/reports/lain-deepswe-20261225/author-context/reconstructed/full.log). [Integrity checks](/home/lain/reports/lain-deepswe-20261225/author-context/integrity.log) reproduced the report data and HTML byte for byte, verified all 722 archived sources and rejected changes in six disposable copies.
- The [private renderer](../experiments/world-search/observatory/deepswe/render_author_context.py) opens on the accepted revision. Select **Flash revision adopted** for its Lain code or **Compare full review** for the paired case. Only a recognized program reconstructed from a matching digest is shown. Unrestricted model source and messages remain outside the page. [Desktop and mobile checks](/home/lain/reports/lain-deepswe-20261225/author-context/browser.log) covered all ten sessions. The earlier [arrival](/home/lain/reports/lain-deepswe-20261225/author-context/arr-browser.log) and [last-grant](/home/lain/reports/lain-deepswe-20261225/author-context/prior-browser.log) replays also passed. [226 focused tests](/home/lain/reports/lain-deepswe-20261225/author-context/post-focused.log) passed.

## Launch checkpoint

December 26, 20:43:39 CET. [Five paired Flash reviews](2026-12-26-author-context.md) started under [watchdog](/home/lain/reports/lain-deepswe-20261225/author-context/flash.log) `lain-test-64bff5898f9a45b488583ed25d238297.service`. [The first real request](/home/lain/reports/lain-deepswe-20261225/author-context/first.log) carried the exact scoped rejection and excluded private worker output. Context preparation finished 2.768 s after the backjump on the session clock. The initial plan and workers are scripted. [Completion wake queued](/home/lain/reports/lain-deepswe-20261225/author-context/wake.log).

The [source archive](/home/lain/reports/lain-deepswe-20261225/author-context/flash.tar.gz) contains [722 files](/home/lain/reports/lain-deepswe-20261225/author-context/flash.sha256), [checked at launch](/home/lain/reports/lain-deepswe-20261225/author-context/launch-hashes.log). The [local provider](/home/lain/reports/lain-deepswe-20261225/author-context/flash/before.json) was idle at 396 completed requests. The compact arm started first. The first backjump occurred at 24.258 s and the review grant was dispatched at 26.719 s on the session clock. Provider reservation began at 27.050 s on the owner clock. The exact serialized request matched the meter digest. The provider counted 1,036 prompt tokens and reserved another 4,096 for generation. This confirms delivery only.

Does removing optional manuals from one review help Flash submit a useful Lain revision sooner? Measure the action itself, the next grant and independent verification. A correct fallback alone cannot demonstrate that the model wrote a successful strategy.

## Design

The [test](../experiments/world-search/observatory/deepswe/author_context.py) uses the [same five local Python repairs](../experiments/world-search/observatory/deepswe/partial_control.py) as the [earlier worker test](2026-12-26-arrival-review.md). Each pair uses two fresh OpenSession owners. Compact goes first on cases 1, 3 and 5. Full goes first on 2 and 4. Every assignment includes a real rejected patch, DDB backjump and a single measured author consultation. The initial [Lain plan](../experiments/world-search/observatory/deepswe/author_context.lain) and worker replies are scripted.

The two grants left after review can check two other candidates. Tool and Late each commit and submit their own fixed expression in one turn. Right cannot repair its rejected candidate. Left has none. Flash can yield to the existing serial order or propose any Lain plan, including parallel attempts and different priorities. Yield, cutoff, invalid response or a rejected proposal leaves the incumbent available. A further invitation to the author spends a grant on a scripted yield. A new accepted plan may leave grants unused. [Only the first consultation](../experiments/world-search/observatory/deepswe/review_transport.clj) reaches the provider. No generated shell commands run.

Each review gets the same task and regression examples, active source, two remaining grants, clock, scoped rejection, concise example and action permissions. The author sees the manual choice in its incumbent source and grant. Full includes both the worker guide and planning reference. Compact omits both for the consultation. This tests a particular projection. It does not summarize private worker history.

- Local `qwen3.8-flash-next`, temperature 1, thinking on with xhigh effort, 131,072 context tokens, four slots, five grants including fixtures, 655,360 total token ceiling. Both arms use a **4,096-token output cap** covering reasoning and reply in place of the 12,288 default. This is twice the previous short worker test. The Lain invitation has a 180 s review window. The owner safety limit is two hours.
- [Audit](../experiments/world-search/observatory/deepswe/audit_author_context.py) the exact request and response, owner, lease history, settlement and meter. Count every yield, cutoff and failed proposal. Distinguish replies, accepted programs, actual grants, changes from the first incumbent grant and verification. An accepted plan can reproduce the default behavior.
- Validate each test against the known expression bytes, failed check, supporting premise and selective recovery. A proof requires promotion, clean reapplication and all three premises. Compare proof times and full owner wall including planning, inference, checks, release and settlement on identical successful patches. Keep all failures in the denominator. This is a harness diagnostic without a benchmark dataset, official grader or Heuristic arm.

## Why the planner needs a reader identity

In the [first yield](/home/lain/reports/lain-deepswe-20261225/author-context/yield/events.jsonl) and [serial revision](/home/lain/reports/lain-deepswe-20261225/author-context/serial/events.jsonl), the planner saw a refutation event but could not read which candidate it covered. The workspace roles were the only readers. The [trusted Lain split](../experiments/world-search/observatory/deepswe/open.lain) now explicitly includes its consultant for public check failures. The [effect boundary](../experiments/world-search/observatory/effect_port.py) accepts only existing workers and declared consultants, preserves the worker audience and rejects duplicates. Private shell results retain their original readers.

Manual selection reuses [plan:describe](../experiments/world-search/observatory/delegation.lain) and [brief:describe](../experiments/world-search/observatory/history.lain). The signature is `(rows × board → vector of manual names) × plan → plan` after fixing the field. As in the higher-order procedures of SICP §1.3, the view supplies the changing operation. It can inspect the board on each grant. The [codec](../experiments/world-search/observatory/dialogue.py) selects installed text only. Missing or unknown selections keep both references. Short questions still use the existing restricted protocol. [Tests](../experiments/world-search/observatory/deepswe/test_dialogue.py) check each choice, repeated use, permissions, pin retention and scope. No kernel changes.

```clojure
(define complete (plan:consult-once failed 180000 first-check))
(define plan (plan:describe :manuals (plan:always (data:vector)) complete))
```

## Scripted controls

After the reader change, [parallel dispatch](/home/lain/reports/lain-deepswe-20261225/author-context/parallel/result.json) verified the patch through Tool. An [unresolved proposed plan](/home/lain/reports/lain-deepswe-20261225/author-context/rejected.log) preserved the accepted continuation. An [invalid action](/home/lain/reports/lain-deepswe-20261225/author-context/invalid.log) also allowed recovery. Both versions received the exact rejection and excluded the first worker's private shell output. [Fresh evaluators](/home/lain/reports/lain-deepswe-20261225/author-context/reconstruction.log) reproduced the parallel and rejected programs, eight accepted orders and 31 lease records. [Replay](../experiments/world-search/observatory/deepswe/check_timer.clj) checks the request, reply, intent and author identity for a returning consultant and independently reproduces a rejected proposal.

[Two audited controls](/home/lain/reports/lain-deepswe-20261225/author-context/controls.log) cover falling back after a second failed worker and a replacement choosing Late first. Both verified. [223 focused tests](/home/lain/reports/lain-deepswe-20261225/author-context/final-focused.log) passed. The [prior live audit](/home/lain/reports/lain-deepswe-20261225/author-context/previous.json) reproduced byte for byte after sharing its patch checker. Workspace base `55e2c88` has local edits. Runtime `9f8516b` remains unchanged.
