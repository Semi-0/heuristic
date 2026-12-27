# Selecting several workers in one receipt

[Optional private instructions](2026-12-26-assignments.md) extend the direct command format while preserving the ordered selection.

December 26, 2026. **Dispatch was faster in all 12 matched direct-work pairs.** Four-worker dispatch saved a median 421 ms. The same choice on the Docker fixture reached its first launch 444 ms sooner after the author's reply and finished 459 ms sooner overall. The one-command Docker case dispatched sooner but finished 113 ms later. No live model or benchmark ran.

[Compare the four recordings](/home/lain/reports/lain-deepswe-20261225/ordered-selection/comparison.html#event-11) · [Phone](/home/lain/reports/lain-deepswe-20261225/ordered-selection/dispatch-390.png) · [Desktop timeline](/home/lain/reports/lain-deepswe-20261225/ordered-selection/timeline-1344.png) · [Measurements](/home/lain/reports/lain-deepswe-20261225/ordered-selection/comparison.json) · [Verification](/home/lain/reports/lain-deepswe-20261225/ordered-selection/verified.txt)

## What changed

The [earlier controls](2026-12-26-tool-release.md) spent 1.176 seconds processing five selection receipts before four tools could start. The author had supplied all four commands in one reply. The receiver already knew when the set was complete.

The [effect library](../experiments/world-search/observatory/effects.lain) now offers `effect:selection` and `effect:selected`. The first gives a ticket an ordered set of choices and distinct printable ASCII keys. The second uses that instruction to look up the selected values in Lain. For example, with choices Writer, Reader, Critic and Publisher and keys `91X!`, the scalar `X9` selects Critic then Writer. An empty string selects none. A later change of roster cannot reinterpret an earlier ticket.

- The [dialogue boundary](../experiments/world-search/observatory/dialogue.py) validates a complete command set, holds private commands and returns the selected keys. The [bridge](../experiments/world-search/observatory/swe/bridge.clj) checks type, membership, length and distinctness. It has no scheduling rule.
- The [Lain runner](../experiments/world-search/observatory/portfolio_runner.lain) resolves names with the existing [collection operations](../experiments/world-search/world/rows.clj), sets eligibility and creates independent shell tickets. Empty selection passes the original reply to the Lain proposal path. No new World value type, kernel change, author prompt or model instruction was needed. The current opening supplies 26 keys for the available four workers. A larger vocabulary requires enough distinct keys.
- The [observer](../experiments/world-search/observatory/deepswe/observe_pilot.py) links the first launch to the author reply and records elapsed time, receipt count and time in receipt processing. The [timeline](../experiments/world-search/observatory/deepswe/pilot_view.html) shows **Reply to first tool** on the policy row. The count excludes rejected earlier attempts. The live feed omits receipt values and commands. The private page includes the scripted policy source.

## Isolating dispatch

The [paired test](../experiments/world-search/observatory/deepswe/check_selection.clj) used the same compiler, OpenSession interface, application and typed input sequence with the previous and current effect library and runner. A fresh owner received a clean base, split and one author grant. Timing began immediately before posting the author arrival and ended with all selected shell tickets pending, or the proposal ticket for a source response. It excludes process startup, pre-admission work and any actual inference or shell calls. Each version had a discarded warm-up. Four rounds rotated input order and reversed which version ran first. All four-worker pairs used the non-roster order Late, Right, Left, Tool. [Raw pairs](/home/lain/reports/lain-deepswe-20261225/ordered-selection/paired.log) include the timing for just the selection step.

| Selection | Receipts before → now | Previous median, ms | Current median, ms | Median paired saving, ms | Earlier |
| --- | ---: | ---: | ---: | ---: | ---: |
| Lain proposal | 1 → 1 | 822.4 | 813.1 | 9.2 | 3/4 |
| One worker | 2 → 1 | 1,006.3 | 896.7 | 114.1 | 4/4 |
| Two workers | 3 → 1 | 1,238.1 | 1,038.8 | 201.0 | 4/4 |
| Four workers | 5 → 1 | 1,699.1 | 1,284.7 | 420.7 | 4/4 |

Paired savings are the medians of within-pair differences. The Lain proposal still requires one receipt. Its selection processing cost increased in all four pairs, by a median 9.0 ms. End-to-end dispatch for that path was mixed.

## From opening to physical release

The [fixed Docker fixture](../experiments/world-search/observatory/deepswe/process_control.py) ran the same work as the prior control. Each row is one fresh session. The [comparison audit](../experiments/world-search/observatory/deepswe/audit_selection.py) requires identical scripted replies, non-selection effect instructions and committed patches. Seconds include planning and initialization. Policy is a duration within wall time. Wall includes the measurement probe and removal of the collector.

| Commands | Protocol | Author reply | Reply to launch | First launch | Policy | Verified | Wall |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| One | Previous | 15.751 | 1.037 | 16.788 | 2.185 | 21.738 | 21.959 |
| One | Current | 15.948 | 0.964 | 16.912 | 2.256 | 21.847 | 22.072 |
| Four | Previous | 16.276 | 1.804 | 18.080 | 2.264 | 23.270 | 23.490 |
| Four | Current | 16.425 | 1.361 | 17.786 | 2.212 | 22.822 | 23.031 |

In the new four-command control, the latest measured start preceded the fast command's finish by 767 ms. Three private decoys were still running at the check. All three tickets were withdrawn and their results discarded. Only Late received a worker request. The [physical audit](../experiments/world-search/observatory/deepswe/audit_process.py) confirmed all ten new containers and cgroups were gone. Both sessions used two scripted requests. Both received the same 750 ms observation window. The fast command was supplied in advance. These single Docker samples cannot establish a live speed advantage or resolution rate.

## Regression evidence

- The [selection check](../experiments/world-search/observatory/deepswe/check_selection.clj) decoded all 65 ordered subsets of four arbitrary names in Lain and rejected 11 malformed receipts and seven invalid instructions. [Python tests](../experiments/world-search/observatory/deepswe/test_dialogue.py) covered every nonempty selection, malformed and truncated actions, ambiguous keys and busy destinations. [Scope check](/home/lain/reports/lain-deepswe-20261225/ordered-selection/scope.log) preserved a chosen subset on rejection and expanded eligibility after a valid revision.
- [Six additional fixtures](/home/lain/reports/lain-deepswe-20261225/ordered-selection/delivery/replay.html) included the authored plan, correction, one, two and four direct commands and recovery. All verified the same patch. Their synthetic tool delivery timings are excluded from the Docker and paired comparisons. [Decision replay](/home/lain/reports/lain-deepswe-20261225/ordered-selection/orders.log) reconstructed 22 attempts and 81 lease events across the eight controls. [Effect replay](/home/lain/reports/lain-deepswe-20261225/ordered-selection/effects.log) reproduced 124 receipts and seven withdrawals. All 587 journal prefixes matched. [28 altered recordings](/home/lain/reports/lain-deepswe-20261225/ordered-selection/negative.log) were rejected.
- One [early replay](/home/lain/reports/lain-deepswe-20261225/ordered-selection/dev/partial-journal.log) read the last journal before completion. [Replay](../experiments/world-search/observatory/deepswe/direct_replay.py) now checks terminal results, proof events and patch digests before opening an interpreter. [Import collision](/home/lain/reports/lain-deepswe-20261225/ordered-selection/dev/import.log) during regression testing was fixed by importing the bridge directly from its package. Completed replays agreed before and after the import fix. [257 Python tests](/home/lain/reports/lain-deepswe-20261225/ordered-selection/final-suite.log) and [desktop and phone browser checks](/home/lain/reports/lain-deepswe-20261225/ordered-selection/browser.log) passed. Refreshes were intercepted locally. No hosted change.
- Heuristic base `55e2c88` plus [local sources](/home/lain/reports/lain-deepswe-20261225/ordered-selection/sources.sha256), runtime `9f8516b` clean. [Receipt hashes](/home/lain/reports/lain-deepswe-20261225/ordered-selection/receipts.sha256) include the preserved sources. The runner digest changed in the [frozen settings](/home/lain/reports/lain-deepswe-20261225/ordered-selection/open.json). The effect library and bridge require separate source pins. [20 client bindings](/home/lain/reports/lain-deepswe-20261225/ordered-selection/bindings.json) remained identical.
- Four available inference slots, 24 calls, simulated 24 × 131,072 tokens, 12,288 reserved for output. Docker used 150 seconds and the synthetic copies used 300 seconds as deadlines. The local transport counts JSON characters. Configured Flash temperature 1, thinking on and xhigh were never sampled. No official grade, campaign or model turn. SCC remains interrupted. Whether an agent independently finds useful strategies and beats historical Heuristic at equal or better resolution remains open.

Recheck the receipts and reconstruct the comparisons without Docker or another solve.

```sh
bash /home/lain/reports/lain-deepswe-20261225/ordered-selection/check.sh
```
