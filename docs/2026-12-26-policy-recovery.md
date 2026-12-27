# When an active Lain plan cannot decide

The [later delivery controls](2026-12-26-refutation-feedback.md) require the correct rejection in the receiving prompt before the scripted recovery can progress. The original controls below used fixed replies.

Three [scripted controls](/home/lain/reports/lain-deepswe-20261225/policy-recovery/control-1.log) reproduced failures of accepted policies and verified a repair in every case. The [private replay](/home/lain/reports/lain-deepswe-20261225/policy-recovery/recovery.html) links the grant that offered an alternate, the rejected decision and the accepted replacement. No provider, benchmark assignment, external tool or grade was involved. These controls are separate from the [five live Flash pairs](2026-12-26-generation-feedback.md).

## An author can choose a second plan

The first allocation can be valid even when a plan fails on a later observation. Previously, a rejected revision left the incumbent intact, but a rejected decision from that incumbent ended the solve. The new [constructor](../experiments/world-search/observatory/route.lain) lets the author specify an alternate. Both arguments are Lain plans.

```clojure
(define plan (plan:rescue 7 primary alternate))
```

The plan chooses the label and the alternate. A primary offer carries a label only while the guard applies. [Allocation validation](../experiments/world-search/observatory/allocation.clj) checks that the label is an integer from 0 to 65535 on a continuing plan with a roster and timeline. The [solve port](../experiments/world-search/observatory/solve_port.clj) records the label only on acceptance. An invalid new proposal cannot replace the incumbent, select an alternate or spend a grant.

On a failed wake, the [effect adapter](../experiments/world-search/observatory/effect_port.py) relays a scalar receipt through the [bridge](../experiments/world-search/observatory/swe/bridge.clj). The [Lain orchestration](../experiments/world-search/observatory/portfolio_runner.lain) asks for reentry on that order before counting grants or resuming a deferred worker action. The [session](../experiments/world-search/observatory/solve_session.py) cannot send replacement source with this request. The control requires a prior failure. A repeated ordinary wake is refused until recovery or revision.

The alternate uses the existing [plan entry](../experiments/world-search/observatory/restart.lain) mechanism. The same isolated declaration opens with the current board and the latest retained Situation. It gets a fresh continuation history. The failed computation's closure and transient locals are unavailable. A plan must be able to rebuild from the new board, retained data and evidence. The lease validator checks the alternate normally, including in-flight requests and remaining credits. If the alternate is invalid, the guard cannot invoke itself. An unguarded failure can still stop a solve.

The [planner reference](../experiments/world-search/observatory/deepswe/delegated_prompt.txt) describes this option. Workers receiving a grant on reentry see the numeric label in `experiment.reentry` for that decision. The [public projection](../experiments/world-search/observatory/deepswe/observe_pilot.py) checks matching admissions and emits links without publishing that label, validator text or proposed source. The [graph](../experiments/world-search/observatory/deepswe/pilot_view.html) can follow the decision back to its plan. The local fixture export includes the known scripted Lain program.

## What was measured

The [control and audit](../experiments/world-search/observatory/deepswe/policy_rescue.py) use the ordinary delegated OpenSession path in temporary repositories. Each test has four scripted grants including the planner, up to four slots, a 131,072-token context, adjustable 256–4,096 generation bounds and an outer 180 s deadline. Token counts are synthetic. No timing here estimates model performance. Each proof has three premises, a byte-checked patch and a clean checkout check. All twelve leases settled.

| Case | Failed decision | Alternate order | First proof | Full solver wall |
| --- | ---: | ---: | ---: | ---: |
| [Remembered refutation](/home/lain/reports/lain-deepswe-20261225/policy-recovery/control-1/prune) | 0.424 s | 1.672 s | 29.064 s | 29.167 s |
| [Independent work](/home/lain/reports/lain-deepswe-20261225/policy-recovery/control-1/peer) | 0.442 s | 1.726 s | 29.183 s | 29.282 s |
| [Delayed decision](/home/lain/reports/lain-deepswe-20261225/policy-recovery/control-1/late) | 2.648 s | 2.072 s | 33.217 s | 33.316 s |

- In the first two cases a wrong committed expression produced a one-assumption DDB backjump. The primary then asked for a nonexistent worker. In the first case, submitting the same digest after reentry led to pruning without a second check. A different digest passed.
- In the second case the scripted transport held Right until Late started. Right remained in the running roster across both orders. Late received the final credit at 25.564 s and Right's original reply was accepted at 26.582 s. No cancellation, extra grant or wait for Right was required. The fixture controls delivery order.
- In the third case two scripted cutoff observations triggered the pending conditional on wake two. The second fixture reported 2,048 completion tokens under a 4,096 cap. This tests an incomplete reply with a partial count. The evaluator's pending state is distinct from a refuted patch. Reentry delivered the alternate's brief and the worker verified the fix. The underlying conditional issue is open.

## Reproduction and limits

[Independent audit](/home/lain/reports/lain-deepswe-20261225/policy-recovery/audit.log) checked grant ownership, settled tickets, the alternate's receipt, patch digest, pruning and proof. [Fresh isolated evaluators](../experiments/world-search/observatory/deepswe/replay_rescue.clj) reconstructed all [15 recorded orders and 47 lease events](/home/lain/reports/lain-deepswe-20261225/policy-recovery/rebuild.log), including the missing role and pending evaluation. The lease replay treats rejection as a no-op. The separate policy replay checks the offending proposal or error. [Admission checks](/home/lain/reports/lain-deepswe-20261225/policy-recovery/admission.log) covered forged and repeated reentry, malformed guards, rejected replacements, label boundaries and a failed alternate. [Existing restart checks](/home/lain/reports/lain-deepswe-20261225/policy-recovery/restart.log) passed. [17 delayed-decision controls](/home/lain/reports/lain-deepswe-20261225/policy-recovery/decisions.log) and nine malformed observations exercised plan composition. [149 focused tests](/home/lain/reports/lain-deepswe-20261225/policy-recovery/focused.log) passed. This is a focused selection.

The [browser checks](/home/lain/reports/lain-deepswe-20261225/policy-recovery/browser.log) covered three local recovery graphs at widths 1,344 and 390. The [31 earlier entries](/home/lain/reports/lain-deepswe-20261225/policy-recovery/all-views.log) passed under the updated viewer as well. A first rendering failed from a duplicate JavaScript binding. The binding is now distinct and the browser test checks for errors on load. The [archived comparison](/home/lain/reports/lain-deepswe-20261225/generation-feedback/comparison.html) is unchanged.

The workspace base is `55e2c88` with local changes. See [checked source hashes](/home/lain/reports/lain-deepswe-20261225/policy-recovery/checked.sha256) and [installed portfolio](/home/lain/reports/lain-deepswe-20261225/policy-recovery/config.json). The embedded runtime stayed clean at `9f8516b`. The prototype copy lacked the controller catalog and then exceeded the library length limit. Restoring the catalog and shortening comments fixed those setup failures. The final library measures 32,358 UTF-16 units. The limit remains 32,768. The controls used the workspace implementation. A subsequent boundary check also rejects repeating a failed wake while recovery is outstanding.

For a read-only audit from the Observatory directory, use the local evaluation Python with `PYTHONPATH=deepswe:.` and `deepswe/policy_rescue.py CONTROL_DIRECTORY --replay OUTPUT.html`. The isolated replay takes `bash swe/interpreter.sh "$PWD/deepswe/replay_rescue.clj" CONFIG_JSON CONTROL_DIRECTORY`. The [guard tests](../experiments/world-search/observatory/deepswe/check_rescue.clj) need only the interpreter. No live mode is available in this control.

These examples supply the alternate in advance. Whether Flash would independently propose a useful alternate and when the extra evaluator time pays off remain open. No result here establishes faster time to verified solution against historical Heuristic.
