# Making planner time available to Lain

December 27, 2026. **A Lain continuation changed whether it invited the planner when only the previous request duration changed.** The worker remained in both proposals. This was an offline reconstruction from recorded decisions. No grants were issued, no new model call was made and the interrupted DeepSWE assignment remains closed.

[Reconstructed observations](/home/lain/reports/lain-deepswe-20261225/participant-clock/reconstruct.log) · [Isolated proposals](/home/lain/reports/lain-deepswe-20261225/participant-clock/proposal.log) · [Earlier review timings](2026-12-27-feedback-clocks.md)

## Why the clock mattered

The [journal](../experiments/world-search/observatory/swe/bridge_session.py) already tracked each model request from dispatch to its matching receipt. The [effect boundary](../experiments/world-search/observatory/effect_port.py) asked for durations for workspace owners only. An author without a workspace was omitted, even when the Lain plan had enabled consultations.

Plans that opt into both the clock and reconsideration now include the registered consultant in the clock sample. `:roster :clock-roles` identifies whose time is reported. The available consultants and workspace owners stay separate. A pending request stays observable while the planner is busy. The [isolated evaluator](../experiments/world-search/observatory/worker.clj) checks that all workspace owners are present and that the clock matches its declared roster. The [observer](../experiments/world-search/observatory/deepswe/observe_pilot.py) accepts only model durations for the architect. Calls that request no clock retain the original behavior. The same timing data is available to the policy and the agents receiving that decision.

The [Lain library](../experiments/world-search/observatory/history.lain) supplies `plan:time` and the new optional `plan:within-time`. The [responsive manual](../experiments/world-search/observatory/deepswe/responsive_prompt.txt) describes both. The forecast lives in an author-supplied network. A reserve is a quantity of time the author wants to leave for later work. The predicate rechecks the remaining budget when called. No host code chooses a budget, estimator, team or fallback.

```clojure
(define forecast
  (network [rows b] (plan:time b "architect" :last-model-ms 120000)))
(define allow (plan:within-time forecast 7080000))
(define plan
  (plan:consult-once allow 180000 (plan:team (data:vector "tool"))))
```

This [example](/home/lain/reports/lain-deepswe-20261225/participant-clock/proposal.clj) leaves 118 minutes of the two-hour budget for subsequent work, effectively asking whether the forecast fits the first two minutes. These numbers belong to the demonstration. The predicate checks a forecast and does not enforce a deadline or cancel work. The consultation has its separate 180 s bound. The last request can be the initial author call, a later review or a retired call. An author can choose a different estimator, inspect pending time via `:model-ms` or ignore this signal.

## What the evidence shows

The [archived fourth repair](2026-12-26-live-review.md#flash-chose-late-twice-on-the-suffix-repair) supplied two observations. The first planner call used a scripted reply. The subsequent review was a real Flash call. Using the last settled duration as a forecast deliberately exposes their difference.

| Decision input | Remaining, s | Available after reserve, s | Last planner request, s | Proposed credits |
|---|---:|---:|---:|---|
| Before review | 7,175.082 | 95.082 | 1.657 | Tool and architect |
| After review | 7,108.762 | 28.762 | 63.604 | Tool |
| Same later board, earlier duration substituted | 7,108.762 | 28.762 | 1.657 | Tool and architect |
| Same later board, duration absent | 7,108.762 | 28.762 | 120.000 fallback | Tool |

Each offer was evaluated from the same opening with an independent continuation. In the last two rows the only changed input was the previous planner duration. The [proposal log](/home/lain/reports/lain-deepswe-20261225/participant-clock/proposal.log) contains the actual offers. The example is an authored control. Flash did not invent this rule, and no counterfactual workers ran. These results establish that the policy can act on timing evidence. They cannot establish effectiveness or a speed advantage.

The [reconstruction](/home/lain/reports/lain-deepswe-20261225/participant-clock/reconstruct.py) passed recorded journal events through the original activity clock and the updated effect boundary. It compared all existing worker fields, matched planner times independently by request ID and checked that eligible workers were unchanged. It covered **169 scheduled decisions** from 102 in the stopped SCC task, 55 in the fifteen earlier review sessions and 12 in the three responsive controls. The original SCC opening cost 275.117 s from request to reply. That duration exceeds 180 s, but the opening and a later consultation can be quite different. On SCC there was no later planner request. The historical decisions never saw these additional readings.

The earlier local reviews used qwen3.8-flash-next, thinking on with xhigh effort, temperature 1, 131,072 context tokens, four slots and a 4,096-token review cap. The [stopped SCC setup](2026-12-26-open-blazux.md#fresh-protocol) used a 32,768-token cap. The [responsive controls](2026-12-26-responsive-entry.md) had scripted replies only. The [current catalog](/home/lain/reports/lain-deepswe-20261225/participant-clock/catalog.json) retains all ten paired tasks and budgets. The planner manual digest changed. [All twenty bindings](/home/lain/reports/lain-deepswe-20261225/participant-clock/bindings.log) matched before launch. The catalog does not pin the entire workspace.

## Verification and limitations

The [clock check](../experiments/world-search/observatory/deepswe/check_time.clj) initially concatenated the library and policy and exceeded the single-source limit. It now uses the normal two-file contract. A new fallback implementation also left the plan unresolved in the isolated evaluator. The existing nested lookup already handles a missing role, so that change was removed. The [isolated checks](/home/lain/reports/lain-deepswe-20261225/participant-clock/clocks.log) cover an exact fit, one millisecond short, a missing duration, zero, legacy clocks and five rejected shapes. [125 focused tests](/home/lain/reports/lain-deepswe-20261225/participant-clock/focused.log) passed. The [responsive auditor](../experiments/world-search/observatory/deepswe/responsive_control.py) can use `--frozen` with the [original snapshot](/home/lain/reports/lain-deepswe-20261225/responsive-entry/current.json) to validate the previous manual. Frozen source never enters an active client.

Workspace base `55e2c888b9c5ddcfd344da0d9bb95767b8db8915` plus local work, [source hashes](/home/lain/reports/lain-deepswe-20261225/participant-clock/sources.sha256), clean runtime `9f8516b3706a2eaa6b1f8816fc4395dc9ff4af16`. Zero kernel changes.
