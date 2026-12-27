# Letting a plan reconsider an outstanding request

Later on December 26 the [independent timer ticket](2026-12-26-tool-clock.md) extended this interface to tools. The inference-only restriction below describes the earlier runner.

December 26, 2026, 06:29 CET. In one scripted pair, a Lain plan invited a second worker while its first request was still running. **Proof took 22.361 seconds versus 31.524 seconds waiting. Full wall took 28.431 versus 31.623 seconds.** The extra worker cost one additional request. The same policy left three slots idle when the first reply arrived promptly.

[Private replay at the timer](/home/lain/reports/lain-deepswe-20261225/author-timer/replay.html#event-13) · [Parallel grant](/home/lain/reports/lain-deepswe-20261225/author-timer/timer-390.png) · [Skipped duplicate](/home/lain/reports/lain-deepswe-20261225/author-timer/pruned-1344.png) · [Measured intervals](/home/lain/reports/lain-deepswe-20261225/author-timer/metrics.json)

## The agent's choice

The [earlier timing investigation](2026-12-26-renewal.md) found that all 38 orders together accounted for less than 1% of the interrupted SCC task clock. The allocation runtime already tracked a deadline, but the portfolio's nonblocking poll path only resumed the inference continuation on a reply. This left no way for the author to reconsider a long request on elapsed time alone.

The [optional timer](../experiments/world-search/observatory/route.lain) wraps a plan's opening offer. It leaves the continuation intact. A minimal policy can still use `plan:team`. The [worker guide](../experiments/world-search/observatory/deepswe/open.lain) exposes the timer to authors and workers without prescribing a delay, a team size, a fallback or a revision. The planner brief is unchanged.

```clojure
(define expired (plan:seen (data:record :source "session" :kind "timer")))
(define first-worker (plan:dispatch (data:vector "left")))
(define try-right (plan:always (plan:team (data:vector "right"))))
(define on-event (plan:when expired try-right (plan:always :stay)))
(define plan (plan:after 1500 (plan:route first-worker on-event)))
```

Here the author chose 1.5 seconds and named a peer. The shared dispatcher keeps Left's running request. Another author can keep waiting, choose a different strategy or enter another timed plan. Entering a plan with `plan:after` arms its opening once. A subsequent accepted order replaces that clock. A rejected proposal leaves the current clock alone. A plain `:wake-ms` in a portfolio offer has no new effect.

## How a check reaches the policy

1. The [allocation boundary](../experiments/world-search/observatory/allocation.clj) checks for an explicit timer, a continuation, a timeline, a roster and a delay of 1–7,200,000 ms. It keeps the timer flag separate from the lease proposal. Only an accepted decision can arm the [existing monotonic clock](../experiments/world-search/observatory/allocation_runtime.clj).
2. The [solve port](../experiments/world-search/observatory/solve_port.clj) delivers a due timer on a poll with pending inference and no ready replies. A queued completion takes precedence. The ledger records a wake with the same version, charges and busy requests. The timer can be late while the owner is doing other work.
3. The [effect adapter](../experiments/world-search/observatory/effect_port.py) records a session timer in the bounded public window and returns a distinct scalar to the [arrival port](../experiments/world-search/observatory/swe/bridge.clj). Worker labels use a separate signal namespace. The [Lain runner](../experiments/world-search/observatory/portfolio_runner.lain) keeps the outstanding count, restores the listener and asks the current plan to reevaluate eligible work. The ordinary Lain lease policy decides the grants. No new model call is inherent in the wake.
4. The [observer](../experiments/world-search/observatory/deepswe/observe_pilot.py) links a wake to the order that requested it and the requests still outstanding. It links a pruned patch to the matching backjump and failed check by local event numbers. The [viewer](../experiments/world-search/observatory/deepswe/pilot_view.html) distinguishes proof from release of a cancelled request. Source is visible only in the audited private controls.

## Measured controls

The [fixture](../experiments/world-search/observatory/deepswe/timer_control.py) uses the ordinary OpenSession, isolated evaluator, disposable Git repositories and scripted replies. All five cases started with the architect and one worker. All delivered the same patch, independently applied to a fresh checkout with product 42. Each had four slots, 24 calls and a nominal 24 × 131,072 token allowance. The context limit was 131,072 with 12,288 reserved for completion. Counting used characters. No live sampling, network request, campaign or official grading took place.

| Case in execution order | Timer fired | Calls | Orders | Order time | To proof | Wall |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Wait for delayed Left | No timer | 3 | 3 | 3.365 s | 31.524 s | 31.623 s |
| Invite Right | Yes | 4 | 4 | 3.916 s | 22.361 s | 28.431 s |
| Prompt Left | No | 3 | 3 | 3.476 s | 20.654 s | 20.762 s |
| Keep waiting | Yes | 3 | 4 | 4.061 s | 31.986 s | 32.087 s |
| Refute and recover | Yes | 7 | 8 | 6.866 s | 30.616 s | 30.721 s |

The first pair used the same route, commands and 12-second delay on Left's first response. Only the opening timer differed. The first request to Left came 0.425 seconds later with the timer. The timer fired at 17.714 seconds, Right got a grant at 18.610 and proof cancelled Left at 22.361. The transport was still holding Left's request and emitted its retirement at 28.271. Policy work increased by 0.551 seconds. The saving was 9.163 seconds to proof (29.07%) and 3.193 seconds through cleanup (10.10%). Setup, planning, tool work, verification and synchronization are included. Order time is already within both clocks.

In the prompt case Left replied in 0.545 seconds, before the same 1.5-second timer. The keep-waiting policy explicitly chose to stay with Left after the timer. It issued zero new requests on the wake and took 0.464 seconds longer through cleanup than waiting without a timer. This is a useful cost when deciding whether to ask for a check.

The fifth case used a separate, controlled hold to exercise DDB. Right's stale input produced an incorrect patch at 21.563 seconds. A conflict with one supporting assignment caused a backjump at 22.161. Tool independently produced the same patch and DDB skipped another check at 25.638. The fixture released Left's reply after that decision. The original Left lease from turn five survived both branches and its reply arrived at 26.613. Left's corrected patch passed at 29.131. This demonstrates selective recovery under a scripted event order. Its time is separate from the paired comparison.

## Verification and limits

The [audit](../experiments/world-search/observatory/deepswe/audit_timer.py) matched 20 requests and their final receipts to 22 orders and 77 lease records, including the grant and timeline seen by each worker. The [isolated replay](../experiments/world-search/observatory/deepswe/check_timer.clj) reconstructed the author after every two uses and replayed every lease. All decisions matched, including the wake immediately after replacement. The independent width test recorded 1, 3, 2, 1 and 1 active requests and replayed 16 events. Eight [allocation tests](../experiments/world-search/observatory/allocation_test.clj) passed 93 assertions. Sixty focused Python tests passed. Eleven tampered records were rejected. Firefox passed at widths 390 and 1,344 for the five private controls and a staged SCC feed.

The first prototype merged incompatible delays and left the plan unresolved. The fixture lacked a second architect reply, so the subsequent request failed. Isolated variants reproduced the failure. Updating the two fields explicitly solved it. The next prototype invited Right but the original fixture allowed the commit command only for Tool. Reusing the existing per-worker workspaces solved that mismatch. The first browser check tried to jump from the armed order directly to the later decision. Following the intermediate firing event corrected the test.

The [first four scripts](/home/lain/reports/lain-deepswe-20261225/author-timer/measured.py) were preserved before adding the recovery case. The audit matches their responses against the final fixture. These single observations demonstrate author control and an overlap opportunity. They cannot establish how often Flash chooses a useful timer or how shared inference capacity affects its value. Timer delivery currently requires outstanding inference. A tool-only wait cannot trigger it. SCC remains interrupted, hosting is unchanged, and there is no new comparison against Heuristic or Autolith.

Workspace base `55e2c88` with local changes, embedded runtime `9f8516b`, no kernel edits. [Sources](/home/lain/reports/lain-deepswe-20261225/author-timer/sources.sha256) · [Original files](/home/lain/reports/lain-deepswe-20261225/author-timer/before/original.sha256) · [Receipts](/home/lain/reports/lain-deepswe-20261225/author-timer/receipts.sha256) · [Read-only audit](/home/lain/reports/lain-deepswe-20261225/author-timer/check.sh) · [Results](/home/lain/reports/lain-deepswe-20261225/author-timer/verified.txt).
