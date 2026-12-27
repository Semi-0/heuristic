# Releasing a model slot after Lain withdraws a grant

December 26, 22:16 CET. Both OpenSession controls verified the suffix repair from the [live review comparison](2026-12-26-live-review.md). The single-slot plan reused the reservation for a different hypothesis. The four-slot plan withdrew an obsolete review at proof. All model responses and usage were simulated over loopback HTTP. The original Blazux instance is unchanged. No model generation, official task, grade, Heuristic comparison or kernel change.

[Private replay](/home/lain/reports/lain-deepswe-20261225/slot-release/final/control.html) · [Session and meter times](/home/lain/reports/lain-deepswe-20261225/slot-release/final/timing.log) · [Replacement journal](/home/lain/reports/lain-deepswe-20261225/slot-release/final/replace/events.jsonl) · [Withdrawal at proof](/home/lain/reports/lain-deepswe-20261225/slot-release/final/proof/events.jsonl)

## What the controls prove

The [one-slot plan](../experiments/world-search/observatory/deepswe/withdraw.lain) uses the existing handoff, timer, focus and predicate combinators. Right's candidate fails. Lain starts Tool, requests a wake after three seconds and changes the preferred hypothesis to Late. The host can only carry out the grant or withdrawal. The [four-slot plan](../experiments/world-search/observatory/deepswe/overlap_review.lain) starts a separate planner review while the incumbent continues. Tool fails and Late succeeds through another backjump.

| Session clock in seconds | Single slot | Four slots |
|---|---:|---:|
| First backjump | 22.489 | 23.033 |
| Tool granted | 23.842 | 25.635 |
| Timer | 26.851 | — |
| Withdrawal | 27.920 | 33.542 |
| Retired response | 28.193 | 33.834 |
| Late granted | 28.930 | 30.571 |
| Verified | 31.645 | 33.542 |
| Session wall | 31.741 | 33.939 |
| Meter close | 31.743 | 33.941 |

In the [single-slot ledger](/home/lain/reports/lain-deepswe-20261225/slot-release/final/replace/leases.jsonl) the decision withdrawing Tool issued zero grants. The physical response arrived before Late got its grant. The [meter](/home/lain/reports/lain-deepswe-20261225/slot-release/final/replace/meter.jsonl) held all 4,104 reserved tokens through HTTP acknowledgement. It debited eight prompt tokens and two completion tokens on receipt of the original stream's terminal evidence. The next reservation started 939 ms after settlement and had a new ID. Total simulated charge was 20 tokens. The [proof withdrawal](/home/lain/reports/lain-deepswe-20261225/slot-release/final/proof/meter.jsonl) settled a single 10-token charge. Both controllers ignored the obsolete response. Neither exposed a provider identifier to the task journal or lease history.

The stub deliberately delays its terminal event by 200 ms after acknowledgement. Both measured gaps were 203 ms. The two clocks start separately, and the controls ran concurrently. These checks cover ordering and resource ownership. They do not predict Flash latency. The [first proof](/home/lain/reports/lain-deepswe-20261225/slot-release/proof.log) and [first replacement](/home/lain/reports/lain-deepswe-20261225/slot-release/replace.log) also succeeded before the final trace checks were added.

## Why this is opt-in

[All five previous joint grants](2026-12-26-live-review.md) reached proof before Flash replied. The average remaining wait for retirement was 111.810 s. The [installed API routes](/home/lain/reports/lain-deepswe-20261225/slot-release/routes.json) on the original vLLM 0.32.0 service expose cancellation for background Responses. The streamed chat route has no request-specific abort endpoint in that configuration. Its installed scale-out router can add `/inference/v1/abort_requests` when enabled at server launch. The running service was left in place. Stopping a local reader would lose evidence of how much work ran upstream.

1. The trusted owner may enable `abortable=True` on [assignment or once](../experiments/world-search/observatory/deepswe/task_owner.py) for a compatible HTTP provider. The default retains normal draining. The native Unix client has no such opt-in. The [owner channel](../experiments/world-search/observatory/supervision.py) advertises the capability. There is no model-facing stop or settlement endpoint.
2. On a committed Lain cancellation in an order or at proof, the [port](../experiments/world-search/observatory/solve_port.clj) resolves only its [owned lease](../experiments/world-search/observatory/allocation_pool.clj). The [bridge](../experiments/world-search/observatory/swe/bridge.clj) transmits the private ID separately from public events. [SolveSession](../experiments/world-search/observatory/solve_session.py) removes it before recording a decision and forwards it by the private control socket. The policy never receives a provider ID.
3. The [gateway](../experiments/world-search/observatory/inference.py) waits for a matching upstream stream and requests an abort once. A failed control POST leaves that reader running. The response to the control POST cannot free capacity. The original stream must supply a recognized finish reason, matching usage and its terminal marker. An abort finish requires a matching withdrawal. Missing or inconsistent evidence holds the reservation and closes admission. The [meter](../experiments/world-search/observatory/meter.py) and [provider ledger](../experiments/world-search/observatory/supply.py) charge the original request once. In the meter, `cancelled` continues to mean client disconnection. `finish=abort` identifies an aborted stream.
4. The [renderer](../experiments/world-search/observatory/deepswe/render_withdrawal.py) reconciles the model traces, request digests, charge database, grants, checks and endings before rendering the [Observatory](../experiments/world-search/observatory/deepswe/pilot_view.html). Compare the withdrawal with the release and inspect the next worker's parents. The replay shows fixed programs and timing only.

## Verification and limits

Fresh evaluators reproduced [four decisions and 15 lease events](/home/lain/reports/lain-deepswe-20261225/slot-release/final/replay-proof.log) at proof and [five decisions and 17 lease events](/home/lain/reports/lain-deepswe-20261225/slot-release/final/replay-replace.log) for replacement. [Integrity checks](/home/lain/reports/lain-deepswe-20261225/slot-release/integrity.log) reproduced the page byte for byte and rejected seven altered records. [Browser checks](/home/lain/reports/lain-deepswe-20261225/slot-release/final/browser.log) exercised both controls at 1,344 and 390 pixels, including the link from release to replacement and the absence of future events at withdrawal.

[242 focused tests](/home/lain/reports/lain-deepswe-20261225/slot-release/final-focused.log) passed. The [HTTP tests](../experiments/world-search/observatory/deepswe/test_withdrawal.py) cover withdrawal before the first byte, unknown and duplicate IDs, refusal of early reuse, normal completion after a rejected stop, a missing terminal marker, an unsolicited abort, a mismatched stream and a changed accounting record. A one-slot archive test initially found a fixed four-slot assertion in the [diagnostic owner](../experiments/world-search/observatory/deepswe/provider_control.py). It now checks the declared limit. The [prior live audit](/home/lain/reports/lain-deepswe-20261225/slot-release/previous-live.json) reproduced byte for byte with the updated reader.

[Workspace source hashes](/home/lain/reports/lain-deepswe-20261225/slot-release/sources.sha256) include local changes on base `55e2c88`. Runtime `9f8516b` stayed clean. The controls allow five grants, 655,360 total tokens, context 131,072 and 4,096 output tokens per call. Temperature 1, thinking enabled and xhigh effort are validated as request fields. The [local counting override](../experiments/world-search/observatory/deepswe/withdraw_transport.clj) reports eight input tokens. It is confined to the stub.

The next live comparison needs a compatible provider. Reconcile one terminal stream per withdrawal, measured usage, available engine capacity and replacement progress under the same budgets. Count a normal finish after a rejected or late abort as normal completion. Retain the five original no-review controls and blocking and concurrent measurements as historical references.
