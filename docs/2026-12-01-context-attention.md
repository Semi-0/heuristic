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
