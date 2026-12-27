# Earlier review on a spare slot

[The live follow-up](2026-12-27-live-first-receipt.md) granted the planner and worker together on the first command result. The worker solved independently and the later proposed note retired.

## 18:40 CET results

The [independent audit](/home/lain/reports/lain-deepswe-20261225/first-receipt-20261227/report.json) matched all 24 decisions. Times below are points on the saved solver clock. The replay evaluated the policy at those points. Actual scheduling, model and verification times depend on the subsequent run.

| Saved input | First output | Eligible sample | Original timer | Original review sample | Advance vs timer |
| --- | ---: | ---: | ---: | ---: | ---: |
| [Flash, one worker](2026-12-27-early-opening.md) | 173.520 s | 173.638 s | 223.361 s | 223.624 s | 49.723 s |
| [Scripted, two workers](2026-12-27-interrupt.md) | 46.498 s | 46.607 s | 94.946 s | 95.190 s | 48.339 s |

The first sample after output came 118 ms and 109 ms later. The previous planner contexts arrived at 234.612 and 103.502 seconds respectively. The saved first tool result in the two-worker case was Right's exit 0. Late returned exit 1 at 52.713 seconds. The earlier review may have less evidence. No new planner context was built, and no faster proof or higher resolution rate follows from these numbers.

### Composition and limits

The [installer](../experiments/world-search/observatory/deepswe/stage_arrival.py) creates the optional `arrival` portfolio from the [paired viewer](2026-12-27-paired-observer.md). Only the Lain offer module changes. The worker programs, model prompts, initial plan, library, grant enforcement, endpoints and scorer stay unchanged. The installed direct monitor composes the existing paced poll as `(review:advance review:poll (review:spare-on-return "architect"))`. A predicate receives the task table, fresh rows and current board. If it declines, the timing inputs pass through unchanged. If it accepts, the first check moves to the current sample and the following interval grows by exactly that lead. A previous review, an urgent event or the regular due time leaves the original scheduling path in control.

The predicate uses the first ready active worker's last tool duration. It requires a free planner and enough slots, calls and turns for the waiting team plus one review. The paired meter has 512 calls and a token ceiling of 512 full 131,072-token contexts. A different meter with a tighter aggregate token limit would need a separate token check. An available duration conveys neither the command output nor an explanation of failure. Evidence still comes from the private dispatch receipt.

[Six isolated evaluations and eighteen board variations](/home/lain/reports/lain-deepswe-20261225/first-receipt-20261227/results.jsonl) used the current opening and its continuation on the first three saved boards of each journal. The declaration matches the scripted interrupt journal exactly. The older Flash declaration differs. Both opening offers and the first direct offers matched the respective recordings. For each third decision, the variations reused the isolated request for observation and changed its board. [The audit](../experiments/world-search/observatory/deepswe/audit_first_receipt.py) checked worker credits, team membership, original 900 s deadlines, the planner's 120 s alarm and 1,536-token grant with 1,024 thinking tokens. Scarce slots, scarce calls, scarce turns, no consultant, no recorded tool, a paused owner and an earlier review suppressed the extra invitation. A single spare slot allowed the invitation and the normal timer still worked. In both original boards the next check remained 60 s after the original timer.

The [watchdog](/home/lain/reports/lain-deepswe-20261225/first-receipt-20261227/watchdog.json) recorded exit 0, [174.452 s elapsed and 1.3 GiB peak](/home/lain/reports/lain-deepswe-20261225/first-receipt-20261227/decisions.log) for the complete offline check. The [recipe](/home/lain/reports/lain-deepswe-20261225/first-receipt-20261227/replay.sh) and [29 source and evidence hashes](/home/lain/reports/lain-deepswe-20261225/first-receipt-20261227/sources.sha256) refer to workspace `55e2c88` plus local work and unchanged kernel `9f8516b`. This was a focused offline test. It launched no assignment and changed no hosted replay.

## 18:39 CET checkpoint

The single-worker decision and nine board variations passed. The two-worker decision granted Right and the planner with Late still running a tool. The earlier review sees the first completion, which in the two-worker journal came from Right with exit 0. Late's exit 1 arrived later. The selected board cannot prove whether the eventual model request will also contain Late's result. The [binding checks](/home/lain/reports/lain-deepswe-20261225/first-receipt-20261227/bindings.log) matched ten task inputs and budgets across twenty mocked client bindings. No new task results.

## 18:36 CET checkpoint

The [live single-worker repair](2026-12-27-early-opening.md) took 61.092 seconds from failed command to planner context. The first accepted board after the receipt had a free slot, a ready worker and a recorded tool duration. Test whether a [Lain policy](../experiments/world-search/observatory/first_receipt.lain) can spend one spare slot on the first review at that point. Count the early start against the next interval. Preserve all worker credits, deadlines and private output. [Two-worker input](2026-12-27-interrupt.md) includes an independent command still in flight.

[Input preparation](../experiments/world-search/observatory/deepswe/arrival_inputs.py) initially imported the original portfolio via the script directory and rejected the uninstalled assembly. Using Python's safe path option selects the staged portfolio in the working directory. [The isolated check](../experiments/world-search/observatory/deepswe/check_arrival.clj) will replay the first three decisions in each journal and vary the board at the direct observation port. No inference, campaign, shared scheduler or hosted site change.
