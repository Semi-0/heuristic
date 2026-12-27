# DeepSWE accounting after the deadline

## Reading the goal graph

[Open the private SCC diagnostic replay](/home/lain/reports/lain-deepswe-20261225/settlement-view-20261227/diagnostic.html). Select **Provider usage** at the final event, or open **DDB vs Autolith** to see solver exit and the accounting record. The original owner observed exit at 10,800.104 s and recorded outstanding usage at 10,800.642 s. The 538 ms difference between displayed clocks includes cleanup. The ledger still held 133,647 tokens across two requests. No provider activity can be inferred from that balance alone.

[The new staged viewer](../experiments/world-search/observatory/deepswe/stage_settlement_view.py) uses the tested transport and [an observer update](../experiments/world-search/observatory/deepswe/settlement-view.patch). The observer reads the owner lifecycle separately, checks agreement with the latest meter and preserves existing event indices. [The archived comparison](/home/lain/reports/lain-deepswe-20261225/settlement-view-20261227/projection.log) recovered the same 592 events, original usage counters and paired summaries after removing only the new accounting field and keeping the original observation timestamp. All [35 focused observer checks](/home/lain/reports/lain-deepswe-20261225/settlement-view-20261227/observer.log) passed. [Firefox](/home/lain/reports/lain-deepswe-20261225/settlement-view-20261227/view.log) tested the standalone replay and an intercepted local refresh from a simulated closing state to the archived timeout at 390 and 1,344 pixels. The hosted feed was left intact. The strict replay and scorer were unchanged. This diagnostic remains ungraded.

Use `~/projects/lain-settlement-observer-20261227` for the staged runner with this view. The runner files compared byte for byte with the final accounting stage below. [Source and observer pins](/home/lain/reports/lain-deepswe-20261225/settlement-view-20261227/sources.sha256).

## Observer checkpoint at 17:17 CET

The staged observer reproduced all prior SCC events and counters. The first browser assertion read a collapsed comparison table. The new check opens that panel before reading its visible text. The original dashboard and journal are unchanged.

**Both routes passed the timeout checks.** No new DeepSWE job or inference was started. The previous SCC records are unchanged.

| Two-second fixture | Wall through release | Tokens charged | Tokens held | Next arm reached mock boundary |
| --- | ---: | ---: | ---: | --- |
| DDB over HTTP | 2.019 s | 20 | 0 | Yes |
| Autolith over Unix socket | 2.021 s | 20 | 0 | Yes |
| DDB with one missing terminator | 2.013 s | 10 | 32,776 | No |

Each timeout detached the solver with two calls and 65,552 tokens reserved. No fixture produced a submission or grade. The [76 focused tests](/home/lain/reports/lain-deepswe-20261225/paired-settlement-20261227/controls.log) ran in 13.019 s with [watchdog exit 0](/home/lain/reports/lain-deepswe-20261225/paired-settlement-20261227/controls-watchdog.json). The stream fixtures include a short second timeout. They do not prove that the local provider will return complete usage after three hours.

## Final preflight at 17:13 CET

The [catalog difference](/home/lain/reports/lain-deepswe-20261225/paired-settlement-20261227/catalog-difference.log) was exactly one field. The independent baseline check now requires an explicit 1,800 s and checks the existing ceilings and task inputs unchanged. All [eight pilot tests](/home/lain/reports/lain-deepswe-20261225/paired-settlement-20261227/guard.log) passed including a new rejection check. This overlaps the preceding suite. The final tree has the same transport, supervisor, runner and process test as the first, with only the catalog test updated. [Twenty bindings](/home/lain/reports/lain-deepswe-20261225/paired-settlement-20261227/bindings.json) and the [pending results](/home/lain/reports/lain-deepswe-20261225/paired-settlement-20261227/pending.json) matched the previous staged output byte for byte. [Selection checks](/home/lain/reports/lain-deepswe-20261225/paired-settlement-20261227/checks.log). The pilot remains unlaunched.

Workspace base `55e2c88` plus [source and evidence pins](/home/lain/reports/lain-deepswe-20261225/paired-settlement-20261227/sources.sha256). Clean kernel `9f8516b3706a2eaa6b1f8816fc4395dc9ff4af16`. The final staging tree is `~/projects/lain-settlement-ready-20261227`. The [frozen inputs](/home/lain/reports/lain-deepswe-20261225/paired-settlement-20261227/frozen.json) preserve the [paced profile](2026-12-27-paced.md), four slots, 512 calls, 131,072 context tokens, 32,768 output ceiling and 67,108,864 aggregate tokens. Temperature 1, thinking enabled, xhigh effort. The two-hour checkpoint, three-hour solver budget and separate 30-minute verifier are unchanged.

## First catalog check

The supervisor controls passed. The first paired preflight then stopped at `Changed task, budget or storage`. Its baseline comparison expected no accounting field. The new field needs an explicit expected value and a check that all original budgets still match.

## Why the paired runner changed

The [preflight](2026-12-27-paced.md) checked task bindings and the DDB policy. Inspecting the installed runner afterward revealed that the separate [accounting fix](2026-12-27-checkpoints.md) was absent. The old timeout could still close the only upstream connection that could provide final usage. Two unfinished requests blocked the second client in the [original SCC attempt](2026-12-27-scc-pair.md). That attempt remains closed.

The [staging command](../experiments/world-search/observatory/deepswe/stage_settlement.py) installs the paced profile plus a [shared accounting change](../experiments/world-search/observatory/deepswe/settlement.patch) in a new sibling workspace. DeepSWE sets a maximum 1,800 s beyond the original solve deadline to read terminal usage from existing upstream requests. This window is part of the frozen settings for both clients. Other supervisors keep their original default. Solver admission, worker execution and handoff still end at the original deadline. Settlement time counts in the wall clock. An unresolved stream keeps its full reservation.

## 17:12 CET checkpoint

Started offline checks under `lain-test-1b2c44ca35a6490ca21aaca11d279105.service`. The [process test](../experiments/world-search/observatory/deepswe/check_settlement.py) runs a real child and supervisor with disposable storage, a fake container engine and local HTTP streams. Both routes use the 32,768 output ceiling with object grants and two calls. One stream emits partial output, one waits for the first byte. Only detachment releases the final responses. Expect a timeout, no handoff, no grade, confirmed usage before the next arm can pass admission, and continued refusal if a stream is truncated. No real model or task is invoked.
