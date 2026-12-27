# Showing workers how to request a review

December 27, 2026. **The responsive Lain policy now tells a worker how to send partial evidence to the planner.** The worker can keep solving independently. No new Flash call or benchmark was launched. The [DDB and Autolith comparison](2026-12-27-autolith-comparison.md) remains unscored.

[Private replay](/home/lain/reports/lain-deepswe-20261225/worker-review-option/replay.html) · [Message and schedule comparison](/home/lain/reports/lain-deepswe-20261225/worker-review-option/check.json) · [Updated catalog](/home/lain/reports/lain-deepswe-20261225/worker-review-option/catalog.json) · [Current bindings](/home/lain/reports/lain-deepswe-20261225/worker-review-option/bindings.json)

## The gap in the previous messages

In the [earlier controls](2026-12-26-responsive-entry.md), a worker received a generic signal manual, the current plan source, the architect's name and its own evidence. The planner's reference explained the review option. The worker had to connect the policy's `signal-review` observation to a signal named `review`, and address a message to the architect to include evidence. A scripted worker already knew the convention.

The [Lain policy](../experiments/world-search/observatory/deepswe/responsive_initial.lain) now puts the following example in the grant's `experiment.brief.review` field before a consultation. The explicit recipient matters because command output remains private by default.

```json
{"action":"signal","name":"review","to":["architect"],"message":"..."}
```

The example is advisory. It appears when the architect is available, a worker gets a credit, no review signal is visible and the available grants and calls after the proposed work leave room for the review rule. A later request still depends on remaining time and resources. The continuation after a review no longer issues that hint. A replacement policy controls its own feedback rules. The policy source still contains the example while it is active. Only the structured field indicates a current invitation. The [host message transport](../experiments/world-search/observatory/dialogue.py), worker choices, grant rules and kernel are unchanged.

## Evidence and cost

The existing [scripted control](../experiments/world-search/observatory/deepswe/responsive_control.py) checked each serialized outgoing message. In each case exactly the first worker request received the structured hint. No consultation, subsequent worker request or replacement policy received it. The [earlier control recordings](/home/lain/reports/lain-deepswe-20261225/worker-review-option/old-check.log) remain verifiable against their pinned original entry. All three kept the same ordered grants, number of model requests, revisions and verified patch as before.

| Existing case | Recipient | Slots | Scripted calls | Public proof, s | Full wall, s |
|---|---|---:|---:|---:|---:|
| Correction after incomplete start | Tool | 4 | 3 | 24.969 | 25.077 |
| Planner yields | Left | 1 | 4 | 27.777 | 27.921 |
| Planner and worker overlap, then Tool takes over | Left | 4 | 5 | 30.295 | 30.452 |

These checks used the isolated Git fixture with a 110 s budget, 24 calls, 131,072 context tokens, 12,288 output tokens and 3,145,728 total tokens. Responses were fixed. There was no sampling or independent DeepSWE grade. The [new policy](/home/lain/reports/lain-deepswe-20261225/worker-review-option/current.json) adds 918 UTF-8 bytes of source to the [previous entry](/home/lain/reports/lain-deepswe-20261225/participant-clock/current.json). The first worker messages serialized to 1,318–1,319 more bytes than the original controls, including escaping, the hint and other changing fields. Later worker messages using that entry grew by 1,095–1,096 bytes. These counts do not measure provider token use or prove that a real model will request a review.

- [Fresh evaluators](/home/lain/reports/lain-deepswe-20261225/worker-review-option/restore.log) reproduced 12 orders and 44 lease events. [Firefox](/home/lain/reports/lain-deepswe-20261225/worker-review-option/browser.log) exercised the local replay at 1,344 and 390 pixels.
- [Updated input inspection](/home/lain/reports/lain-deepswe-20261225/worker-review-option/bindings.log) rejected the stale entry, accepted the current one and matched all 20 client and grader bindings. The current DeepSWE candidate still uses qwen3.8-flash-next, xhigh thinking, temperature 1.0, four slots, 512 calls, 131,072 context, 32,768 output and 67,108,864 aggregate tokens. Only the initial Lain policy changed from the earlier comparison catalog.
- [Scoring checks](/home/lain/reports/lain-deepswe-20261225/worker-review-option/verify.log) preserved the stopped SCC history and produced no speed estimate. [50 DeepSWE checks](/home/lain/reports/lain-deepswe-20261225/worker-review-option/clocks.log) and [nine SWE compatibility checks](/home/lain/reports/lain-deepswe-20261225/worker-review-option/compatibility.log) passed. Workspace base `55e2c88` plus [local edits](/home/lain/reports/lain-deepswe-20261225/worker-review-option/sources.sha256), runtime `9f8516b` clean.

The open question is whether live workers share useful partial progress early enough to change a later decision while preserving verified resolution. Measure the actual signal, delivery to planner context, subsequent decision, next worker request, time through independent grade and settlement of late work. A direct success without review remains valid.
