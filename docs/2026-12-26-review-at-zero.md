# Reviewing outstanding work after the final grant

**A plan can now keep or withdraw calls that are already running when it spends its last grant.** Two scripted OpenSession controls verified the same patch through different workers. A separate replay of a real Flash decision shows why this choice matters. Enforcing the expired assignment in that session would have withdrawn the worker that eventually solved it.

[Private replay](/home/lain/reports/lain-deepswe-20261225/review-at-zero/review.html) · [Scripted results](/home/lain/reports/lain-deepswe-20261225/review-at-zero/session/verified.json) · [Recorded decision replay](/home/lain/reports/lain-deepswe-20261225/review-at-zero/deployed.log) · [Original Flash comparison](2026-12-26-arrival-review.md)

## What happened on Flash

In [case 3 at deadline](/home/lain/reports/lain-deepswe-20261225/arrival-review/flash/3/deadline/events.jsonl), Late's deadline was 103.642 s. The timer fired at 107.092 s. The solve port returned `exhausted` at 107.490 s because all six grants were spent. The plan never got to reconsider Late and Tool. Late answered at 121.079 s and produced the proof at 125.317 s. Tool's unused reply settled at 167.025 s. Full wall including owner setup was 167.162 s.

[Rechecking all ten sessions](/home/lain/reports/lain-deepswe-20261225/review-at-zero/arrival-audit.json) reproduced the [saved audit](/home/lain/reports/lain-deepswe-20261225/arrival-review/validated.json) exactly. The live comparison still has four early proofs and two at expiry, with one success in common. No new Flash call, retry, official grade or change to the original journals.

## Replaying the decision

The [decision check](../experiments/world-search/observatory/deepswe/check_remaining.clj) feeds the archived observations through the current solve port, compiler, Lain policy and four-slot ledger. It checks all six preceding orders, including their grants, timers, offers, remaining budget and cancellations. The seventh decision receives the recorded clock and two outstanding requests. Both versions use six grants and issue zero more.

| Policy at review | Late | Tool | Next alarm | Accepted / retired | Final idle slots |
|---|---|---|---:|---:|---:|
| Original expiry plan | Withdraw | Keep | 31.623 s | 5 / 1 | 4 / 4 |
| [Keep running](../experiments/world-search/observatory/deepswe/at_limit.lain) | Keep | Keep | None | 6 / 0 | 4 / 4 |

Both decisions left two slots occupied. The check delivers a synthetic Tool receipt first to exercise the state with only a withdrawn call outstanding. The provider holds the remaining slot until it receives Late's terminal receipt. Both ledgers reconstruct without outstanding work. The replay uses recorded clock inputs and synthetic replies after the decision. It does not predict an alternate solution or elapsed time. The [first adapter attempt](/home/lain/reports/lain-deepswe-20261225/review-at-zero/port.log) supplied a vector as its transport ID. A string ID corrected the fixture without changing grant validation.

## End-to-end controls

The [fixed-response control](../experiments/world-search/observatory/deepswe/last_grant.py) runs a planner and three workers against a temporary page-count repair. Right's wrong patch must fail and cause a DDB backjump. Two correct workers remain on the same board. The fixture releases Late after review and Tool after either proof or Late's retirement. Each arm must verify the exact same bytes on a clean checkout, with a three-premise proof, no extra grants and one retired reply.

| Lain choice | First review requested / issued | Winner | Retired | First proof | Full wall |
|---|---:|---|---|---:|---:|
| [Keep both](/home/lain/reports/lain-deepswe-20261225/review-at-zero/session/keep/result.json) | 0 / 0 | Late | Tool after proof | 26.123 s | 26.305 s |
| [Withdraw Late](/home/lain/reports/lain-deepswe-20261225/review-at-zero/session/withdraw/result.json) | 2 / 0 | Tool | Late before proof | 26.648 s | 26.796 s |

The [second policy](../experiments/world-search/observatory/deepswe/last_grant.lain) also asks for two Left credits on a subsequent review. Neither is issued. [Fresh evaluators](/home/lain/reports/lain-deepswe-20261225/review-at-zero/rebuilt.log) reproduced seven orders and 26 lease records across the two sessions. Timing includes planning, controlled waits, checking and cleanup. Both runs use four slots and four scripted grants, with 131,072 context, 2,048 output and 524,288 total token ceilings in the mock meter. There is no model sampling. These times serve to inspect event order and overhead. They provide no estimate of live performance.

## Implementation and checks

- The [Lain ledger](../experiments/world-search/observatory/leases.lain) declares exhaustion at zero only when no eligible model lease remains. The [port](../experiments/world-search/observatory/solve_port.clj) respects that decision after stranded capacity and waiting feedback. The existing grant cap still applies. Shell-only work or already withdrawn requests cannot reopen an empty call budget.
- [Offer selection](../experiments/world-search/observatory/history.lain) chooses the transformation before applying it. [plan:at-limit](../experiments/world-search/observatory/delegation.lain) leaves ordinary offers and continuation state intact. The [planner guide](../experiments/world-search/observatory/deepswe/delegated_prompt.txt) documents the optional keep policy and the choice to supply another network. Withdrawal prevents acceptance. It cannot guarantee that inference stops immediately.
- The [projection](../experiments/world-search/observatory/deepswe/observe_pilot.py) distinguishes an order spending the last grant from a later review. It reports the number of credits requested and rejects an impossible issue at zero. The [viewer](../experiments/world-search/observatory/deepswe/pilot_view.html) links the backjump, reviews, withdrawal, unused reply and proof. [Both controls](/home/lain/reports/lain-deepswe-20261225/review-at-zero/browser.log) and [all ten historical sessions](/home/lain/reports/lain-deepswe-20261225/review-at-zero/arr-browser.log) passed local browser checks at 390 and 1,344 pixels.
- [20 allocation tests with 285 assertions](/home/lain/reports/lain-deepswe-20261225/review-at-zero/allocations-final.log), [eight local transport tests with 157 assertions](/home/lain/reports/lain-deepswe-20261225/review-at-zero/transport.log) and [221 focused Python tests](/home/lain/reports/lain-deepswe-20261225/review-at-zero/focused-final.log) passed. This is a focused check. Workspace base `55e2c88` has local edits. Runtime `9f8516b` remains clean. [Source digests](/home/lain/reports/lain-deepswe-20261225/review-at-zero/checked.sha256) and [integrity check](/home/lain/reports/lain-deepswe-20261225/review-at-zero/integrity.log) cover the updated files, installed assembly, paired audit and scripted HTML. The installed library occupies 32,732 of the 32,768 permitted characters.

The open issue is live policy selection. Keeping a slow reply might preserve a solution or prolong an unsuccessful search. Measure which evidence reaches the planner before the decision, whether the decision changes, and time to proof and final settlement separately. A verified speed advantage over historical Heuristic remains open.
