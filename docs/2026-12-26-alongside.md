# Commands and policy changes in one turn

A [signal can accompany a command and a policy proposal](2026-12-26-action-signals.md) in the same response. A worker can also report a finding during a command without proposing a revision.

The [opening author](2026-12-26-mixed-opening.md) can now also post commands and a plan together. The results below cover decisions by workers already solving the task.

The [later goal replay](2026-12-26-goal-trees.md) adds optional declared dependencies to the same viewer. Its [audit](/home/lain/reports/lain-deepswe-20261225/goal-trees/check.sh) checks the earlier controls using their saved source.

December 26, 2026. **A worker can propose a new team while its own tool is pending.** In two local comparisons this saved one scripted request each. With a seven-second delay in delivering the tool result, full wall fell by 8.442 s. With immediate shared output it rose by 0.367 s. All seven final controls delivered the same patch. These observations measure scheduling under scripted conditions. Autonomous use by Flash and speed on independently graded tasks remain open.

[Open the local replay](/home/lain/reports/lain-deepswe-20261225/alongside/replay.html) · [Desktop](/home/lain/reports/lain-deepswe-20261225/alongside/dispatch-1344.png) · [Phone](/home/lain/reports/lain-deepswe-20261225/alongside/dispatch-390.png) · [Measurements](/home/lain/reports/lain-deepswe-20261225/alongside/audit.json) · [Checks](/home/lain/reports/lain-deepswe-20261225/alongside/verified.txt)

## What is available

The [open profile](../experiments/world-search/observatory/deepswe/open.lain) advertises two optional actions. An author still chooses the starting team. A worker can continue directly or propose a change. The following example would check local work while asking a peer to proceed independently.

```json
{"action":"inspect+revise","command":"git status --short","source":"(define plan (plan:team (data:vector \"right\")))"}
```

`inspect+revise` keeps the shell observation private. `share+revise` shares a returned observation with the team. Both require a command and a complete policy source. Existing retention limits apply. Keep the two actions separate when the proposal depends on the command result or when the command depends on policy acceptance.

The [action codec](../experiments/world-search/observatory/dialogue.py) rejects malformed, incomplete or truncated envelopes before either action. After decoding, the existing shell authorization and isolated policy validation are independent. A permitted command may execute even if Lain rejects the policy. There is no transactional rollback. Pure inspection, sharing, revision, signaling, yielding, submission and leaving remain available.

[The Lain runner](../experiments/world-search/observatory/portfolio_runner.lain) composes two handlers with `dialogue:alongside`. The first posts the sender’s tool ticket. The second sees the pending workspace and requests a new order without offering the sender. Each effect has its own continuation. [The ticket transport](../experiments/world-search/observatory/effect_port.py) can receive a different result first. A winning public check can withdraw the unused ticket. The owner still has to release the workspace. A withdrawn result supplies no evidence.

For a rejected worker revision, the incumbent policy can choose from eligible workers. The proposer receives the validation error in its private evidence stream. This creates no entitlement to another turn. The opening architect still has a separate correction path. No new worker, concurrency level or tactic is selected by Python.

## Measurements

The [fixture](../experiments/world-search/observatory/deepswe/alongside_control.py) uses the normal solve endpoint, isolated Lain evaluator and real temporary Git checkouts. Commands are fixed local operations. The task is to write a product of 42, commit and submit it. The [verifier](../experiments/world-search/observatory/deepswe/agenda_control.py) checks the product and patch application, promotes the winning digest, verifies three supporting premises and reapplies the patch in a clean checkout. Each pair uses the same direct opening, probe and replacement rule.

| Scenario | Requests | First worker | Peer starts | Order time | Verified | Full wall |
|---|---:|---:|---:|---:|---:|---:|
| Shared, separate | 5 | 15.190 s | 18.106 s | 4.082 s | 21.780 s | 21.879 s |
| Shared, combined | 4 | 15.683 s | 17.523 s | 4.148 s | 22.093 s | 22.246 s |
| Delayed private, combined | 4 | 15.634 s | 17.501 s | 3.807 s | 21.039 s | 21.186 s |
| Delayed private, separate | 5 | 15.903 s | 25.952 s | 4.082 s | 29.528 s | 29.628 s |
| Invalid worker proposal with tool | 5 | 15.258 s | 20.410 s | 5.938 s | 24.039 s | 24.143 s |
| Invalid worker proposal alone | 5 | 15.425 s | 19.810 s | 5.755 s | 23.445 s | 23.555 s |
| Busy worker requested again | 3 | 16.050 s | — | 3.769 s | 21.053 s | 21.155 s |

First worker and peer starts refer to request issuance. Order time sums observed policy calls and is included in wall time. Full wall starts before repository creation and includes startup, planning, feedback, checks, promotion, settlement, clean application and cleanup. The replay uses the same start. The final control sequence was rejection alone, rejection with tool, self, shared separate, shared combined, private combined and private separate. The budget was four model slots and 24 scripted requests, with a nominal allowance of 3,145,728 tokens and character counts for prompt sizing. The guide grew from 1,730 to 1,929 characters. There was no sampling or real provider latency. Other offline checks shared the host.

- **Delayed private result.** The fixture holds delivery of the left probe for up to seven seconds. The combined case issued the peer’s first request 8.451 s earlier. The probe ticket stayed open for 2.519 s after that request. Right committed and passed the public check. The runner withdrew the left ticket and settled the workspace without publishing its result. This demonstrates overlap of a pending tool and an independent request. The fixture implements a delay in delivery and supplies no measurement of parallel CPU work.
- **Shared result.** The peer’s request began 0.216 s before the shared output. The fixture waited for that output before returning its scripted answer. The next peer prompt included the observation. The combined path processed an additional order to consume available feedback. One fewer model turn did not make this short solve faster.
- **Recovery.** In each invalid case only the proposer saw the diagnostic and the unchanged policy. The proposer submitted a corrected source. When there was also a shared tool, the peer received its output. In the self case the new rule initially granted nobody. The sender regained its workspace only after the tool returned.

## Failure history and checks

The [first integration probe](/home/lain/reports/lain-deepswe-20261225/alongside/first.log) completed in 21.373 s. The first paired controls took 22.081 and 22.191 s for separate and combined shared actions, and 28.981 and 20.851 s for separate and combined private actions. The [prototype rejection case](/home/lain/reports/lain-deepswe-20261225/alongside/invalid.log) failed. The runner offered only the architect after a worker error. The incumbent granted nobody until the shell returned, then requested left. The script had expected an architect correction and had no reply for left. The worker had no explicit validation feedback. The final revision corrected both the eligibility path and diagnostic delivery. The earlier failure remains archived.

The [audit](../experiments/world-search/observatory/deepswe/audit_alongside.py) reconciled 31 requests, 613 events, 118 lease entries and 37 orders. [Isolated reconstruction](/home/lain/reports/lain-deepswe-20261225/alongside/replay.log) reproduced all 36 evaluated decisions with replacement every four uses, including both invalid proposals. The remaining order consumed queued feedback. An early audit assumed only five roles and omitted the four reviewer identifiers. The corrected audit checks the complete roster. An incomplete journal was rejected while its final fixture was running. All [16 altered records](/home/lain/reports/lain-deepswe-20261225/alongside/negative.log) were rejected and [55 focused tests](/home/lain/reports/lain-deepswe-20261225/alongside/suite.log) passed. The [other controls](/home/lain/reports/lain-deepswe-20261225/alongside/controls.log) admitted no workers on two invalid opening replies, delivered directly in 19.669 s, completed a delegated handoff in 22.594 s and recovered after a duplicate in 26.645 s.

The [live projection](../experiments/world-search/observatory/deepswe/observe_pilot.py) links each tool and policy decision to its worker action. It omits arbitrary source, commands, labels and output. A [private export](../experiments/world-search/observatory/deepswe/alongside_replay.py) includes the audited fixture policies. It removes mock usage entries because they have no provider token totals. The [graph](../experiments/world-search/observatory/deepswe/pilot_view.html) distinguishes a grant from the later request. In the first replay select **Left action**, then follow **Policy decision** and **Tool start**. The first version marked the granted peer idle until its request. The [browser checks](/home/lain/reports/lain-deepswe-20261225/alongside/browser.log) now cover that interval, source, rejected changes, withdrawals and rewind at 1,344 and 390 pixels. The [original viewer regression](/home/lain/reports/lain-deepswe-20261225/alongside/pilot.log) used a staged copy of the SCC feed. The hosted service was unchanged.

Worktree base `55e2c88`, embedded runtime `9f8516b`. [Pins](/home/lain/reports/lain-deepswe-20261225/alongside/sources.sha256) · [Verify archived and current evidence](/home/lain/reports/lain-deepswe-20261225/alongside/check.sh) · [Reproduce offline](/home/lain/reports/lain-deepswe-20261225/alongside/offline.sh). No kernel changes, live provider, official grade, new campaign or retry of the [interrupted SCC attempt](2026-12-26-pilot.md#scc-interrupted-by-request). The [earlier author diagnostic](2026-12-26-experiments.md#guided-author-choice) produced no source. This work does not resolve that opening failure or establish a matched advantage over Heuristic.
