# Can Flash use timing evidence to decide whether to consult again?

December 26, 22:55:05 CET. **Both conditions verified 5/5, and the extra decision delayed every repair compared with the earlier fixed plan.** Flash explicitly skipped a second review three times. Seven replies reached the generation limit without an action. The incumbent continued after each cutoff. No second review, revision or change of worker order was observed. This is a local harness test with a live returning planner and scripted workers. It has no official benchmark grade or Heuristic arm.

[Private replay](/home/lain/reports/lain-deepswe-20261225/review-decision/review.html) · [Skip decision](/home/lain/reports/lain-deepswe-20261225/review-decision/browser/decision-2-390.png) · [Cutoff](/home/lain/reports/lain-deepswe-20261225/review-decision/browser/decision-1-390.png) · [Terminal results](/home/lain/reports/lain-deepswe-20261225/review-decision/flash/terminal.json) · [Read-only audit](/home/lain/reports/lain-deepswe-20261225/review-decision/audit.json) · [Timings](/home/lain/reports/lain-deepswe-20261225/review-decision/timing.log)

## Matched repairs

Times are seconds to first verified proof / full owner wall. Each new pair and its earlier reference produced the same verified patch bytes. **Skip** means a delivered signal consumed by Lain. **Cutoff** means Flash exhausted its budget and the original plan continued.

| Repair | With prior timings | Without prior timings | Earlier fixed plan | Winner |
|---|---:|---:|---:|---|
| [Page count](/home/lain/reports/lain-deepswe-20261225/review-decision/flash/1) | 164.217 / 164.333 cutoff | 142.025 / 142.135 skip | 29.148 / 29.277 | Tool |
| [Normalize a label](/home/lain/reports/lain-deepswe-20261225/review-decision/flash/2) | 104.453 / 104.569 skip | 159.059 / 159.177 cutoff | 29.917 / 30.024 | Tool |
| [Handle negative counts](/home/lain/reports/lain-deepswe-20261225/review-decision/flash/3) | 164.496 / 164.607 cutoff | 170.635 / 170.742 cutoff | 35.070 / 35.223 | Late |
| [Keep a suffix](/home/lain/reports/lain-deepswe-20261225/review-decision/flash/4) | 173.929 / 174.047 cutoff | 176.164 / 176.278 cutoff | 34.575 / 34.691 | Late |
| [Convert seconds](/home/lain/reports/lain-deepswe-20261225/review-decision/flash/5) | 162.531 / 162.654 cutoff | 154.606 / 154.726 skip | 30.168 / 30.288 | Tool |
| **Mean** | **153.925 / 154.042** | **160.498 / 160.612** | **31.776 / 31.901** | |

History reached proof first in three pairs. The mean advantage was 6.572 s and the median was 2.235 s. The wall difference was 6.570 s on average. Repair 2 accounted for 54.607 s in favor of history. Excluding that one pair as a sensitivity check reverses the mean wall difference to 5.440 s slower. These five single samples per condition give no reliable evidence of learning or better allocation.

## Decision cost

| Mean seconds per owner unless marked | With prior timings | Without prior timings | Earlier fixed plan |
|---|---:|---:|---:|
| Opening through first backjump | 25.231 | 25.233 | 24.426 |
| Backjump to next worker grant | 121.632 | 128.124 | 2.448 |
| Within that gap, planner request to receipt | 111.487 | 118.067 | 0 |
| Whole session policy evaluations | 17.098 | 16.998 | 7.584 |
| Inference reservation | 111.042 | 117.628 | 0 |
| Wall outside reservations | 43.000 | 42.983 | 31.901 |
| Proof to solver close | 0.098 | 0.101 | 0.108 |
| Total grants including fixtures | 22 | 22 | 17 |
| Total single-support backjumps | 7 | 7 | 7 |
| Real calls / explicit skips / cutoffs | 5 / 1 / 4 | 5 / 2 / 3 | 0 / 0 / 0 |
| Total prompt / completion tokens | 8,447 / 18,486 | 6,366 / 19,472 | 0 / 0 |
| Reasoning tokens within completion | 18,464 | 19,448 | 0 |

Intervals overlap. Only reservation time and wall outside reservations add to the full wall. Subtracting the planner request interval leaves 42.555 and 42.545 s of wall, respectively. Relative to the earlier fixed plan, the extra policy evaluations cost about 9.5 s per repair. The dominant cost was the synchronous model call. Every cutoff spent all 4,096 tokens on reasoning. A larger cap could produce more replies while delaying work further. A better experiment would give the planner the timing observations at a decision it already needs to make, then let its Lain policy proceed on incoming evidence without a mandatory second decision point.

## Verification

The run started December 26 at 22:28:51 CET under `lain-test-65f3585bbed64586a38ff811c5cce6f7.service`. The [completion wake](/home/lain/reports/lain-deepswe-20261225/review-decision/wake.log) was queued. The watchdog exited successfully after 26 min 13.591 s with 1.0 GiB peak memory and no swap. Owner walls sum to 1,573.268 s. The [idle provider](/home/lain/reports/lain-deepswe-20261225/review-decision/post-idle.log) advanced from 416 to 426 completions. All ten accounts detached with zero held or unresolved usage. The audit matched each prompt, provider stream, returned action, Lain observation, worker check and patch to the journal. Both conditions preserved the planner's journal across the backjump. No worker's private shell output entered the planner prompt.

The [source check](/home/lain/reports/lain-deepswe-20261225/review-decision/terminal-hashes.log) matched all 738 files at termination. [Independent reconstruction](/home/lain/reports/lain-deepswe-20261225/review-decision/reconstructed) checked 44 orders and 152 lease events across all ten sessions with [fresh evaluators](../experiments/world-search/observatory/deepswe/check_timer.clj). After termination the audit gained an explicit check for the observed signal or cutoff and reproduced the same results. [Integrity checks](/home/lain/reports/lain-deepswe-20261225/review-decision/integrity.log) reproduced the audit and [replay](../experiments/world-search/observatory/deepswe/render_review_decision.py) byte for byte and rejected copies with altered timing input, signal, notice, stream, patch, balance or worker script. [247 focused tests](/home/lain/reports/lain-deepswe-20261225/review-decision/final-focused.log) passed. [Firefox](/home/lain/reports/lain-deepswe-20261225/review-decision/browser.log) exercised all 15 views at 390 and 1,344 pixels. The conditional second review was exercised only with scripted responses in this study. Live slot cancellation remains [unverified](2026-12-26-slot-release.md).

## Design

After a fixed candidate fails, [the Lain plan](../experiments/world-search/observatory/deepswe/review_decision.lain) invites the original planner to choose when to obtain a second opinion. It can start a review alongside the workers, wait for the review, skip it, yield or author a replacement plan. An unusable response leaves the original worker order in place. The [harness](../experiments/world-search/observatory/deepswe/review_decision.py) allows up to two real consultations per owner. The initial plan, any later replies and all worker candidates are fixtures. The failure, patch checks, DDB backjumps and final promotion use the actual harness.

For repair *i*, the history condition receives only the six columns of proof and wall times in milliseconds for the four other repairs in the [earlier comparison](2026-12-26-live-review.md). The blind condition gets no measurements. Both receive the current goal, candidate expressions, regression examples, active policy, budget, clock, public timeline and scoped failure. The [transport](../experiments/world-search/observatory/deepswe/review_transport.clj) records the prompts. History goes first on odd-numbered repairs. Each arm uses a fresh owner. The earlier fixed skip arm supplies a descriptive reference with no decision call and five grants. It was measured separately.

Count every attempt. Match proof and full wall differences only on byte-identical verified patches. Include the first decision, any second review, opening, policy, verification, synchronization and settlement. Distinguish an intentional decision from fallback, an offered revision from one applied, and early proof from actual reuse of a slot. The [read-only audit](../experiments/world-search/observatory/deepswe/audit_review_decision.py) joins the planner journal, prompts, model traffic, leases, proof and owner accounting.

## Setup

[Private evidence](/home/lain/reports/lain-deepswe-20261225/review-decision) includes the [five controls](/home/lain/reports/lain-deepswe-20261225/review-decision/controls.log), [247 focused tests](/home/lain/reports/lain-deepswe-20261225/review-decision/post-focused.log) and [watchdog log](/home/lain/reports/lain-deepswe-20261225/review-decision/flash.log). The controls verified skip, wait, concurrent review, yield and replacement on the suffix repair. They used scripted answers. The original Blazux instance was idle at 416 completed requests before launch. It was left unchanged.

Local `qwen3.8-flash-next`, 131,072 context, temperature 1.0, thinking on with xhigh effort, 4,096 generation tokens per call instead of the usual 12,288 for comparability with the prior study. Four slots, six grants including fixtures, 786,432 aggregate token ceiling, 180 s review window and two hours per owner. Watchdog limits are 6,144 MiB and four CPUs. One pass, no retries.

Workspace base `55e2c888b9c5ddcfd344da0d9bb95767b8db8915` plus local work. Runtime `9f8516b3706a2eaa6b1f8816fc4395dc9ff4af16` clean. The [738-file manifest](/home/lain/reports/lain-deepswe-20261225/review-decision/flash.sha256) has SHA-256 `476b66d49c9f345f5eaf88acc7d3319ad24520f9a57ff13e825397bba497cacc`. The [private source archive](/home/lain/reports/lain-deepswe-20261225/review-decision/flash.tar.gz) has SHA-256 `975e27e88cbfdb69b69a38d96eb1962ab79271e85fcb89a7a084716ccb569397`.
