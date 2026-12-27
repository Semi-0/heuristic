# Starting commands and proposing a Lain plan in the same reply

December 26, 2026. **The agent chooses how to start.** It can issue one command, send several, author a Lain plan, or combine a plan with commands. It can leave slots idle, change direction later or finish with the first solution. The objective stays time to a verified solution within budget. There is no reward for using more tools, constructing a graph or revising strategy.

[Private replay](/home/lain/reports/lain-deepswe-20261225/mixed-opening/replay.html#event-16) · [Phone](/home/lain/reports/lain-deepswe-20261225/mixed-opening/overlap-390.png) · [Desktop](/home/lain/reports/lain-deepswe-20261225/mixed-opening/overlap-1344.png) · [Measurements](/home/lain/reports/lain-deepswe-20261225/mixed-opening/results.json) · [Verification](/home/lain/reports/lain-deepswe-20261225/mixed-opening/verified.txt)

## Can useful work proceed while another reply is pending?

Yes in both scripted directions. We used the default DDB entry point and a small Git repair with fixed responses. In the first pair Left starts the same private probe. Its result has a **12-second simulated delivery delay**. The identical Lain plan requests Right, which makes the same edit and submits it in both cases. Left proposes the plan after its probe in the first case. In the second the opening reply already contains the plan.

| First action | Scripted calls | First tool | First Right request | Check passed | Lain proof | Full wall | Policy time within wall |
|---|---:|---:|---:|---:|---:|---:|---:|
| Command, then plan | 4 | 16.940 | 31.745 | 33.970 | 35.514 | 35.624 | 3.689 |
| Command with plan | 3 | 16.379 | 17.316 | 19.900 | 21.320 | 21.421 | 3.097 |
| Result during a pending model request | 3 | 15.853 | 16.824 | 18.949 | 20.331 | 20.511 | 3.123 |
| Unknown name in plan | 2 | 16.410 | — | 20.248 | 21.611 | 21.713 | 3.943 |
| Plan names the busy worker | 2 | 16.519 | — | 19.644 | 21.025 | 21.126 | 3.236 |
| Truncation then correction | 3 | 17.876 | — | 21.125 | 22.626 | 22.722 | 3.700 |

All times are seconds from the start of the fixture except policy time, the sum of decision durations. Full wall includes setup, planning, tool handling, waiting, proof, settlement, cleanup and checking the exported patch in a clean repository. The paired wall difference was **14.203 seconds** and the proof difference was **14.193 seconds**, computed before rounding. This single observation includes the artificial delay, one fewer request and normal startup variation.

- With both actions, Right passed its check before Left's result. The solver withdrew Left's ticket at 20.322 s and drained the workspace at 20.327 s. Its late output never became evidence. Final proof followed at 21.320 s.
- In the reverse direction, Right's scripted reply was held until proof. Left received its result at 17.323 s, got a grant at 18.055 s and passed the check at 18.949 s. Proof cancelled Right's request. Retirement arrived at 20.406 s. The request remained charged.
- An unknown name failed independently in a fresh evaluator. The command still produced private feedback with a rejection flag. The worker saw the incumbent policy. A valid plan requesting only the busy worker issued zero immediate grants and became useful after its tool returned. A truncated answer with apparently complete JSON started nothing. The correction determined the only command.
- [Six existing paths](/home/lain/reports/lain-deepswe-20261225/mixed-opening/plain.json) verified the identical patch. Single, two and four direct commands each needed two requests. Plan alone used three. A correction used three. Recovering after refutation used five.

## Where the choices live

The [opening prompt](../experiments/world-search/observatory/deepswe/open_prompt.txt) describes the available actions. In a complete `start` object, `workers` names private commands. Both `notes` and `source` are optional. A bare program remains valid. The [Lain application](../experiments/world-search/observatory/deepswe/open.lain) receives a record of continuations from the [portfolio runner](../experiments/world-search/observatory/portfolio_runner.lain). The application posts the selected tools first and can direct a final ticket to the existing isolated revision path. Only actual workers enter the willing set. The earlier `:first-work` port is still available.

The [effect boundary](../experiments/world-search/observatory/dialogue.py) validates the whole message and separates the payloads. Invalid envelopes or truncation start no commands. A well-formed envelope can carry a policy that fails evaluation after launch. This distinction keeps corrections private and independent tools usable. The worker can propose another plan later. The same proof and resource checks apply throughout.

In the [viewer](../experiments/world-search/observatory/deepswe/pilot_view.html), select **Commands and plan**, then **Policy decision**. Follow **Request during tool** or **Result during request** in either direction. The [live projection](../experiments/world-search/observatory/deepswe/observe_pilot.py) omits private commands, notes, results and program text. Only the local scripted replay embeds audited source. These traces show workspaces and dependencies. No agent-authored subgoals were declared in these scripts.

## Reproduction and limits

- Working tree based on `55e2c88`, unchanged embedded runtime `9f8516b`. [Source pins](/home/lain/reports/lain-deepswe-20261225/mixed-opening/sources.sha256), [endpoint settings](/home/lain/reports/lain-deepswe-20261225/mixed-opening/open.json) and [receipt pins](/home/lain/reports/lain-deepswe-20261225/mixed-opening/receipts.sha256) identify the exact local inputs. All 20 offline client bindings matched. The opening application, runner, topology and author prompt hashes changed. The initial policy and library stayed fixed.
- The [scripted controls](../experiments/world-search/observatory/deepswe/mixed_control.py) use four slots, 24 calls, a 300-second deadline, 24 × 131,072 simulated tokens and a 12,288 response reserve. The host JVM used one active processor and a 768 MiB heap limit. JSON character counts stand in for usage. Flash temperature 1, thinking on and xhigh were configuration only. Some regression controls ran concurrently. These local runs exercise pending tickets. The [earlier Docker test](2026-12-26-tool-release.md) separately measured simultaneous shell execution.
- The [audit](../experiments/world-search/observatory/deepswe/audit_mixed.py) checks delivered contexts, source, permissions, grants, cancellation and proof. [Effect reconstruction](../experiments/world-search/observatory/deepswe/direct_replay.py) and [isolated replay](../experiments/world-search/observatory/deepswe/check_timer.clj) covered 194 receipts, six withdrawals, 36 accepted decisions, three rejections and 136 ledger events. The [local check](/home/lain/reports/lain-deepswe-20261225/mixed-opening/check.sh) compares all 840 partial journals with the full projections, rejects six altered histories and rechecks the previous snapshot. All 267 DeepSWE tests and ten bridge tests passed. Firefox checked replay and intercepted feed updates at 1344 and 390 pixels.
- The 12 scripts exercise one repair. No model sampled a strategy and no official grader ran. The historical SCC pilot remains interrupted. There was no deployment or new benchmark. Live strategy choice, usefulness of self-improvement and the speed and resolution comparison with historical Heuristic remain open.
