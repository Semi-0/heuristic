# Returning a direct command status to its sender

[The next local check](2026-12-27-early-opening.md) retains this status mechanism and changes the initial planning allowance.

[Open the private goal graph](/home/lain/reports/lain-deepswe-20261225/dispatch-outcome-20261227/replay.html). Follow **Late · Tool failed** to **Exit returned** and **Architect · Exit received**. The worker's separate branch leads to **Late · Tool feedback**. These paths connect one failed operation to two different views of it.

| Replay clock | Event |
| --- | --- |
| 31.604 s | The planner's recorded opening launched the unavailable operation `coral+submit`. |
| 41.668 s | The operation returned exit 1. Its diagnostic stayed in the worker's history. |
| 41.671 s | The sender's private journal gained the status, worker identity and reference to the original dispatch. |
| 46.875 s | The worker request included the error text and the assignment. |
| 99.097 s | The planner's first timed review included the dispatch and exit 1. The recorded planner reply yielded. |
| 106.091 s | The recorded worker action issued the valid `coral` operation. Its exit stayed with the existing worker action. |
| 108.484 s | The local verifier accepted the same patch. Solver wall through release was 108.700 s. |

The journal update took 3 ms after the output event. Actual delivery to the planner took 57.429 s. The Lain policy kept the existing timer and 900 s worker deadline. This change adds no immediate wake or extra model grant. A command exit supplies evidence about execution. Only independent verification can establish a repair or refute a candidate. Withdrawing the dispatch in a copy of memory hid its dependent status while keeping the worker's tool history available.

The [40-event replay](../experiments/world-search/observatory/deepswe/dispatch_outcome_replay.py) agreed with the live projection on status and support links. Firefox verified both paths, timeline controls and proof at 390 and 1,344 pixels. The [boundary checks](/home/lain/reports/lain-deepswe-20261225/dispatch-outcome-20261227/negative.log) rejected a shared audience, missing origin, invalid opt-in, wrong parent and wrong destination. All 61 focused dialogue and observer tests passed.

## Readiness and limits

At 17:51 CET Blazux was idle with 548 completed requests. The scheduler and watchdog were active. All nine ARM64 image digests matched, as did the ten task pairs and twenty mocked client bindings. Four slots per arm, 131,072 context tokens and up to 32,768 output tokens per call. The local fixture capped grants at nine and simulated token counts. The paired setup allows 512 calls per arm and three hours through submission with a two-hour checkpoint and separate grading. No new grades. The [previous SCC timeout](2026-12-27-paired-settlement.md) remains closed.

The earlier live run spent 806.080 s before its first command. The replay skips its invalid first proposal, uses recorded choices and holds the worker for the first review. These clocks cannot measure a speedup or establish how Flash would act on the new status. A fresh authorized pair can measure actual planning, review, settlement and independent outcomes before any wider campaign.

Workspace base `55e2c88` with local additions. Kernel `9f8516b3706a2eaa6b1f8816fc4395dc9ff4af16` unchanged. [Source and evidence checksums](/home/lain/reports/lain-deepswe-20261225/dispatch-outcome-20261227/sources.sha256) include the staged portfolio, replay requests, proof, checks and [service inspection](/home/lain/reports/lain-deepswe-20261225/dispatch-outcome-20261227/services.log). The hosted observer and historical journals were unchanged.

**Passed at 17:49:35 CET.** The worker saw the original error. The planner received a private exit code for its own command plus the dispatch reference. The recorded correction still verified. [Independent reader](../experiments/world-search/observatory/deepswe/audit_dispatch_outcome.py) matched the two patch files, three grants and closed leases. The watchdog recorded exit 0 without interruption. Service runtime was 108.900 s with 1.3 GiB peak memory and no swap use.

## Scope and first checkpoint

December 27, 17:47 CET. Started one local replay under watchdog `lain-test-627c024287f24ec3a0c160fd99f976a5.service` with 3 GiB and two CPUs. The [live Flash exercise](2026-12-27-live-pace.md) exposed a missing result in both planner reviews. Reuse its accepted opening, first review and worker correction. Hold the correction until the review yields. Require sender-only status in the review, private diagnostics in the worker context, a matching independently checked patch and settled leases. No new provider calls or benchmark tasks.

The [staging script](../experiments/world-search/observatory/deepswe/stage_dispatch_outcome.py) installs a separate `receipted` portfolio in `/home/lain/projects/lain-dispatch-tested-20261227`. [The Lain network](../experiments/world-search/observatory/dispatch_outcome.lain) opts the private opening command into [the effect and projection changes](../experiments/world-search/observatory/deepswe/dispatch-outcome.patch). [The recorded-input check](../experiments/world-search/observatory/deepswe/check_dispatch_outcome.py) uses a local transport with the inference port set to 1. Evidence is under `/home/lain/reports/lain-deepswe-20261225/dispatch-outcome-20261227`.
