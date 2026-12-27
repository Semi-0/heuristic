# Open Lain DeepSWE on Blazux

The [current measurement plan](PLAN.md) supersedes the earlier recommendation for short harness changes. Reserve five live trials for substantial local changes. See the [local results and session inventory](2026-12-26-measured-opening.md).

[Follow-up on timed delegation and memory](2026-12-26-delegation.md) reopens this interrupted journal read-only and tests five separate Flash handoff pairs. The pilot remains stopped.

## Stopped by request

**December 26, 13:25:50 CET. Interrupted and ungraded.** The user stopped the pilot to keep the current trajectory as a baseline for short orchestration feedback. No Autolith arm, next task or retry. The [stop notice](/home/lain/reports/lain-deepswe-20261225/pilot-open-32k/CANCELLED.md) supersedes the earlier completion message. The scheduler only notifies the thread. The private caller checks this notice before admission.

[Preserved private journal](/home/lain/reports/lain-deepswe-20261225/pilot-open-32k/baseline/solver/task/events.jsonl) · [Frozen source and inputs](/home/lain/reports/lain-deepswe-20261225/pilot-open-32k/baseline/frozen-inputs.tar.gz) · [Local replay](/home/lain/reports/lain-deepswe-20261225/pilot-open-32k/baseline/replay.html) · [Private Meshnet replay](https://100.83.165.122:8451/#deepswe) · [Stop audit](/home/lain/reports/lain-deepswe-20261225/pilot-open-32k/baseline/verified-stop.json)

The supervisor received SIGINT at 13:19:42 CET. The solver exited after 4,041.187 seconds and all four worker branches retired by 4,041.786 seconds. Three already dispatched requests took another 331.917 seconds from meter close until final settlement. Full wall was 4,373.277 seconds, including startup, planning, tools and cleanup. The [watchdog](/home/lain/reports/lain-deepswe-20261225/pilot-open-32k/baseline/watchdog.json) recorded interruption and exit 75. Both terminal records say interrupted. [Cleanup](/home/lain/reports/lain-deepswe-20261225/pilot-open-32k/baseline/cleanup.log) confirmed the five containers absent, five mounts released, two owners detached, no held tokens, the original provider idle, and 787 redacted events matching the served replay over TLS. The observer exited successfully.

The [complete journal analysis](/home/lain/reports/lain-deepswe-20261225/pilot-open-32k/baseline/stopped.json) covers all 1,767 events. The [provider audit](/home/lain/reports/lain-deepswe-20261225/pilot-open-32k/baseline/verify_stop.py) matched all 102 request traces to provider digests and checked their usage receipts. They spent 1,705,358 tokens. None ended at the token ceiling. Exactly 99 replies reached the solver. All 86 tool results appeared in a later request to their worker with a median dispatch delay of 2.167 seconds. Two were shared with peers. There was one architect request, one active policy, 15 invalid worker actions, zero policy revisions, zero candidate checks and no DDB refutation or backjump. No conclusion about resolution or speed relative to another solver is possible.

**Next measurement.** For short harness changes use five paired real Flash trials under matched inputs, model settings and resources. Counterbalance order. Report individual results, mean, median, spread, failures and time to the first useful, verified handoff. Account for planning, model calls, all verification, outstanding work and final release. Check whether a later decision actually used a partial result. An offline control can establish correctness of the harness but cannot measure changes in model behavior. Keep the stopped benchmark separate.

## First hour as a baseline for self-improvement

The benchmark setup, eligible slots, policy and model were left untouched. A [read-only checkpoint](/home/lain/reports/lain-deepswe-20261225/pilot-open-32k/baseline/hour.json) covers the first 3,600 seconds from timed assignment start, through 13:12:21 CET. Its [audit](/home/lain/reports/lain-deepswe-20261225/pilot-open-32k/baseline/check.py) reconstructed the same 1,714-event prefix twice. Every request matched a trace and context. There was no submitted patch or public proof by that cutoff. This is an interim observation, with no official verdict.

| Observation | First hour |
|---|---:|
| Model requests | 99 |
| Architect / worker requests | 1 / 98 |
| Left / right / tool / late worker requests | 24 / 20 / 30 / 24 |
| Architect reply / last of four first worker dispatches | 293.510 / 301.239 s |
| Time after that reply with no further architect turn | 3,306.490 s |
| Policy decisions / distinct active sources in requests | 102 / 1 |
| Tool results / selected in a later request from the sender | 83 / 83 |
| Median tool result to next selecting worker dispatch | 2.136 s |
| Shared results selected by all three peers | 2 |
| Invalid worker actions / strategy revisions | 15 / 0 |

All 99 model requests carried an elapsed and remaining clock. The 98 worker requests also had worker timing data. Selection means a projection included the result reference. It cannot prove a model understood the result. The worker latency ends at dispatch and excludes generation. No request reported a strategy trial or retained strategy.

The [pinned SCC task](https://github.com/datacurve-ai/deep-swe/blob/0b9fabbb63b9104d678fe965e1632f2dd9eaa2ea/tasks/scc-bounded-memory-spilling/instruction.md#L4) asks for inspection of record accumulation before implementation. The author chose four simultaneous initial surveys covering repository layout, multi-format output, CLI and per-file accumulation, and tests. The assignments requested read-only investigation. Workspaces remained writable. A direct opening without Lain source kept the [initial rule](../experiments/world-search/observatory/deepswe/open_initial.lain) in charge. The [runner](../experiments/world-search/observatory/portfolio_runner.lain) ordinarily offers ready workers another turn after a tool, with a path for worker-authored revisions. This path supplied no subsequent strategic review by the original architect. Elapsed time in the first prompt could not tell it how expensive its dispatch would become.

### A future comparison

Keep this original attempt as the control for a future intervention. A Lain policy could offer an optional, bounded author review after a chosen event or time. Supply elapsed and remaining time, current commitments, evidence that may be shared, unresolved obligations, unsuccessful actions and verified progress. The author may keep the policy, revise allocations, or test alternatives through [isolated Situations](../experiments/world-search/observatory/strategies.lain). Useful independent work should continue while review runs. Charge review delays, occupied slots and draining calls. Existing [timers](2026-12-26-author-timer.md), [graph revision](2026-12-26-evolving.md) and [rule reuse](2026-12-26-rule-reuse.md) have scripted evidence. They did not demonstrate a live strategy improvement here.

Use this prefix to check what information would actually have been available at a review. Replaying a different policy against the same past cannot determine what workers would subsequently have produced. A future live comparison needs matched inputs, accounting for all reviews, time to first submitted candidate, time through independent verification, grade and resolution. A decision to keep the current plan is valid. The number of revisions is diagnostic. No extra trial was launched.

## Proposed time bounds for delegated work

**Design for a later comparison. The running pilot stays unchanged.** Require the orchestrator to estimate the wall time to a stated milestone before it dispatches a subgoal. Let the strategy choose the duration, milestone, decomposition and response to expiry. A long assignment may have several milestones. A worker can report earlier when useful evidence arrives.

The [existing clock](../experiments/world-search/observatory/effect_port.py) exposes elapsed time to a [Lain plan](../experiments/world-search/observatory/route.lain). The optional timer belongs to a scheduling decision. Another decision can replace it. The [inference lease](../experiments/world-search/observatory/leases.lain) accounts for a request. Neither gives the entire delegated subgoal an independent deadline across tool calls and repeated grants.

### What the original trace could supply

[Cutoff analysis](/home/lain/reports/lain-deepswe-20261225/pilot-open-32k/baseline/cutoffs.json) uses the [same first-hour journal prefix](/home/lain/reports/lain-deepswe-20261225/pilot-open-32k/baseline/check.py) and measures elapsed time from the direct assignment at 294.132 seconds. These are observation points on an unchanged trace. They do not predict the results of enforcing the deadlines.

| Time after dispatch | Tool results | Exit zero | Shared with peers | Outstanding model requests |
|---|---:|---:|---:|---:|
| 1 minute | 9 | 6 | 0 | 4 |
| 5 minutes | 20 | 17 | 0 | 4 |
| 10 minutes | 39 | 35 | 1 | 4 |
| 30 minutes | 69 | 65 | 1 | 4 |

The first shared output arrived after 325.933 seconds. At five minutes there were already results from every worker. None of those results had been shared. An exit code of zero establishes only that the command succeeded. A mechanism that waits for the last model response to return a summary could miss a deadline or lose the work.

### Contract to test

1. **Dispatch.** A Lain plan attaches a stable subgoal identity, parent, required evidence, expected milestone and positive time estimate. Derive a deadline using elapsed time and the remaining parent budget. The assignment clock starts at dispatch and includes waiting, model, tools and synchronization. Neither a new model grant nor an unrelated decision resets it. Reject an unbounded grant before effects start.
2. **Partial progress.** Save scoped observations as they arrive. Link an explicitly shared finding to its evidence and assumptions, a reproducible check or checkpoint, outstanding uncertainty and a possible next split. Separate unverified reports from verified facts. Protect private command output, scratch work and incomplete model replies. A plan must be able to recover the last completed handoff without another model call.
3. **Expiry.** Wake the responsible continuation at the earliest deadline, even with no incoming result. Stop new work on the expired assignment. Do not silently renew it. Bound physical effects and continue accounting for draining requests until their release. Keep independent branches running. A time overrun is evidence about cost. Only a contradictory verification justifies a DDB refutation.
4. **Review.** Compare expected and actual duration, cost and achieved milestone. The orchestrator can accept the result, stop, extend explicitly with a new estimate, reassign, or fork a different decomposition from a retained Situation. Preserve the earlier estimate and identify any late result by its original assignment. Keep the parent wall clock intact.
5. **Learning.** Let Lain compare candidate strategies using observed time and verified outcomes. Score continued work and alternative decompositions with the same budgets. Count late results, useful partial work reused, repeated probes, calls, occupancy, review cost and verified solution time. Validate changes on held-out tasks before claiming transfer. No blanket requirement to revise after every dispatch.

Offline checks should cover a deadline during a model request, a busy tool, a missing handoff, several overlapping deadlines, a simultaneous verified result and expiry, explicit renewal, duplicate or late receipts, scoped evidence, and a successful sibling surviving a failed dispatch. A live evaluation must account for legitimate variability in model decisions.

## Opening checkpoint

**December 26, 2026, 12:14:54 CET checkpoint.** The first SCC assignment was running. One architect request occupied one of four available slots. Flash had yet to grant worker leases. No submission or independent grade had been recorded. No Autolith arm had started.

[Live private graph](https://100.83.165.122:8451/#deepswe) · [First request](/home/lain/reports/lain-deepswe-20261225/pilot-open-32k/opening.json) · [Launch](/home/lain/reports/lain-deepswe-20261225/pilot-open-32k/01/ddb-start.json) · [Wake receipt](/home/lain/reports/lain-deepswe-20261225/pilot-open-32k/01-ddb-wake.json)

## Fresh protocol

The user requested more room for reasoning on local Blazux. Both clients have 32,768 completion tokens per call, shared between reasoning and visible output. The local Pi profile for gx10-blazux/qwen3.8-flash-next specifies the same maximum. The 65,536 maximum in Pi belongs to a different IQ4 profile. The separate Wired goal replication used 8,192. The [stopped foreground pilot](2026-12-26-pilot.md#scc-interrupted-by-request) used 12,288. Exclude it from this comparison.

A 131,072-token context with 32,768 reserved leaves 98,304 for the request. The meter charges actual usage when a call settles. A longer response can delay tool feedback or hold a slot. The [earlier diagnostic](2026-12-26-experiments.md#guided-author-choice) spent 12,288 tokens on reasoning with no visible program. One such event cannot estimate how often a larger allowance helps.

- The [frozen settings](/home/lain/reports/lain-deepswe-20261225/pilot-open-32k/frozen.json) use qwen3.8-flash-next at temperature 1.0, thinking on and xhigh reasoning effort. Both arms have four physical inference slots, up to 512 requests and a total ceiling of 67,108,864 tokens. The open author can use fewer workers, issue tools, propose Lain networks and revise decisions. No outcome requires a particular team size or strategy.
- The [paired plan](2026-12-25-deepswe.md) covers ten tasks in nine repositories on GX10 ARM64. Each attempt includes setup, planning and work in its three hours, with a two-hour checkpoint. Collection has 300 seconds and the verifier has 1,800 seconds. Measure submission, elapsed time through independent verification and outer wall including release. Keep unsuccessful tasks in the denominator. Use the [paired comparison](2026-12-26-paired-clocks.md) for identical submission cohorts and repository sensitivity. A grade on one submitted patch cannot establish when the first correct edit occurred.
- The supervisor is capped at four CPUs and 6 GiB. Tools share two CPUs and 8 GiB. The [preflight](/home/lain/reports/lain-deepswe-20261225/budget-open/ready.log) found an idle original Blazux provider, the expected 18 local ARM64 images, active watchdog, 19.25 GiB of available memory and 235 GiB of free disk.

## Launch and observation

Pair 1 DDB started at 12:12:21 CET under `lain-test-a98768de89fa4ecfb59ccb17ac9d1801.service`. The [single-assignment caller](/home/lain/reports/lain-deepswe-20261225/pilot-open-32k/invoke.py) verifies the pins and refuses a repeated arm. The [scheduler receipt](/home/lain/reports/lain-deepswe-20261225/pilot-open-32k/01-ddb-wake.json) acknowledged a completion wake with a 16:12:21 CET monitoring deadline. [Follow-up](/home/lain/reports/lain-deepswe-20261225/pilot-open-32k/NEXT.md) requires checking the actual terminal, watchdog, settlement and cleanup before advancing. There is no automatic retry.

The [opening audit](/home/lain/reports/lain-deepswe-20261225/pilot-open-32k/check_opening.py) matched the task, selected Lain assembly, journal dependencies, private request trace, context reservation and provider request digest. The first request began 18.392 seconds after the assignment started. Its 2,433 prompt tokens plus 32,768 reserved completion tokens accounted for all 35,201 tokens held. This is a reservation, with no inference about the final response length.

The [observer](../experiments/world-search/observatory/deepswe/observe_pilot.py) follows the watchdog process via its file descriptor. The [private view](../experiments/world-search/observatory/deepswe/pilot_view.html) reads the configured completion allowance and shows the most recent event time separately from the snapshot time. The [served snapshot](/home/lain/reports/lain-deepswe-20261225/pilot-open-32k/observer/verified.log) was two seconds old, with eight graph events. Raw events returned HTTP 404 and a foreign origin returned HTTP 403. The SWE, Flash and allocation snapshots matched. A [browser check](/home/lain/reports/lain-deepswe-20261225/pilot-open-32k/observer/browser.log) exercised graph, timeline, prior event and return to live on the downloaded page at [1344 pixels](/home/lain/reports/lain-deepswe-20261225/pilot-open-32k/observer/served/graph-1344.png) and [390 pixels](/home/lain/reports/lain-deepswe-20261225/pilot-open-32k/observer/served/graph-390.png). The earlier [interrupted replay](/home/lain/reports/lain-deepswe-20261225/pilot-open-32k/observer/before/index.json) is preserved separately.

## Verification before launch

Heuristic base `55e2c88` plus [623 frozen hashes](/home/lain/reports/lain-deepswe-20261225/pilot-open-32k/frozen.sha256). Clean runtime `9f8516b`, zero kernel changes. [279 DeepSWE tests](/home/lain/reports/lain-deepswe-20261225/budget-open/python.log) passed. The [20 offline client bindings](/home/lain/reports/lain-deepswe-20261225/budget-open/bindings.json) were identical to the earlier open bindings. Only the output ceiling changed in the open catalog. The [scripted control](/home/lain/reports/lain-deepswe-20261225/budget-open/control.log) reserved 32,768 in both contexts and verified the local fixture in 20.230 seconds.

[Freeze](../experiments/world-search/observatory/deepswe/pilot.py) and [audit](../experiments/world-search/observatory/deepswe/pilot_metrics.py) both take `--output 32768` for this protocol. The older default stays 12,288. The [task adapter](../experiments/world-search/observatory/deepswe/task_adapter.py) passes the metered value to the [Lain bridge](../experiments/world-search/observatory/swe/bridge.clj) and [Autolith ACP](../experiments/world-search/observatory/deepswe/acp_control.py). A live Autolith request remains to be verified.
