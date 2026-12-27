# Following model requests across solver exits

December 25, 2026, 18:37 CET. **Both model channels settled an outstanding request after their solver exited.** One offline exercise took 44.627 s through final cleanup. Three independent sessions shared two model slots. The OpenSession and Autolith clients, tool commands, Git workspaces and tokenizer were real. The completion streams and timing gates were scripted. No live generation, DeepSWE assignments or campaign retries.

[Private replay](/home/lain/reports/lain-deepswe-20261225/supervised/view/replay.html#event-7) · [Audit](/home/lain/reports/lain-deepswe-20261225/supervised/audit.json) · [Supervisor journal](/home/lain/reports/lain-deepswe-20261225/supervised/handoff-yeg9y8br/lifecycle.jsonl) · [Evidence manifest](/home/lain/reports/lain-deepswe-20261225/supervised/sources.sha256)

## Two handoffs

The [earlier recovery control](2026-12-25-recovery.md) handed the scripted provider's receipt directly to the store. Here a [supervisor](../experiments/world-search/observatory/supervision.py) owns the existing [gateway](../experiments/world-search/observatory/inference.py) for each solve. The gateway reads the provider stream through its normal end and checks usage against the reservation. The [store](../experiments/world-search/observatory/supply.py) settles the exact request even if owner cleanup has already detached it. A private control socket exposes status and stop to the trusted driver. Its closure stops admission. A lost provider stream with no valid terminator keeps the charge.

| Client | Calls | Tokens held at exit | Final usage | Tool cleanup s | From meter close to outstanding settlement s |
| --- | ---: | ---: | ---: | ---: | ---: |
| [First DDB](/home/lain/reports/lain-deepswe-20261225/supervised/handoff-yeg9y8br/first/meter.jsonl) | 3 | 12,367 | 659 | 0.392 | 2.526 |
| [Autolith ACP](/home/lain/reports/lain-deepswe-20261225/supervised/handoff-yeg9y8br/acp/meter.jsonl) | 2 | 33,113 | 41,290 | 0.080 | 19.517 |
| [Replacement DDB](/home/lain/reports/lain-deepswe-20261225/supervised/handoff-yeg9y8br/next/meter.jsonl) | 4 | 0 | 920 | 0.122 | Already settled |

1. At 18.946 s the first driver exited with status 73 during concurrent shell and model work. The supervisor removed its five containers. Autolith ran its shell tool, committed a patch and sent the result in its second request while the original model slot was still held. Event 7 shows this overlap. Event 8 shows the original release at 21.440 s.
2. Autolith's driver exited with status 73 while its second request was outstanding. The supervisor removed the ACP sandbox by its recorded ID. A new DDB session started at 21.528 s. The public check rejected its first patch. Event 12 shows the backjump at 40.960 s and event 13 shows the ACP release at 40.963 s.
3. In **Replacement DDB** the three orders saw capacities 1, 1 and 2. The same Lain callback granted both eligible peers after confirmation. The replacement reached local proof at 22.174 s on its own journal clock and retired the peer at 22.252 s. Its first request came at 15.669 s. The supervisor finished at 44.627 s including descendant reaping.

The [script](../experiments/world-search/observatory/deepswe/supervised_control.py) delayed each interrupted stream until the next session had made observable progress. Those intervals demonstrate overlap and accounting. They do not predict provider latency. Autolith's interrupted commit and DDB's verified local commit had the same 215-byte patch as the earlier graded controls. Neither an ACP submission nor a Harbor grade is claimed here. Each solver opened a fresh task and budget.

## Verification and limits

The [audit](../experiments/world-search/observatory/deepswe/audit_supervised.py) matched nine requests, their wire digests, reservation histories, distinct owners, terminal charges, workspace IDs, grants, the DDB refutation and the published patch. All 42,869 tokens were accounted for. The auditor initially expected admission to close after cancellation. The meter closes admission before writing cancellation and then emits the closing record. The corrected check requires that ordering. [Eight altered copies](/home/lain/reports/lain-deepswe-20261225/supervised/faults.log) were rejected. A separate [Docker and cgroup check](/home/lain/reports/lain-deepswe-20261225/supervised/physical.log) found none of the eleven recorded containers.

The first replay exporter referenced a prior diagnostic outside this exercise. After removal of that stale reference, both [Lain ledger replays](/home/lain/reports/lain-deepswe-20261225/supervised/replay.log) passed. The [Observatory export](../experiments/world-search/observatory/deepswe/supervised_replay.clj) keeps the supervisor clock separate from both session clocks. Its balance view shows the latest recorded exit and settlement facts. [Firefox](/home/lain/reports/lain-deepswe-20261225/supervised/browser.log) checked 17 supervisor events and two allocation histories at desktop and mobile widths. [Six socket tests](/home/lain/reports/lain-deepswe-20261225/supervised/transport.log) covered EOF on both routes, settlement on either side of detachment, truncation, normal delivery and rejection of an invalid control command. [Another 58 focused tests, 17 Flash regressions and seven prior manifests](/home/lain/reports/lain-deepswe-20261225/supervised/regression.log) passed. This is focused evidence.

Heuristic 55e2c88 with local changes, runtime 9f8516b, Wired a0ee540 and Autolith 0.77.3 at 17f2566. No kernel changes. Each session allowed six calls and 66,560 tokens. Flash qwen3.8-flash-next used temperature 1.0, thinking on, xhigh, context 131,072 and output 12,288. DDB worker turns were limited to 15,000 tokens. The deployed tokenizer counted each prompt. Scripted completion receipts reported 40 tokens per request. Each gateway had a 130 s upper bound. Tool grants shared two CPUs, eight GiB, 256 tasks and zero swap. Host processes and tokenizer are outside that allowance.

The supervisor must survive the solver and hold the provider connection. A machine failure or lost upstream terminal evidence remains unresolved. The trusted launcher must provision the same store for every client of the physical provider. The [ten-task comparison](2026-12-25-deepswe.md#proposed-controls-and-launch-gates) still requires live usage checks, matched access to tools, bounded output and storage, and a frozen runner and budgets. This exercise cannot compare resolution rates or time to verified solution.

Read-only checks on the evidence host use Bash.

```sh
cd experiments/world-search/observatory/deepswe
s=/home/lain/reports/lain-deepswe-20261225/supervised
hpy=/home/lain/.local/opt/harbor-eval/bin/python3
"$hpy" -B audit_supervised.py "$s/handoff-yeg9y8br" "$s/../recovery/proof/audit.json" | cmp - "$s/audit.json"
"$hpy" -B audit_supervised.py "$s/handoff-yeg9y8br" "$s/../recovery/proof/audit.json" --events | cmp - "$s/provider.jsonl"
python3 -B "$s/../assembly/check_archived.py"
```
