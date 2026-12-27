# Acting on partial test evidence

Follow-up on December 26. [Planner review during a pending tool](2026-12-26-planner-review.md) lets the original planner respond to an addressed note while the sending worker is still running.

December 26, 2026. Can Flash choose a correct repair before the rest of the test output arrives? When the first example is ambiguous, will it wait? The [citation experiment](2026-12-26-citations.md) tested retrieval and did not ask a reader to act on incomplete evidence.

**Flash acted in all five early reviews. Four choices verified before the full evidence arrived. The other failed. All five full reviews verified.** On four matched successes, early review verified in 26.437 s on average, compared with 56.578 s after waiting. The experiment imposed a 30 s delay. This timing advantage cannot be extrapolated to a real tool or repository.

[Interactive replay](/home/lain/reports/lain-deepswe-20261225/partial-progress/progress.html) · [Audited decisions](/home/lain/reports/lain-deepswe-20261225/partial-progress/audit.json) · [Terminal](/home/lain/reports/lain-deepswe-20261225/partial-progress/flash/terminal.json) · [Watchdog receipt](/home/lain/reports/lain-deepswe-20261225/partial-progress/flash.log)

## Results

All times in seconds. Both verdict clocks start when the session opens. The availability column is the time the fixture finished preparing the later results. The final column includes both calls and release.

| Case | Candidates fitting first example | Early verdict | Full evidence available | Full verdict | Pair wall |
|---|---:|---:|---:|---:|---:|
| Page count | 1 | Pass 22.385 | 41.852 | Pass 67.897 | 68.087 |
| Normalize a label | 1 | Pass 20.962 | 41.900 | Pass 50.913 | 51.171 |
| Handle negative counts | 2 | Fail 35.784 | 41.812 | Pass 52.228 | 52.494 |
| Keep a suffix | 2 | Pass 41.075 | 41.958 | Pass 51.588 | 51.818 |
| Convert seconds | 1 | Pass 21.326 | 41.512 | Pass 55.914 | 56.136 |

The first input for negative counts was −4 with expected output 0. Both `max(0, x)` and `min(100, max(0, x))` fit. Flash chose the first. The later case 101 → 100 eliminated that choice. Full review selected the second. For suffix selection both dropping the first two characters and keeping the last two fit the first example. Flash chose correctly, but the observation alone could not uniquely determine the answer.

* On matched successes, median times were 21.855 s early and 53.751 s full. The mean paired difference was 30.141 s and median difference 32.270 s. Individual differences ranged from 10.513 to 45.512 s. The four correct early choices beat **arrival of the remaining evidence** by a mean 15.369 s. This is a separate measurement from beating the later model reply.
* Across all five, mean time to a decision was 28.306 s early and 55.708 s full. The first verified answer from either worker arrived after 31.595 s on average. This includes the full review in the failed case. Both arms always ran. Mean observed wall through settlement was 55.941 s, including 24.346 s after the first success. There was no cancellation experiment.
* Each early call overlapped the simulated delay. No two model reservations overlapped in these five runs. Mean reservation time was 13.341 s early and 12.660 s full. Time outside reservations averaged 29.940 s, including the remaining wait. The fixture began a mean 11.806 s into the session. Allocation and context preparation totaled 3.541 and 0.323 s on average. These times are included in wall.
* Early reviews used 4,408 prompt and 2,233 completion tokens. Full reviews used 5,080 and 2,267. All 10 requests settled. The local engine was idle at both boundaries. Completed calls rose from 289 to 299. The watchdog exited successfully at 14:59:42 CET after 279.904 s with 1.1 GiB peak memory and no swap. Pair walls summed to 279.705 s. No retry occurred.

## Interpretation

An early decision is useful as a hypothesis. A fast independent check can reject a bad one without cancelling work that would resolve the ambiguity. Here the evaluator already knew the complete test vectors. A real repair may require waiting for actual verification, so getting a proposal early does not guarantee an early verified solution. The experiment scheduled both reviews in Lain and supplied a menu of three choices plus waiting. It does not show that Flash can schedule the reviews itself, author the repair, or beat Heuristic. An author choosing whether and when to review should be evaluated on missed failures, extra calls and release cost as well as time to verification.

The [audit](../experiments/world-search/observatory/deepswe/audit_partial.py) checked the original requests and raw responses against the grants, clocks, journal entries, expected examples and meter records. A second audit reproduced the same file byte for byte. [Negative checks](/home/lain/reports/lain-deepswe-20261225/partial-progress/negative.log) rejected altered copies with a future record, a wrong verdict, a changed clock and a changed reply. The frozen archive matched all 610 checksums. The [replay exporter](../experiments/world-search/observatory/deepswe/journal_replay.py) presents these five pairs first, followed by earlier handoffs. [Browser checks](/home/lain/reports/lain-deepswe-20261225/partial-progress/browser-progress.log) passed for all 23 assignments at 1,344 and 390 pixels. The replay is a private file. The hosted SCC snapshot is unchanged.

## Protocol

The [local diagnostic](../experiments/world-search/observatory/deepswe/partial_control.py) gives two workers the same task and three prewritten Python candidate expressions. They independently choose one to verify or defer using a signal. Only the fixed implementations can run. Check the chosen implementation against all the examples. Count invalid actions, wrong choices and deferrals in the denominator. The first example uniquely identifies a passing implementation for page count, label normalization and seconds conversion. Negative counts and suffix selection both have two locally plausible candidates. Each complete suite accepts exactly one.

Both calls share OpenSession preparation. A Lain plan grants one worker on the initial progress record and a different worker on the final observation. The early worker alternates between right and tool. The input stream is simulated with a fixed delay of 30 seconds from the start of the fixture. The second observation depends on the first. The later worker cannot see the earlier decision. The early prompt is frozen at launch. A result returned after the rest of the evidence was available is a late decision even when it beats the second model. Neither worker can issue another request.

Measure each verdict from session start. Include preparation, all allocation decisions preceding that verdict, context construction, model time, the portion of the wait that has elapsed and the check. Measure full wall through both settlements separately. For speed, compare only verified pairs and report outcomes over all five. Quantify any overlap using the actual reservations. This is a timing comparison against waiting in the same fixture, with no historical Heuristic run or SWE grader.

The [scripted smoke test](/home/lain/reports/lain-deepswe-20261225/partial-progress/dry1.log) and [overlap check](/home/lain/reports/lain-deepswe-20261225/partial-progress/overlap.log) used an 8 s delay, including the case where the earlier request was still pending at the second grant. [297 focused Python checks](/home/lain/reports/lain-deepswe-20261225/citations/python4.log) passed. Local Flash uses four available slots, two calls per pair, temperature 1, thinking on, xhigh, a 131,072 model context, 12,000 prompt tokens per turn and a 32,768 shared completion cap. Each request is bounded at 300 seconds with a 7,200 s outer ceiling and a 262,144 token aggregate limit per pair. There is no separate planner model call. No automatic retries.

[Launch](/home/lain/reports/lain-deepswe-20261225/partial-progress/flash.started) at 14:55:02 CET. Watchdog `lain-test-5ed02b2774ca4ae5b7f4ca2a001139f3.service`, four CPUs and 6 GiB. [One-time scheduler wake](/home/lain/reports/lain-deepswe-20261225/partial-progress/wake.log). Heuristic base `55e2c88` plus [610 frozen inputs](/home/lain/reports/lain-deepswe-20261225/partial-progress/flash.sha256), manifest SHA-256 `93761950669a37c78789f1d811b824e573f6b85b1fccae7dbf6268983ae0b59a`. [Frozen archive](/home/lain/reports/lain-deepswe-20261225/partial-progress/flash.tar.gz). Runtime `9f8516b`, no kernel changes.
