# A worker deadline while every slot is occupied

[The subsequent review check](2026-12-27-review-backlog.md) covers a new refutation arriving while an earlier planner request is still in flight.

December 27, 2026. **A worker could time out and lose its last opportunity for planner review.** The policy compared the deadline to the last sample, which advanced even when the planner could not run. After the expired turn retired, the last task looked finished. The original supervisor left two turns, a free slot and an eligible planner unused.

## The scheduling rule

[The Lain operation](../experiments/world-search/observatory/review_through.lain) takes the previous deadline cursor, the clock, the outcome of this scheduling decision, the resource observations and the remaining task set. It returns two fields. `:through` is the latest time through which expirations have been processed. `:listen` says whether the controller has work that can still progress. This follows the fixed port composition in SICP §3.3.4. The new operation fits inside the existing step, and both controller paths use the same network.

The previous step always saved `:past now`. The updated step saves `:past (data:get delivery :through)`. A blocked expiry keeps the previous value while an eligible reviewer needs a slot, an older review is pending or a withdrawal is draining. A new review consumes the pending expirations together. Removing or redirecting the task changes the set of expired jobs on the next sample. The live clock, timeline position and task deadlines stay separate. This cannot extend the job, replay an old command, reserve a slot or issue a call.

An available planner with sufficient time, calls and credits can act once. A denied or stale order cannot publish new registers. A final expiry with an absent planner and no pending work no longer asks for an idle wake. A temporary lack of slots still allows the clock to wake the policy. A grant is the acknowledgement boundary. A failed or unhelpful model answer after that grant is a separate event.

The [staging command](../experiments/world-search/observatory/deepswe/stage_deferred_review.py) installs a new `deferred` option alongside the [prepared policy](2026-12-27-offer-cost.md). It links the same Lain source into the installed offer and the library available to author declarations. The Python step packs trusted modules only. It never interprets a scheduling event. [The existing register channel](../experiments/world-search/observatory/policy_registers.py) publishes the accepted numeric columns, and [the lease ledger](../experiments/world-search/observatory/leases.lain) owns actual grants and retirement. No change to the evaluator, provider transport, kernel or default profile.

## Controlled observations

[The single-slot check](../experiments/world-search/observatory/deepswe/check_deferred_review.clj) starts with the recorded direct-offer shape and one worker in the last ten seconds of a 900 s assignment. A local callback remains pending after withdrawal until the test releases it. The Lain offer and actual lease transitions run on every sample.

| Sample relative to deadline | [Prepared](/home/lain/reports/lain-deepswe-20261225/deferred-review-20261227/before.jsonl) | [Deferred](/home/lain/reports/lain-deepswe-20261225/deferred-review-20261227/final/after.jsonl) |
| --- | --- | --- |
| 10 s before | Start Late | Start Late |
| At expiry | Withdraw Late | Withdraw Late |
| 1 s after | Old slot draining | Old slot draining |
| Retirement | Discard obsolete reply | Discard obsolete reply |
| 2 s after | No grant | Grant one review |
| 3 s after | No review to finish | Review accepted, no duplicate grant or alarm |

The [isolated declaration](../experiments/world-search/observatory/fixtures/deferred_review.lain) instead uses `plan:milestones` with a 90 s check, a 900 s independent task and a standby worker. The [test driver](../experiments/world-search/observatory/deepswe/check_pending_deadline.clj) supplies clock samples and fixed responses. The initial reviewer was already running when Left expired. Its older context could not have contained that expiry. The test asks whether the later observation reaches a new review before the next periodic check.

```clojure
(define alternative (step:job "late" "Check a different explanation" 300000))
(define choose (step:read (data:record "signal-switch"
  (step:then (step:stop "left") (step:assign alternative)))))
```

The planner can choose the switch. No rule requires a replacement. A valid switch should preserve Right's existing request, keep Left retired and start Late once. A later wake with the same timeline must leave the new deadline unchanged.

## 20:02 CET final result

[The isolated ledger](/home/lain/reports/lain-deepswe-20261225/deferred-review-20261227/final/native.jsonl) preserved Right's original request `[2, "right"]` from opening through completion. Only Left retired. At 92 s, the first available observation after the earlier answer, Lain granted a fresh review ahead of the scheduled 120 s check. The controlled reviewer selected the switch. Late started once at 93 s with a 393 s deadline. Both active replies were accepted. All five requests settled. Three permissions remained unused. [The process](/home/lain/reports/lain-deepswe-20261225/deferred-review-20261227/final/native.log) completed in 113.191 s with [exit 0](/home/lain/reports/lain-deepswe-20261225/deferred-review-20261227/final/native-watchdog.json).

[The read-only audit](../experiments/world-search/observatory/deepswe/audit_deferred_review.py) verified the seven watchdog identities and exits, ordered decisions, clocks, request identities and release records. [The results](/home/lain/reports/lain-deepswe-20261225/deferred-review-20261227/report.json) preserve the earlier 14 complete offers and pass the nine additional boundary checks. One alarm was removed relative to the intermediate fix. Leaving the final slot externally occupied still kept the review pending. [The 20 mocked bindings](/home/lain/reports/lain-deepswe-20261225/deferred-review-20261227/final/bindings.json) and [shared ceilings](/home/lain/reports/lain-deepswe-20261225/deferred-review-20261227/final/frozen.json) were unchanged.

[Install](../experiments/world-search/observatory/deepswe/stage_deferred_review.py) from the Observatory's `deepswe` directory with `python3 stage_deferred_review.py /path/to/unused-sibling` and select `--assembly deferred`. The tested copy is `/home/lain/projects/lain-deadline-review-20261227`. [The pinned inputs and outputs](/home/lain/reports/lain-deepswe-20261225/deferred-review-20261227/sources.sha256) include the staged sources, baseline and both fixes. Workspace `55e2c88` plus local work. Clean kernel `9f8516b3706a2eaa6b1f8816fc4395dc9ff4af16`. Tests had two CPUs, a 3,072 MiB watchdog limit and 896 MiB JVM heap. The paired configuration retained four slots, 512 calls, 131,072 context tokens and a shared 32,768 completion ceiling. It was checked offline only.

These checks use scripted time and replies. The one-slot case fixes the author response and executes the installed supervisor. The three-slot case also evaluates the declaration in the isolated author process. The application of a signal is real, while the choice of signal was supplied. No actual provider response, live timer precision, speedup over another solver or resolution rate is established. No benchmark or inference was started.

## 20:00 CET final controls

[All 23 decisions](/home/lain/reports/lain-deepswe-20261225/deferred-review-20261227/final/controls.jsonl) were present and [the watchdog](/home/lain/reports/lain-deepswe-20261225/deferred-review-20261227/final/controls-watchdog.json) recorded exit 0. The ordered prefix matched all 14 earlier decisions. Across the nine additional cases only the disabled reviewer lost its unused idle alarm. Time, credits and calls remained binding. A pending external slot still had a wake. The isolated plan check is the last process.

## 19:59 CET repeated one-slot check

[Final one-slot ledger](/home/lain/reports/lain-deepswe-20261225/deferred-review-20261227/final/after.jsonl) and [watchdog receipt](/home/lain/reports/lain-deepswe-20261225/deferred-review-20261227/final/after-watchdog.json) agree with the first fix. The released slot went to the planner once and no timer was armed after its answer. Process wall 26.688 s. The remaining checks are sequential under the resource watchdog.

## 19:58 CET final profile

[The final installer](/home/lain/reports/lain-deepswe-20261225/deferred-review-20261227/final/stage.log) composes a Lain decision for both the deadline cursor and the need for another timer. The two initial artifacts are preserved. Recheck the same observations with the final module. Require the externally occupied slot to retain its wake while an empty, disabled planner case drops it. Check the same ledger and the independent sibling again.

## 19:57 CET first controls

[All 14 full decisions](/home/lain/reports/lain-deepswe-20261225/deferred-review-20261227/controls.jsonl) matched the earlier prepared profile. Nine additional observations covered slot and credit changes, time, a disabled planner, stop, redirection and a sibling. The two stop cases belong to different groups. [The watchdog](/home/lain/reports/lain-deepswe-20261225/deferred-review-20261227/controls-watchdog.json) recorded exit 0. An idle alarm remained when the final worker expired with no planner, pending work or release to expect. This was an offered delay of 60 s. No real-time wait was measured. Tighten this condition while retaining the alarm for a blocked slot.

## 19:56 CET isolated result

[The isolated plan](/home/lain/reports/lain-deepswe-20261225/deferred-review-20261227/native.jsonl) withdrew Left alone. The older consultation yielded. The fresh one received its grant at the next observation before the 120 s periodic check. A controlled switch assigned Late once and preserved Right's original request and deadline. Right and Late both completed, leaving three turns unused. [The watchdog](/home/lain/reports/lain-deepswe-20261225/deferred-review-20261227/native-watchdog.json) recorded exit 0. [Process time](/home/lain/reports/lain-deepswe-20261225/deferred-review-20261227/native.log) was 111.242 s. These are controlled clock observations and local effects. Check the original 14 decisions and selected boundary conditions on the installed policy. [Twenty mocked paired bindings](/home/lain/reports/lain-deepswe-20261225/deferred-review-20261227/bindings.json) remained byte-identical.

## 19:54 CET isolated plan

[The fixture](../experiments/world-search/observatory/fixtures/deferred_review.lain) starts two workers and leaves a third idle. The planner starts a review at 60 s. One job expires at 90 s before the old reviewer can answer. Check a fresh review after that reply, preservation of the independent lease, a planner signal that gives the spare a five-minute assignment and no duplicate on the next sample. The declaration is fixed. It runs in the isolated author interpreter.

## 19:52:42 CET one-slot result

[The fixed sequence](/home/lain/reports/lain-deepswe-20261225/deferred-review-20261227/after.jsonl) withdrew exactly the expired turn at its original deadline. During the next observation it was still draining. Its late answer retired without any payload. At the first free observation the architect received the sole grant. Its controlled reply was accepted, no grant or timer followed and one of three turns remained unused. [The watchdog](/home/lain/reports/lain-deepswe-20261225/deferred-review-20261227/after-watchdog.json) recorded exit 0. [Process time](/home/lain/reports/lain-deepswe-20261225/deferred-review-20261227/after.log) was 26.752 s. These timings include a different number of valid actions and do not estimate speed. Check that the isolated milestone API carries the same behavior when an independent task stays live.

## 19:52 CET installed change

[The staged portfolio](/home/lain/reports/lain-deepswe-20261225/deferred-review-20261227/stage.log) links the same Lain operation into the prepared offer and the milestone library for isolated declarations. Test the one-slot retirement and the first subsequent wake against the original observations. No kernel changes.

## 19:51 CET reproduction

[The original policy](/home/lain/reports/lain-deepswe-20261225/deferred-review-20261227/before.jsonl) withdrew Late at 1,061,127 ms. The callback kept the physical slot for one more observation. The accepted clock advanced beyond the deadline. After the retirement receipt the ledger had two turns left, one empty slot, no eligible worker, an available planner and no new grant. [The watchdog](/home/lain/reports/lain-deepswe-20261225/deferred-review-20261227/before-watchdog.json) recorded exit 0 for reproducing this failure. [The process](/home/lain/reports/lain-deepswe-20261225/deferred-review-20261227/before.log) used 24.295 s, including JVM startup. All board times are controlled samples.

## 19:49 CET checkpoint

Follow the [prepared Lain policy](2026-12-27-offer-cost.md) through a final worker expiry. Under a one-slot ceiling the expired worker still occupies the physical slot. Check withdrawal, the release receipt and the first opportunity for review. A valid invitation needs time, budget, an eligible planner and a free slot. Keep other work and the original deadline intact. Use a controlled clock, a local gated reply and the existing lease ledger. No model, assignment, campaign or service.
