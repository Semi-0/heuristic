# A refutation during planner inference

[The subsequent isolated controller comparison](2026-12-27-isolated-cost.md) used the same six observations, controller and review ledger. The corrected Lain traversal brought elapsed time to 101.533 s.

December 27, 2026. **A planner can now get a fresh review when a refutation arrives while it is still thinking.** The previous Lain supervisor paused the refuted worker and advanced the event cursor. When the planner yielded, it had no way to tell that an urgent review was still due. The next grant waited for the timer even with an empty slot pool.

Both the direct supervisor and a custom Lain plan issued the next grant at the first free observation. **The custom plan was expensive.** The same six observations took 152.622 s to process instead of 48.442 s. Most of the extra time was spent extending the isolated Lain world.

## Result on the controlled clock

The [archived session](2026-12-27-refutation-review.md) recorded the first worker result on the board at 37.279 s and the rejection at 44.186 s. Its actual backjump occurred at 44.041 s. In that session the first planner consultation began after the backjump. To test the newer [first-receipt rule](2026-12-27-first-receipt.md), the [ledger check](../experiments/world-search/observatory/deepswe/check_busy_review.clj) placed a consultation alongside the worker at 37.279 s, then returned a fixed yield after the rejection. The clocks and replies are controlled. Both the isolated Lain continuation and the grant ledger ran.

| Task time or count | [Deferred](/home/lain/reports/lain-deepswe-20261225/review-backlog-20261227/before.jsonl) | [Queued](/home/lain/reports/lain-deepswe-20261225/review-backlog-20261227/after.jsonl) |
| --- | ---: | ---: |
| Older planner and Right granted | 37.279 s | 37.279 s |
| Refutation seen and Right paused | 44.186 s | 44.186 s |
| Next review due at the 47 s observation | 147.528 s | 44.186 s |
| Older planner yielded and slot free | 50 s | 50 s |
| Fresh planner grant | 147.528 s | 50 s |
| Scheduled delay after release | 97.528 s | 0 s |
| Fixed redirection applied | 148.528 s | 51 s |
| Right's revised deadline | 448.528 s | 351 s |
| Issued and settled grants | 4 of 4 | 4 of 4 |

The controlled gap is the prior timer minus the first free observation. The harness advanced directly to that timer. **The historical solver did not spend 97.528 seconds idle.** This result establishes a scheduling change. It cannot show that a model would use the evidence or improve the repair. No model calls, task attempts, grades or comparison with Autolith or Heuristic.

## Lain composition

[The queued clock](../experiments/world-search/observatory/review_queue.lain) maps urgency, planner occupancy, the previous deadline cursor, the current time, the previous review time and the proposed review time to one review time in milliseconds. It exposes the same output as the old clock, following the circuit composition in SICP §3.3.4. The step previously used the proposed time directly. It now uses the following expression.

```clojure
(define next (review:queue urgent pending earlier now check proposed))
```

With a planner already in flight, a fresh urgent event makes the next review due by the current observation. An already due review stays due. Later events can join that review without replaying the pause, granting a second simultaneous consultation or extending the worker's deadline. A newly crossed periodic timer alone advances normally. On release the existing eligibility, slots, remaining time and credit checks decide whether to issue a grant. The register channel publishes a new clock only on an accepted order. The [deadline cursor](2026-12-27-deferred-review.md) still handles expirations separately.

[The installer](../experiments/world-search/observatory/deepswe/stage_review_queue.py) links the same Lain operation into the direct supervisor and the library available to author declarations. It changes no host scheduling decision. Both paths ran, including a hand-written isolated continuation that chose its own review times. The optional profile uses the ordinary endpoint with `--assembly queued --grants objects --output 32768`. The default, historical source trees and running services are unchanged.

## What the planner could read

[The turn builder](../experiments/world-search/observatory/deepswe/check_backlog_context.py) reindexed the three original, hash-checked observations up to the archived consultation. It reconstructed the allocation from each accepted grant, used the staged planner channels and used the measured transformation plus result phases for the order duration field. [The reader](../experiments/world-search/observatory/deepswe/check_backlog_context.clj) composed both turns with the Lain selector and a fresh local archive. Neither turn pinned any evidence.

The first turn contained the original dispatch. The second also contained the exact public rejection with the backjump's digest. The Lain observer identified that rejection as feedback. Both showed the review question last, kept the worker's private command result out, and reserved 1,536 completion tokens including 1,024 for thinking. [The packets](/home/lain/reports/lain-deepswe-20261225/review-backlog-20261227/context.json) used the whole available history. The local counter measured serialized bytes against 131,072 units. It exercised neither compaction nor the provider tokenizer. No turn was sent.

## Verification

[The read-only audit](../experiments/world-search/observatory/deepswe/audit_review_queue.py) matched leases, budgets, archived evidence, before and after decisions, control inputs and four watchdog identities. [Results](/home/lain/reports/lain-deepswe-20261225/review-backlog-20261227/audit.json) include 23 unchanged complete decisions and eight new boundaries. [The frozen settings](/home/lain/reports/lain-deepswe-20261225/review-backlog-20261227/frozen.json) preserve ten assignments and the earlier limits. [Twenty mocked bindings](/home/lain/reports/lain-deepswe-20261225/review-backlog-20261227/bindings.json) are byte-identical to the previous profile. These checks cover configuration only.

Workspace base `55e2c888b9c5ddcfd344da0d9bb95767b8db8915` with local work and unchanged kernel `9f8516b3706a2eaa6b1f8816fc4395dc9ff4af16`. [The source and evidence manifest](/home/lain/reports/lain-deepswe-20261225/review-backlog-20261227/sources.sha256) covers the staged files, drivers, archive inputs and outputs. All four processes ran under 3,072 MiB and two CPUs each. See the checkpoints below for actual process durations.

## 20:21 CET custom plan result and cost

[The isolated declaration](../experiments/world-search/observatory/fixtures/queued_review.lain) took over the four existing task registers after the first consultation. It kept the role order and two milestone labels of the recorded direct dispatch. Its `step:on-evidence` paused the source of a refutation. Its `step:read` supported a smaller check or a stop. Its `plan:milestones` set the next review interval and response limit. The example depends on that register layout. It is hand-written, with no model authorship claim.

[The new ledger](/home/lain/reports/lain-deepswe-20261225/review-backlog-20261227/custom/native.jsonl) retained the same older review, granted the fresh review at 50 s and applied the same single redirection at 51 s. It emitted the custom question and set the next check to 95 s and the review deadline to 140 s. The direct plan chose 110 s and 170 s. [The independent check](/home/lain/reports/lain-deepswe-20261225/review-backlog-20261227/custom/verify.py) compared each lease, action, budget, task state and worker deadline and checked that only the declaration changed. [The result](/home/lain/reports/lain-deepswe-20261225/review-backlog-20261227/custom/report.json) records four settled grants. [Watchdog exit 0](/home/lain/reports/lain-deepswe-20261225/review-backlog-20261227/custom/native-watchdog.json). [Additional hashes](/home/lain/reports/lain-deepswe-20261225/review-backlog-20261227/custom/sources.sha256) include the original manifest and custom inputs.

| Elapsed time across six observations | Direct | Custom |
| --- | ---: | ---: |
| Full process including startup | 48.442 s | 152.622 s |
| Isolated result evaluation | 4.654 s | 75.410 s |
| Of which, extending the Lain world | 4.647 s | 75.398 s |
| Installed offer transformation | 16.137 s | 11.659 s |
| Observations reusing the isolated declaration | 5 | 3 |

[Phase measurements](/home/lain/reports/lain-deepswe-20261225/review-backlog-20261227/custom/phases.json) show 70.751 s more inside the [world extension](../experiments/world-search/observatory/worker.clj) on the custom path. Even with reuse, its extension took 15.755 s on rejection, 13.458 s while pending and 16.655 s on redirection. The phase includes loading the compound inputs and executing the connected Lain computation. The data do not isolate the cost of particular operators. Extension is nested within result evaluation. The [offer transformation](../experiments/world-search/observatory/allocation.clj) runs afterwards.

The 104.180 s difference in [process duration](/home/lain/reports/lain-deepswe-20261225/review-backlog-20261227/custom/native.log) includes additional cold work. The custom control takes on more of the computation inside the isolated world. One sequence with different controllers cannot estimate average overhead. The controlled clock did not charge this processing time. A live assignment would charge it, so immediate eligibility alone cannot establish faster feedback.

## 20:18 CET custom plan

[This Lain example](../experiments/world-search/observatory/fixtures/queued_review.lain) delegates the first consultation to the direct rule, then uses its own 45 s interval, 90 s response window, review question and optional branch edits. It takes over the same four-role milestone table. Check whether the installed author library also remembers the rejection. Reuse the same isolated interpreter, driver, control clock and replies as the original comparison. This declaration was written for the check. No inference or solver work.

## 20:13:53 CET reader result

[The two composed packets](/home/lain/reports/lain-deepswe-20261225/review-backlog-20261227/context.json) showed the dispatch alone at 37.279 s and the same dispatch plus the complete refutation at 50 s. The Lain observer identified the backjump digest only in the second packet. Both retained the question after the evidence and excluded Right's private shell receipt. [The process](/home/lain/reports/lain-deepswe-20261225/review-backlog-20261227/context.log) finished in 9.883 s, [exit 0](/home/lain/reports/lain-deepswe-20261225/review-backlog-20261227/context-watchdog.json). These are available inputs, without a provider request or reply.

## 20:13 CET observations and reader check

The [controls](/home/lain/reports/lain-deepswe-20261225/review-backlog-20261227/controls.jsonl) finished in 76.203 s, [exit 0](/home/lain/reports/lain-deepswe-20261225/review-backlog-20261227/controls-watchdog.json). All 23 decisions matched by position, including both stop cases. Across eight additional samples a normal tick moved to 208 s, the concurrent rejection remained due, coalescing held the first check, a rolled window still admitted one reviewer, no funds or no room allowed no new starts, a single available call went to the planner and progress kept Right active. Check two planner turns using the staged reader ports, the Lain selector and a fresh local archive. Measure serialized bytes offline. No tokenizer or model traffic.

## 20:11 CET controls

Reused the prepared offer boundary with the incumbent watch request fixed. Compare the 23 complete prior decisions in sequence. Check a periodic deadline with and without a fresh failure, coalescing, a rolled window, no credit, full occupancy, one remaining call and progress without a failure. The [watchdog log](/home/lain/reports/lain-deepswe-20261225/review-backlog-20261227/controls.log) records this local policy check. The installed profile and all mocked bindings were read from the frozen source.

## 20:07:47 CET grant

[The queued ledger](/home/lain/reports/lain-deepswe-20261225/review-backlog-20261227/after.jsonl) left the pending lease intact and recorded 44.186 s as the due review time. Another observation at 47 s preserved it. A new review was issued on the first free observation at 50 s. The controlled focus signal started Right at 51 s and the following observation did not repeat the edit. [Watchdog exit 0](/home/lain/reports/lain-deepswe-20261225/review-backlog-20261227/after-watchdog.json), [process wall](/home/lain/reports/lain-deepswe-20261225/review-backlog-20261227/after.log) 48.442 s. Check context selection and prior outputs. The two process times say nothing about actual model speed.

## 20:06:50 CET installed clock

[The new profile](/home/lain/reports/lain-deepswe-20261225/review-backlog-20261227/stage.log) applies the Lain clock to both the supervisor and the author library. Test the same observation sequence using the isolated opening and held reviewer, with the original first failure. Check the first possible grant, number of requests and the worker deadline after a controlled redirect.

## 20:06 CET reproduction

[The original ledger](/home/lain/reports/lain-deepswe-20261225/review-backlog-20261227/before.jsonl) granted the planner and Right at 37.279 s. Right's refutation reached the board at 44.186 s while the first review was still outstanding. Right paused. The planner yielded at 50 s. No slot was busy, but the next review was due at 147.528 s. The test advanced the controlled clock to that event. A focus signal then started Right once with a fresh 300 s deadline. [The process](/home/lain/reports/lain-deepswe-20261225/review-backlog-20261227/before.log) took 49.364 s including startup. [The watchdog](/home/lain/reports/lain-deepswe-20261225/review-backlog-20261227/before-watchdog.json) recorded exit 0. No model ran.

## 20:04 CET checkpoint

Test a counterfactual ordering of the [earlier rejection](2026-12-27-refutation-review.md). The [current supervisor](2026-12-27-deferred-review.md) can invite an early consultation while Right prepares the first candidate. Keep this review outstanding until after the recorded backjump. Does the next free planner receive an invitation immediately when the old reply yields, or does the timer delay the review? Preserve the original deadline, consume the failure only once and distinguish a grant from a delivered model context. Use fixed responses, a controlled task clock and the actual Lain allocation path. No inference or benchmark.
