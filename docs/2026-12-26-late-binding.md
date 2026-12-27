# Late-bound teams and specialist handoff

[A follow-up comparison](2026-12-26-rule-reuse.md) uses source definitions to avoid repeating known searches after reconstruction. Use the [new historical verifier](/home/lain/reports/lain-deepswe-20261225/rule-reuse/check.sh) for the current study library.

December 26, 2026. **A plan can pass computed worker names directly to `plan:team`.** One Lain author used the search results to dispatch two workers. A second author used the search order to choose one specialist and handed off on a matching refutation. Both are scripted examples using the same installed [open portfolio](../experiments/world-search/observatory/portfolios/open.toml). The author can still supply literal names and skip search.

[Scheduling and handoff log](/home/lain/reports/lain-deepswe-20261225/late-binding/final.log) · [Decision replay](/home/lain/reports/lain-deepswe-20261225/late-binding/final-replay.log) · [Verification](/home/lain/reports/lain-deepswe-20261225/late-binding/verified.txt) · [Source hashes](/home/lain/reports/lain-deepswe-20261225/late-binding/sources.sha256)

## Composition

The [earlier study](2026-12-26-study.md) needed a [lower-level grant](/home/lain/reports/lain-deepswe-20261225/late-binding/before/desks.lain) to consume late results. The [current example](../experiments/world-search/observatory/fixtures/desks.lain) looks up the workers for the feasible pairs directly.

```clojure
(define plan (plan:team (data:values desks (data:get chosen :answers))))
```

[Dispatch](../experiments/world-search/observatory/incremental.lain) now creates a policy before the names arrive. It rejects duplicate names when selecting the offer. The [agenda](../experiments/world-search/observatory/agenda.lain) checks membership on the current roster, keeps running workers and grants a prefix of ready names that fits. The trusted [lease ledger](../experiments/world-search/observatory/leases.lain) still decides whether to accept a proposal. Three stale submissions left the captured author unchanged. Unknown and duplicate names invalidated both literal and computed teams.

The [second composition](../experiments/world-search/observatory/fixtures/meeting_handoff.lain) uses the same [ordering experiment](../experiments/world-search/observatory/fixtures/meeting.lain) to prioritize specialists. The [routing combinators](../experiments/world-search/observatory/route.lain) first select a network and then invoke it. `plan:when` chooses between two networks over the same rows and board. `plan:route` invokes either the current policy on the new board or the next plan with the consumed history. A matching refutation is this author's condition. No particular event or strategy is required by the evaluator.

| Constraint | First specialist | After unrelated refutation | After worker claim | After matching refutation | Same evidence again |
|---|---|---|---|---|---|
| Room 2 | venue | venue | venue | calendar | calendar |
| Hour 2 | calendar | calendar | calendar | venue | venue |

These ten **proposals** used synthetic rows. The fresh evaluator replayed one continuation after transfer and another immediately before transfer. An unrelated refutation named the other worker. A worker claim used the public label `signal-refutation`. Neither could displace the selected specialist. No specialist request was sent.

## Measurements

The [test](../experiments/world-search/observatory/check_study.clj) separately submitted three offers to the ordinary allocator, with three available slots and six local credits. Each request ran a local callback that returned its role. Six receipts arrived and no busy requests remained. The task had two possible hours and two possible rooms. The script selected the ordering by number of assignments and checked both sets of answers against independent enumeration.

| Input | First domain retained | Assignments, incumbent / challenger | Issued roles | Idle | Dispatch through both receipts |
|---|---|---|---|---:|---:|
| Room 2 | room | 5 / 4 | one-two, two-two | 1 | 15.671 s |
| Room 2 again | room | 4 / 5 | one-two, two-two | 1 | 17.706 s |
| Hour 2 | hour | 5 / 4 | two-one, two-two | 1 | 11.233 s |

Dispatch time includes sampling, isolated planning, both trials, stale rejection, allocation and local completion. Each decision used nine assignments across the two trials. The separate audit took 13.183, 10.544 and 10.407 seconds. Its outputs checked the retained source history and did not choose the actual workers.

| Same occupied board | Setup and bindings | Source evaluation | Result | Evaluator total |
|---|---:|---:|---:|---:|
| Live continuation | 0.004 s | <0.001 s | 0.450 s | 0.454 s |
| Reconstructed continuation | 1.664 s | 9.083 s | 0.452 s | 11.199 s |

Both read-only proposals retained `one-one` and granted only `one-two` on a two-slot board. A separate readiness change produced only `two-two` in 0.474 s. These phase totals exclude process launch and transport. Restoring from source repeats both searches. The difference is one observation under concurrent offline load. The full scheduling and handoff check recorded 190.134 s from preparation through assertions, excluding outer JVM launch and final shutdown. No speedup against Heuristic follows from it.

## Diagnosis and checks

- The [first comparison](/home/lain/reports/lain-deepswe-20261225/late-binding/matrix.log) reproduced the [earlier recovery regression](2026-12-26-study.md). Moving only the roster check preserved the handoff. Selecting a policy from a record before applying it lost the wake. [Both alternatives](/home/lain/reports/lain-deepswe-20261225/late-binding/warm.log) that validated offers at dispatch preserved the handoff. Deferring the duplicate check in `plan:dispatch` also preserves the existing lower-level agenda contract.
- The [combined case](/home/lain/reports/lain-deepswe-20261225/late-binding/handoff.log) stalled on the first unrelated refutation. A [literal list or unconditional stay](/home/lain/reports/lain-deepswe-20261225/late-binding/isolate.log) worked. Changing [only the inner choice](/home/lain/reports/lain-deepswe-20261225/late-binding/when.log) or [only the outer transfer](/home/lain/reports/lain-deepswe-20261225/late-binding/route.log) still failed. [Selecting callables at both levels](/home/lain/reports/lain-deepswe-20261225/late-binding/gates.log) passed. This isolates a working composition. It does not identify a general compiler defect.
- The [final replay](/home/lain/reports/lain-deepswe-20261225/late-binding/final-replay.log) reproduced all 31 decisions from the [seven earlier scripts](2026-12-26-open.md). The [eight open controls](/home/lain/reports/lain-deepswe-20261225/late-binding/final-law-open.log), [agenda](/home/lain/reports/lain-deepswe-20261225/late-binding/law-agenda.log), [incremental allocation](/home/lain/reports/lain-deepswe-20261225/late-binding/law-incremental.log), [reserve](/home/lain/reports/lain-deepswe-20261225/late-binding/law-reserve.log), [restart](/home/lain/reports/lain-deepswe-20261225/late-binding/law-restart.log) and [46 focused Python tests](/home/lain/reports/lain-deepswe-20261225/late-binding/final-suite.log) passed. The four other profiles were byte-identical across the final routing change.
- Worktree base `55e2c88`, embedded runtime `9f8516b`. Only Lain dispatch and routing, examples, tests and documentation changed. [Verify the receipts and historical sources](/home/lain/reports/lain-deepswe-20261225/late-binding/check.sh) or [repeat the offline checks](/home/lain/reports/lain-deepswe-20261225/late-binding/offline.sh). No kernel edit, model call, sampling setting, live benchmark or external grade applied. The [SCC interruption](2026-12-26-pilot.md#scc-interrupted-by-request) stands. Voluntary use by Flash and matched time to a verified solution remain unmeasured.
