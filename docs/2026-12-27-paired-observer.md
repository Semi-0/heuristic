# DeepSWE observation and completion checks

[A separate scheduler check](2026-12-27-private-wake.md) tested matching both launch formats, private notification submission and isolation of a warning. The deployed replay and shared queue are unchanged.

## 18:26 CET results

[The rollover check](../experiments/world-search/observatory/deepswe/check_pair_view.py) preserved all 592 events and the historical comparisons on a private copy. It refused a mismatched page without a predecessor, altered HTML, altered data and a running predecessor. [Upgrade log](/home/lain/reports/lain-deepswe-20261225/scc-readiness-20261227/upgrade.log).

[Journal checks](/home/lain/reports/lain-deepswe-20261225/scc-readiness-20261227/links.log) exercised every prefix at offsets 0 and 1.234 s. The scorer and observer shared the same projected links. The check independently reconstructed receiving contexts from their evidence IDs. Times use rounded task timestamps.

| Input | Prefixes per offset | Planner evidence | Worker delivery |
| --- | ---: | --- | --- |
| [Paced Flash](2026-12-27-live-pace.md) | 134 | No linked command status in either review | No private note |
| [Early Flash](2026-12-27-early-opening.md) | 114 | The same exit reached two reviews after 61.092 and 166.451 s | Signal changed the brief. No later request saw the change. |
| [Scripted interrupt](2026-12-27-interrupt.md) | 143 | Right exit 0 after 57.004 s and Late exit 1 after 50.789 s | Late received the private note after 13.836 s. Right did not receive it. |

[Firefox](/home/lain/reports/lain-deepswe-20261225/scc-readiness-20261227/browser.log) intercepted requests locally at 390 and 1,344 pixels. The staged graph moved from pending to received on a feed refresh, hid the future receipt on rewind and restored it at the latest event. The feed used controlled events without grades. At 18:25 CET the deployed HTTPS files still matched the prior snapshot, there were no running test units and Blazux reported zero busy slots, 552 finished requests and a 131,072-token context.

[Receipt audit](/home/lain/reports/lain-deepswe-20261225/scc-readiness-20261227/wake-health.json) matched both log formats to archived watchdog tokens. The old launch helpers expect a semicolon after the unit name. The latest local launch omitted the optional invocation ID and semicolon. Use the exact unit with either known suffix format on any new launch. The shared scheduler still had 149 queued records. The cause of the backlog remains unconfirmed. No job was registered or retried.

[Inputs and checksums](/home/lain/reports/lain-deepswe-20261225/scc-readiness-20261227/sources.sha256) cover the patch, staged viewer, scripts and private evidence. Workspace base `55e2c88` with local changes, unchanged kernel `9f8516b3706a2eaa6b1f8816fc4395dc9ff4af16`. These checks replayed prior journals with no new generation, grade or speed comparison.

## 18:20 CET checkpoint

The original private HTTPS graph and its local files matched byte for byte. It still showed the closed SCC timeout with 592 events. The [updated viewer](../experiments/world-search/observatory/deepswe/paired-view.patch) has different HTML. The original publisher rejects such a change even when it recognizes the earlier completed feed. [The new stage](../experiments/world-search/observatory/deepswe/stage_pair_view.py) can use an explicit private predecessor snapshot. Require identical HTML and data, a closed terminal for each prior arm and unchanged historical sections. Check this on private copies only. No live site write, model call, solver, grade or retry.

The [staged interrupt runner](2026-12-27-interrupt.md) and this stage produced identical frozen configurations, ten task identities and twenty mocked arm bindings. The solver, command runner, meter profile and scoring source are unchanged. The planner and worker handoff metrics use the observer's projection. [51 focused timing, metric and observer tests](/home/lain/reports/lain-deepswe-20261225/scc-readiness-20261227/tests.log) passed. This does not certify live grading.

## Completion wake status

At 18:18 CET the service was active. Its queue held 149 pending records and one older active item awaiting operator review after a failed thread resume. The previous SCC and two local Flash wake records were still queued with no delivery receipts. The Flash checks were audited through their original watchdog handles. Queue admission alone does not establish a working wake. No existing task was changed, acknowledged or sent again.
