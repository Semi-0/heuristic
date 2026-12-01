# What Lain can inspect and repair

A paired live trial tested journal recovery, selective attention to an existing stock cell and adoption of a child dispatch rule. Both arms used local qwen3.8-flash-next, temperature 1, thinking enabled, a requested 2,048 thinking tokens, medium effort and 12,288 maximum output tokens. The fixture seed changes inputs and order; it does not fix model sampling. Each task ran in a fresh compiler session. [Runner and checks](../experiments/context-attention/probe.clj)

| Seed 101 | Journal | Stock | Child routing |
| --- | --- | --- | --- |
| Baseline | Failed | Failed | Failed |
| Revised | Failed | Failed | Passed |

Lain forked the routing world, tested timed and ordinary cases, selected the child, and the next request used it. In the failed stock case she shadowed the supplied source with an empty port. Replaying the same program after removing that declaration passed all four checks. The final prompt includes a sensor example. It passed one of two further stock fixtures (seeds 103 and 104); the baseline passed neither. The failing revised generation reached its limit. These measurements do not establish reliability. The original seed 101 launcher emitted all six rows before a reader error following a concurrent driver edit. A subsequent full positive-control run exited successfully. [Prompt](../experiments/editor-chat/prompts/editor-context.txt)

## Diagnosing a missed alert

A fresh editor received one symptom and a description of its workspace files and module interface. The seeded monitor used an unconnected inlet. In the first trial Lain read the source and log. The displayed result was a graph representation and the trial reached its twelve-minute limit without a saved change. In the second trial the driver relayed the two requested file-read receipts from the journal. Lain identified the unconnected inlet and saved a general repair. The independent compiler check attached her first saved file to the original input and publisher, then used it on a fresh source at a different floor. It passed both cases, suppressed repeats and recovery, and preserved the original connection after transfer. A fixed-floor control passed only the first source. Each feedback condition ran once. [Editor protocol](../experiments/context-attention/repair_editor.py) · [Event scorer](../experiments/context-attention/repair_check.clj) · [Recorded results](../experiments/context-attention/evidence/repair-and-display.json)

## Inspecting a graph-shaped reply

With two random file values, Lain recovered the correct display using a literal reply. When explicitly asked to inspect the retained cell, she obtained its ID, value and connections. She then defined a two-input formatter and used it on the file reads. The same definition returned the correct result on a fresh random pair in the same execution frame, without another model call. [Editor replay](../experiments/context-attention/display_editor.py)

The original editor trials used working trees based on heuristic 667f4ea and runtime c33c211, compiler 343f08d and the deployed streaming worker (qwen3.8-flash-next, xhigh effort, temperature 1, up to 32,768 completion tokens). Raw conversations and deployment credentials stay on the test host. The scripts take an editor template session, a per-run workspace root and an output directory.

## December 1 rerun after explicit reply support

After the incident gate passed, the paired live trial used seed 101 with the same model, medium-effort settings and eight-turn limit described above. Both arms received the revised shared reply prompt. They differed in the context and world instructions.

| Prompt | Journal retrieval | Stock alert | Child routing and final reply |
| --- | --- | --- | --- |
| Revised | Passed | Failed | Failed |
| Baseline | Failed | Failed | Failed |

The revised worker read the source journal row and returned its word. Its stock program computed a shortfall but omitted the subscription. Neither arm published any alert on inputs 12, 7, 7, 11, 6. The revised world program passed all seven runtime checks, including testing both routes, adopting the child, preserving its parent and serving the next request. It used the eighth turn for adoption and ended on the receipt. The scorer required a final answer within those eight turns. All six positive fixture controls passed and all six negative controls were rejected. [Machine-readable results](../experiments/context-attention/evidence/reply-benchmarks.json)

## Learning from the failed tasks

Lain reviewed her seed 101 stock program, the resulting empty event history, and the world receipts from the run that ended on its eighth turn. She wrote a short working note. The harness stored her evaluated text and supplied it to fresh sessions. Each received the same task as its matched control. The experiment required an explicit, nonempty reply and the original runtime checks. Two trials asked for a note from observations alone. Two used a second note written after seeing the expected and observed behavior side by side. Each note was generated only once. The observation-only note required a syntax correction after an unescaped quote. A preliminary reflection had ended at the same syntax error without evaluating any task.

| Training feedback and fixtures | With note: journal / stock / world | Without note: journal / stock / world |
| --- | --- | --- |
| Observations, seeds 214 and 317 | 2/2 · 0/2 · 2/2 | 2/2 · 0/2 · 1/2 |
| Expected and observed, seeds 428 and 531 | 2/2 · 0/2 · 2/2 | 2/2 · 0/2 · 2/2 |

The four fresh stock floors were 13, 17, 19 and 23. Previously allocated child worlds changed the IDs returned to each worker. The original seed 101 trace was the only task evidence shown when writing either note. Both arms knew the eight-turn budget and were asked to finish with a sentence. Qwen3.8 Flash Next used temperature 0, thinking disabled and a 4,096-token cap throughout the paired tests. This profile differs from the original seed 101 run. The no-note world result on seed 317 failed routing checks even though it returned a sentence. In its matched session, Lain adopted the correct child and reported it. The paired tests ran once per task and condition.

All 24 live cases completed and saved their scorecards. Both live launchers then hit a Clojure reader error because the driver files were edited while they were running. A separate clean replay of every recorded model response through the final driver reproduced both notes, all 24 displayed replies and every runtime scorecard without additional sampling. The six standard positive and six negative controls gave their expected verdicts. Additional compiler controls checked a reply without a publication, a publication without a reply, both together, and adoption with shifted child IDs. Heuristic base f5b53e7, runtime e6b6891, compiler 343f08d. [Paired runner](../experiments/context-attention/feedback.clj) · [Original training evidence](../experiments/context-attention/fixtures/attention-failures.edn)

### Repairing the actual stock program

The direct-edit experiment recompiled the failed seed 214 control and reproduced its exact event stream. That case then became training data. Each worker saw its own program and the cumulative output expected and observed after each public input. Two hidden sequences at the same floor included equality, normal readings, repeated lows, and consecutive distinct shortfalls. They were scored by replaying the frozen program. No held-out values or verdicts entered a model request.

| Feedback on the stock program | Training | Held-out sequences |
| --- | --- | --- |
| Event values, thinking disabled, two edits | Failed | 0/2 |
| Publisher labels and event values, thinking disabled, two edits | Failed | 0/2 |
| Same labeled feedback, original medium-effort profile, two edits | Failed | 0/2 |
| One subsequent compiler-diagnostic turn on that failed submission | Passed | 2/2 |

The fast worker preserved a second subscription that published raw stock. The medium-effort worker's second submission included prose outside executable forms and failed to parse. The follow-up showed that submission and its compiler diagnostic and asked for executable source. It used the same medium-effort Qwen profile (temperature 1, thinking enabled, 2,048 thinking tokens, 12,288 maximum output tokens). Lain removed the raw-stock publication and returned a text reply describing the remaining shortfall wire. At floor 13 the frozen program emitted only 1 and 10 on the first hidden sequence, and only 7, 8 and 13 on the second. The evidence demonstrates a model-authored repair with feedback. It establishes transfer to new inputs at the tested floor. The two-edit trials and the later delivery correction are scored separately. [Exact replies, final source and events](../experiments/context-attention/evidence/retained-attention.json) · [Repair and replay driver](../experiments/context-attention/repair_stock.clj)
