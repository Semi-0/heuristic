# Question-rooted context experiment, 26 November 2026

## Design

Each arm opens an isolated compiler session, one Lain model worker, two lexical frames and one local Datomic catalog. The same worker receives each recognition and answer request. Recognition gets the question and archive metadata. It emits IDs. A session-side Clojure experiment driver reads their transitive parents in journal order, dispatches any selected fixture tools, routes receipts by the persisted call edges, and constructs the next packet. Full history uses the same recognition step and tool interface but includes every visible event body in the answer packet. A selected ID is Lain’s proposed evidence. The network independently inspects TTMS support for the executable price and arithmetic cases. The driver owns scheduling in this prototype. [Lain network](../experiments/dependency-context/runtime.lain) · [Experiment driver and scorer](../experiments/dependency-context/probe.clj)

The price and bracket questions reuse the historical wording, malformed function, executable checks and candidate price networks. Arithmetic reuses the three original questions, with the first operand and subsequent results exposed as live bindings. Each arm has six scored roots: quote, repair, three arithmetic questions, and a new historical-versus-revised quote. A separate mutation check observes the price after changing the order from 140 to 141 and re-reads the unrelated arithmetic result. Evidence has a stable ID within the arm, UTC acceptance time, monotonic sequence and parent references. Time in the follow-up is represented by explicit revision and observation edges. This tests before/after reasoning on an ordered change.

The overlap schedule opens price, repair and arithmetic together. Tool completions are released in reverse call order. A diagnostic for draft revision 2 is also offered to each outstanding revision-1 reader call. The handler compares the observed revision-specific task with the call’s task before waking its root. Later arithmetic follow-ups have an explicit parent and an intervening independent recorded arithmetic answer. The reader uses the existing native parser on the archived draft. Tool delivery order is controlled by the fixture, so these timings exclude real external job latency.

## Measurement

The provider was local Qwen3.8 Flash Next. Temperature 0, thinking disabled, 1,024 completion tokens per call, one recognition plus one answer call per root. Pricing alone permits one extra call if its submitted action fails. Both arms use identical caps. This differs from the earlier 12,288-token thinking-enabled price/repair run. The fresh full-history arm is the timing control. Question latency starts after journal ingress and includes queueing behind other questions. Summed call time measures dispatch through receipt across stages. The totals include recognition, answering and any correction. One run per condition gives a functional check and observed costs.

Harness baseline 9f2ab512435bba1fe513c24ee28c2ad42c42b493; live runs used an export of that commit plus the experiment. Runtime checkout c33c2111a43cd2d1a0140a62df8312848e585d5a had pre-existing local modifications. Compiler reader dependency 343f08d1241b0e23549c0425dcdae9f7a0d8bff0. The final controls use the same exported sources. Run `experiments/dependency-context/run.sh control /absolute/new/control`, then `experiments/dependency-context/run.sh live /absolute/new/live`. Set `LAIN_RUNTIME_ROOT` for a runtime checkout outside the default sibling path. Each command needs a separate writable evidence directory. [Launcher](../experiments/dependency-context/run.sh) · [Cost aggregation](../experiments/dependency-context/compare.py)

## Preliminary evidence

Scripted checks initially exposed missing lexical environment facilities in the prototype. After registering the existing Soul extension, the controls passed. In the first live pilot, both full-history arms passed all six roots. Both selected-context arms passed bracket repair and the arithmetic chain. Both found the identifying invoice and chose the correct pricing rule, but one omitted the QUOTE tag and one used the archive lookup ID instead of the printed invoice ID. The dependent historical-price check consequently failed in both. The pilot wrote all four summaries; its process later exited with a source-reader error after its temporary source copy was replaced during execution. The final trial below uses its own untouched snapshot, a more explicit price action description, a bounded correction and a wrong-revision receipt challenge. Pilot results are retained separately. [Pilot artifacts](/home/lain/reports/dependency-context-live-20261126)

In the next matched trial the generic quote rejection still left three of four sessions choosing the whole-order rule after correction. Serial full and selected both passed 4/6, overlapping full passed 5/6 and overlapping selected passed 4/6. Bracket and arithmetic passed throughout. All four scripted controls passed. A follow-up kept the same call cap and recorded the actual TTMS callable predictions at the invoice quantity in the correction receipt. Only an obtained invoice belonging to the current question can unlock that receipt. The provider must still select and submit the callable. Scripted controls deliberately submit a wrong first quote to exercise this path. [Generic-feedback run](/home/lain/reports/dependency-context-final-live) · [Controls](/home/lain/reports/dependency-context-final-control)

The tracked runtime Clojure diff at measurement had SHA-256 `274c208368855155a4d1db05b8c6f8e8ac129f9a5dcf7a410db6f0de460103f0`. The quoter and arithmetic use live TTMS evidence. The repaired function is compiled and evaluated at four held-out quantities. Historical comparisons are scored separately from callable execution. The host directly inspects the marginal port during the mutation control; that check alone cannot credit Lain with selecting it.

## Final measured comparison with callable feedback

| Schedule | Answer context | Supported roots | Calls | Answer-stage input tokens including correction | Total tokens across both stages | Summed model-call seconds |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Serial | Full history | 5/6 | 13 | 11,953 | 16,110 | 13.02 |
| Serial | Selected dependencies | 5/6 | 13 | 5,030 | 9,187 | 10.76 |
| Overlapping | Full history | 6/6 | 13 | 15,506 | 19,903 | 13.16 |
| Overlapping | Selected dependencies | 4/6 | 13 | 4,225 | 8,622 | 9.86 |

All four live arms first submitted the wrong price rule, then used the concrete receipt and submitted the marginal rule. The network returned 26,000 cents with the invoice, policy and target-count premises. Every repaired function was admitted and returned 15,800, 20,000, 21,050 and 26,450 on the held-out inputs. Arithmetic returned −2980, −149 and 1 with compiled references to previous results and TTMS support from the initial operand. The quantity revision updated the marginal quote to 26,150 while the arithmetic result stayed at 1. Both overlapping schedules rejected the wrong draft diagnostic; their valid repair receipts returned to repair and the price receipt returned to price.

The strict score also requires the selected packet to contain every required evidence ID (the full-history packet naturally contains more IDs), and the relevant tool to have been requested by the same root. In both serial arms the model fixed the bracket without requesting the reader diagnostic, so repair lost its provenance point. In overlapping selected context the price recognizer chose policy and invoice but omitted the target-quantity record. The executable still had target-count support, and the exact question included 140, yet the selected packet lacked that archive ID. The historical follow-up returned both correct amounts as JSON strings. The verifier required integer amounts and a supported original price answer. Overlapping full history passed both checks.

Across the two schedules, selection used 43% and 57% fewer total tokens, respectively. Every arm made 13 real calls. The latency figures depend on the local worker and workload. Selectors also picked incidental records on some turns. Neither smaller packets nor executable correctness guarantees complete or minimal evidence. There were four isolated scripted controls with all 24 scored roots and four mutation checks passing. Local artifacts include every recognition, answer and correction packet, responses, answer-parent lists, timestamps, tool receipts, and Datomic databases. Compact results in the repository include question-level latencies. [Machine-readable measurements](../experiments/dependency-context/measured.json) · [Live evidence](/home/lain/reports/dependency-context-receipt-live) · [Control evidence](/home/lain/reports/dependency-context-receipt-control)

## Stored descriptions for dependency links

The prototype now transacts each event and its dependency records together in Datomic. Each link has a relation, an exact target event reference, and a short English description generated from the relation and the endpoint labels. A source can have several different relations to the same target. The recognition index includes these descriptions without the event bodies. The answer packet groups the links with their source event and includes the selected original records and their ancestors in journal order. Earlier databases retain their parent IDs; this experiment writes descriptions for new events.

For example, the original quote can have a model-selected link to the policy and a separate TTMS premise link to that same policy. A runtime premise link can also reach the target quantity even when Lain did not select that record. The price and arithmetic fixtures map inspected source cells to archived records. The invoice premise points to the first accepted receipt that published the invoice value. The original quote continues to point to the initial quantity after revision 2 arrives. General-purpose runtime cell-to-archive mapping and token-budgeted, incremental expansion remain open. This trial exposes the entire metadata index to the recognizer and expands the selected ancestry for answering. [Storage and context assembly](../experiments/dependency-context/probe.clj)

All four scripted controls passed, including checks of the stored TTMS targets and historical revision. The live trial used the same six roots and sampling settings as the earlier receipt comparison on the local workspace atop 7a926d2.

| Live arm | Supported roots | Total tokens |
| --- | ---: | ---: |
| serial-full | 5/6 | 37,267 |
| serial-selected | 6/6 | 21,743 |
| overlap-full | 6/6 | 37,802 |
| overlap-selected | 3/6 | 18,143 |

In the overlapping selected arm the computed quote had all three TTMS premises. Recognition omitted the target event on that turn and returned an empty selection for the first arithmetic question. The historical answer later recovered both exact integer amounts but inherited the original quote’s failed packet-support score. The serial selected arm passed all six roots. These observations measure the entire protocol change, including premise references and prompt changes. [Control evidence](/home/lain/reports/described-dependencies-control-02) · [Live evidence](/home/lain/reports/described-dependencies-live-01)

## Thinking enabled at temperature 1

On 26 November at 17:41 UTC the described-dependency experiment started fresh scripted controls and live runs for the two schedules and two context policies. All use the Flash sampling defaults. For comparison with the earlier run, each live call retains the 1,024-completion-token limit shared by thinking and visible output, and the same 90-second HTTP timeout. The experiment records the visible response, finish status and provider token usage at each stage.

The operator increased the default to 12,288 completion tokens while the 1,024-token run was in progress. The original live run stopped after five saved responses in its first arm. Its completed scripted controls passed all 24 roots. The replacement uses fresh sessions, thinking enabled, temperature 1.0, 12,288 completion tokens per call, and a 600-second HTTP deadline. The root and source selection protocol, experimental tasks, and scoring stay as in the described-link trial. [Partial 1,024-token run](/home/lain/reports/dependency-context-thinking-t1-live)

The 12,288-token trial was superseded after one live response. The first serial-full recognition call used all 12,288 tokens for reasoning, returned empty visible text, and finished with length after 362.9 seconds. Its four scripted controls passed all 24 roots. That run predates trace recording. [Partial 12,288-token run](/home/lain/reports/dependency-context-thinking-t1-12k-live)

## Pi-budget xhigh trace trial

At 17:55 UTC the experiment started fresh controls and four live sessions. Pi's local gx10-blazux profile for qwen3.8-flash-next specifies a 131,072-token context window and 32,768 maximum completion tokens. This trial requests xhigh, temperature 1.0 and thinking enabled, with the full 32,768 shared by reasoning and visible output. The HTTP deadline is 40 minutes per call. Each completed response including one ending in length gets a UTF-8 trace file if a thinking field is available. Its reply record includes the file name, byte length and SHA-256. The trace stays outside subsequent model messages. Controls use clearly labeled synthetic trace text. The four live conditions run concurrently in separate JVMs and Datomic databases against one model endpoint. Per-question scheduling and scoring within each condition follow the earlier experiment. Wall times include contention and batching and should not be directly compared to sequential-arm runs. [Live artifacts](/home/lain/reports/dependency-context-xhigh-pi-live) · [Scripted artifacts](/home/lain/reports/dependency-context-xhigh-pi-control)

All four live conditions completed by 19:36 UTC. Each passed six supported roots, passed the mutation check, and used twelve model calls. All four scripted controls also passed. The four live sessions ran for about 101 minutes wall time in total. The audit verified all 48 nonempty live reasoning files against their saved lengths and SHA-256 checksums (1,670,910 UTF-8 bytes).

| Schedule | Context | Supported roots | Reasoning tokens | Total tokens |
| --- | --- | ---: | ---: | ---: |
| Serial | Full | 6/6 | 74,607 | 112,250 |
| Serial | Selected | 6/6 | 103,204 | 122,367 |
| Overlapping | Full | 6/6 | 137,437 | 171,264 |
| Overlapping | Selected | 6/6 | 96,729 | 114,361 |

Across arms the provider reported 411,977 reasoning tokens and 520,242 total tokens. All four pricing selectors included policy, target and invoice, and all quotes passed on the initial answer. The overlapping selected arm chose the archived start operand and passed the historical comparison. The overlapping full-history arm's historical selector used its entire 32,768-token allowance and returned no IDs. Its returned trace repeatedly weighs alternative evidence sets, including whether the earlier quote answer also requires its invoice receipt. The next full-history answer call still received the original records and returned the two amounts correctly. Thus 24 passing final checks include one intermediate selection that did not complete. These are four single trials with several settings changed together. [Portable results](../experiments/dependency-context/measured-xhigh.json) · [Live comparison and trace audit](/home/lain/reports/dependency-context-xhigh-pi-live/comparison.json)

## December 1 rerun after the incident gate

The same six questions ran with the original published Qwen profile (temperature 0, thinking disabled, 1,024 completion tokens per call) and the current scorer. The full-history and selected-evidence serial runs both passed 6/6. With overlapping questions, selected evidence passed 5/6 and full history passed 4/6. Both overlapping arms submitted a correct executable repair but omitted the required reader diagnostic. Full history also returned the correct quote amounts as JSON strings, where the request required integers. Every arm used the permitted price correction and passed the independent revision check: 26,150 cents after the order changed, with the unrelated arithmetic result still 1.

The local editor's incident run was a prerequisite for launching this comparison. The dependency experiment has its own prompts and runtime driver. These results measure the six-question protocol. [Per-question verdicts](../experiments/context-attention/evidence/reply-benchmarks.json)
