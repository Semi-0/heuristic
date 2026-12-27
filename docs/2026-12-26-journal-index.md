# Finding evidence after context compaction

Follow-up on December 26. [Evidence cited by a teammate](2026-12-26-citations.md) tests whether the preceding worker can choose a source for its successors. The test uses concurrent readers, a different context budget and no supplied labels.

December 26, 2026. A second test of [recursive role journals](2026-12-26-delegation.md#recursive-storage-and-access) removed the supplied record ID. The worker had to find the evidence after compaction.

## Outcome

**Flash chose the right earlier observation and reported its module in 5/5 indexed cases. IDs and kinds alone produced 0/5.** Four control runs reread the recent inventory. In pair 2 the control returned an empty first reply with a normal stop, so no read occurred. All five controls answered unknown on the second turn. The indexed version took less wall time on four pairs. These are synthetic evidence handoffs. There are no matched repair successes and no Heuristic or Autolith comparison.

[Private interactive replay](/home/lain/reports/lain-deepswe-20261225/journal-index/handoffs.html) · [Audited totals and timings](/home/lain/reports/lain-deepswe-20261225/journal-index/audit.json) · [Watchdog receipt](/home/lain/reports/lain-deepswe-20261225/journal-index/flash.log)

| Pair | Target | ID-only choice | ID-only wall | Indexed choice | Indexed wall |
|---|---|---|---:|---|---:|
| 1 | E3 | E8 | 192.547 s | E3 | 126.761 s |
| 2 | E5 | Empty | 153.538 s | E5 | 59.128 s |
| 3 | E2 | E8 | 80.141 s | E2 | 40.666 s |
| 4 | E4 | E8 | 143.880 s | E4 | 53.631 s |
| 5 | E1 | E8 | 139.811 s | E1 | 195.369 s |

| Measurement | IDs and kinds | Indexed |
|---|---:|---:|
| Mean full wall | 141.983 s | 95.111 s |
| Median | 143.880 s | 59.128 s |
| Range | 80.141–192.547 s | 40.666–195.369 s |
| Verified within 60 / 120 / 180 / 300 s | 0 / 0 / 0 / 0 | 3 / 3 / 4 / 5 |
| Mean first grant from session start | 15.479 s | 15.516 s |
| Mean through lookup decision | 68.184 s | 79.539 s |
| Mean first reservation | 51.355 s | 62.644 s |
| Mean reply to next request | 3.181 s | 3.211 s |
| Mean second reservation | 69.435 s | 11.028 s |
| Mean time outside both reservations | 21.193 s | 21.439 s |
| Mean allocation / context time | 6.081 / 1.873 s | 6.105 / 1.977 s |
| Mean through local verdict | 141.720 s | 94.761 s |
| Prompt / completion tokens | 25,951 / 19,104 | 28,101 / 11,684 |

The 46.872 s average wall difference was dominated by the second call. The first call took 11.289 s longer on average for the indexed arm. The second took 58.407 s less. In pair 5 the first indexed reservation alone took 158.66 s. Overhead beyond provider reservations changed by only 0.246 s. Allocation, context and handoff figures are included in wall and overlap the other rows. The timed arms include interpreter preparation, prior record ingestion, policy execution, model decisions, lookup, local check, cancellation and settlement. Neither arm had an extra planning model call. No trial exceeded the 300 s estimate. These data say little about general planning reliability, whether workers invent useful labels, or performance with ambiguous or misleading labels.

The watchdog exited successfully after 1,185.694 s with a 1.2 GiB peak. The [terminal](/home/lain/reports/lain-deepswe-20261225/journal-index/flash/terminal.json) contains all ten arms and the [read-only audit](../experiments/world-search/observatory/deepswe/audit_index.py) matched twenty provider streams, measured packets, role journals, grants and ledger settlements. The local engine was idle before and after the test. Its completed request count went from 254 to 274 calls. The initial audit assumed the projection's available count excluded withdrawals. The projector counts authorized rows first. The corrected audit checks authorized rows, active index and delivered evidence separately. The private E6 and withdrawn E7 never reached the tested worker. No trial was retried. After completion the audit reproduced the same totals byte for byte and all 603 files from the frozen source archive matched the manifest.

## Observatory

The [replay exporter](../experiments/world-search/observatory/deepswe/journal_replay.py) uses the [existing pilot viewer](../experiments/world-search/observatory/deepswe/pilot_view.html). Open the local HTML and choose a pair or the nested control. Select a worker to see its dispatch, then follow a journal read back to the original evidence or forward to the first context carrying the derived page. The three scripted controls and ten live arms are identified separately. Only fixed fixture programs can appear in the source panel. There are no private prompts, commands, module names, labels or model answers in the exported page. It does not update the hosted SCC snapshot.

[Firefox checks](/home/lain/reports/lain-deepswe-20261225/journal-index/browser-handoffs.log) covered all thirteen assignments at 1,344 and 390 pixels. Visual inspection exposed a fallback to the older 12,288-token display cap. The export now supplies and [checks](../experiments/world-search/observatory/deepswe/journal_replay.cjs) the measured 32,768 cap. The read link targets first delivery even when another turn uses the same page later.

## Protocol

December 26, 2026. The [previous probe](2026-12-26-delegation.md) supplied the right ID. This [two-step probe](../experiments/world-search/observatory/deepswe/index_control.py) gives Flash a compacted prompt. It must choose one entry by ID and then report the requested component's missing module. A successful handoff requires the correct read, delivery of its evidence only after the choice, and a matching answer. Keep abstentions and invalid actions in the denominator. The test allows no generated shell actions or source execution.

Five pairs run sequentially, alternating which arm goes first. Each pair uses the same component, five diagnostic records, private and withdrawn decoys, a recent package inventory and fresh random eight-letter module names. The target occupies each of the five positions once. Both arms have two calls. The plain view lists visible IDs and kinds. The indexed version adds worker, exit and unverified labels. All records have the same owner and exit. Labels are supplied by the fixture. The extra fields, policy text and instructions cost prompt tokens. No answer is in the index.

[Private launch](/home/lain/reports/lain-deepswe-20261225/journal-index/flash.started) at 14:03:02 CET on Blazux, unit `lain-test-f51e81f9f11142279ccc6d1e7470d9fe.service`, 6 GiB and four CPUs. The [completion wake](/home/lain/reports/lain-deepswe-20261225/journal-index/wake.log) was queued. The first request matched its model trace and showed only the inventory. No SCC or Autolith assignment was started.

Each fresh solve has four slots, one worker, a 7,200 s outer ceiling, a 300 s assignment estimate and two measured turns. Local `qwen3.8-flash-next`, temperature 1, thinking enabled, xhigh, 131,072 model context, 32,768 shared completion cap and 3,450 prompt tokens per turn. The [tokenizer check](/home/lain/reports/lain-deepswe-20261225/journal-index/count.log) showed one source fits with a page, two full sources exceed the limit. The [scripted control](/home/lain/reports/lain-deepswe-20261225/journal-index/dry1.log) exercised the same grant and memory path without model inference.

Heuristic base `55e2c88` plus [603 frozen inputs](/home/lain/reports/lain-deepswe-20261225/journal-index/flash.sha256), manifest SHA-256 `762f698a5fb66a2e02656b30de23eb1e0c0d6591e65a717bc692524532b7573d`. Runtime `9f8516b`, no kernel changes. [Private frozen source](/home/lain/reports/lain-deepswe-20261225/journal-index/flash.tar.gz).

## Composition and authority

The closed object is a plan with the usual opening and continuation. The [Lain library](../experiments/world-search/observatory/delegation.lain) maps a single field of its advisory brief at each decision. As in SICP §2.2.4, the result can be used in the original plan position. As in §1.3, the author supplies procedures for decisions. No observer or model code crosses into the kernel.

- `plan:describe(field, view, plan)` samples `view(rows, board)` at grant time. Other fields, alarms, assignment identities and future continuations survive. Two different fields coexist. For the same field, the outer layer takes precedence.
- `plan:catalog(view, plan)` chooses which columns may accompany a reader's journal references. `journal:provenance` names worker, exit and optional unverified label. The original observation and membership in the index remain separate.
- `plan:recall-by(view, plan)` requests IDs at decision time. Existing `plan:recall(ids, plan)` is the constant version. A policy may compose both operations or use neither.

A minimal change to `(define plan assigned)` is `(define plan (plan:catalog journal:provenance assigned))`. The [author prompt](../experiments/world-search/observatory/deepswe/delegated_prompt.txt) describes these options. [Dialogue](../experiments/world-search/observatory/dialogue.py) accepts a short printable label on a shell command, associates it with that one receipt, and binds the recording role. The optional label is advisory data. [SolveSession](../experiments/world-search/observatory/solve_session.py) stores provenance alongside the archived observation. The private index is separate from the body measured by the turn projector.

[Memory](../experiments/world-search/observatory/journal_tree.py) filters by reader, dependencies and retractions before exposing metadata. A plan may ask for a different view. It cannot grant access, alter the measured tool exit or reveal an arbitrary field. The reader-facing prompt displays up to eight recent visible entries. A successful read of a stored entry creates a private page supported by the source. Reading a private, withdrawn or nonexistent entry yields the same diagnostic. Access to another role's journal is never implied by delegation.

The first offline suite run exposed an obsolete assertion on peer-note arguments. It now checks the actual origin and the absence of a shell label. All [291 tests](/home/lain/reports/lain-deepswe-20261225/journal-index/python2.log) passed before launch, including [index tests](../experiments/world-search/observatory/deepswe/test_index.py). The [initial clock checks](/home/lain/reports/lain-deepswe-20261225/journal-index/first-check.log) also passed. This is a focused suite.

## After the live test

The first Flash decision about what to read took 79.539 s on average from startup with the index. When a plan already knows what kind of evidence it needs, it can ask for that kind directly. This extension came **after** the frozen comparison. It has only been checked with scripted replies.

```clojure
(define preferred (plan:always (data:vector "check parser imports")))
(define plan (plan:prefer-labels preferred assigned))
```

The [turn selector](../experiments/world-search/observatory/turn.lain) ranks refutations first, then matching labels, then other recent observations. A plan may compute new preferences at each decision. The [turn boundary](../experiments/world-search/observatory/turn.clj) checks the shape of the labels. The usual permission, dependency and size checks still apply. The label is a search hint and cannot verify anything. There is no model request to search for a known label.

The [scripted OpenSession test](../experiments/world-search/observatory/deepswe/preferred_control.py) checked the [five delivered prompts](/home/lain/reports/lain-deepswe-20261225/journal-index/preferred.log) against stored bytes. Without an ID pin it selected E1 beyond the eight most recent visible references, skipping private and withdrawn matches. After E1 was withdrawn, the newest eligible entry E12 returned. Fresh matching evidence E13 took precedence over unrelated E14 and survived the appearance of an unsupported E15. Refutation E16 came first on the last delivery.

[Plan checks](/home/lain/reports/lain-deepswe-20261225/journal-index/views-check.log) covered combining views and changing a recall request after expiry while retaining assignments. Both [ordinary lookup paths](/home/lain/reports/lain-deepswe-20261225/journal-index/dry2.log) still delivered the requested evidence when the scripted reader specified the ID. [291 Python tests](/home/lain/reports/lain-deepswe-20261225/journal-index/python3.log) and [23 context tests with 315 assertions](/home/lain/reports/lain-deepswe-20261225/journal-index/context.log) passed. The stopped SCC task was left intact.

The next question is whether workers create useful labels on their own and whether a successor can use them under time pressure. Compare optional discovery and preference under the same budgets, including missing, ambiguous and misleading labels. Report time to first verified result, abstentions, wrong evidence and cost of preparing or repairing the handoff.
