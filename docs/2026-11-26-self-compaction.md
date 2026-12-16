# Soul self-compaction and speaker provenance

The [isolated session](../experiments/self-compaction/session.lain) runs a single worker per arm. Semi, also known as Lin, Codex, and fixtures have distinct input channels. Semi and Codex both use the provider’s ordinary user role. Speaker identity comes from the receiving channel. The parent environment exposes the names and aliases, the last dispatched request, a metadata-only journal index, and the active lexical environment.

The [driver](../experiments/self-compaction/probe.clj) freezes a shared synthetic journal before opening the three arms. An actual CLI subprocess emits the two random run values and the unrelated job’s value. The journal records Lain as the call’s author and CLI as the output’s source. The output links to the call, which links to the request and the ingress cell’s TTMS premise. The test also sends the identical text and client ID through both speaker channels and retries one channel. Datomic stores exact event EDN. Queries can join by speaker, kind, sequence, and dependency. Indexed Lain claims retain the existing catalog author semantics.

The full arm receives the complete history. The recent arm receives the final eight historical events. The self-compaction arm first asks the model to install a callable selection policy in its lexical child, before dispatching the challenge. Soul resolves its selected IDs in journal order and preserves the role instructions and the current question. The arm permits four retrieval rounds, followed by a response with retrieval disabled. The driver records invalid selections and exhausted budgets. All live calls use Qwen3.8 Flash Next at temperature 1.0 with thinking enabled and a 12,288-token generation cap. The manifests record exact settings, source hashes, and both repository revisions.

## Controlled result

The transport supplied scripted Lain forms. The compiler admitted the selection network, executed the actual Datomic query and reads, and admitted the final answer. The compacted opening request omitted both run values and the model-facing read receipts returned the original events. The scripted answer attributed the first run to Semi and the retry to Codex. The recent-only control returned unknowns.

| Condition | Initial message-array bytes | Recall requests |
| --- | ---: | ---: |
| Full history | 6,949 | 1 |
| Recent history | 2,333 | 1 |
| Selection policy with Datomic | 2,877 | 3 |

The compacted opening request was 4,072 bytes smaller than the full-history request. The treatment also used one policy-construction request. Provider token usage is unavailable for controlled transport. In live mode the report records first-prompt token reduction and total setup, retrieval, and answer usage.

The nominated child inherited a callable from the original scope and stored a new definition that resolved to 42. The nomination response finished in the original scope and stored its final verification definition there. Two subsequent CLI completions committed environment observations through the existing `host/publish-input!` and `host/observe!` APIs. Each observation triggered and admitted a response on the same worker in acceptance order, with no additional user ingress. Replay caused no extra request. Lain read each exact result through the inspectable `last-environment-update` binding. The callback belongs to the isolated session.

- [Controlled summary](/home/lain/reports/lain-self-compaction-20261126-verified/summary.edn)
- [Admitted policy source](/home/lain/reports/lain-self-compaction-20261126-verified/self/policy.edn)
- [Full challenge packet](/home/lain/reports/lain-self-compaction-20261126-verified/full/request-1.edn), [recent challenge packet](/home/lain/reports/lain-self-compaction-20261126-verified/recent/request-1.edn), [compacted challenge packet](/home/lain/reports/lain-self-compaction-20261126-verified/self/request-2.edn)
- [Datomic receipts](/home/lain/reports/lain-self-compaction-20261126-verified/self/datomic.edn) and [journal](/home/lain/reports/lain-self-compaction-20261126-verified/self/events.edn)

The editor ingress check also passed for both speaker channels, the fixture channel, and the dependency chain of workspace receipts. The context store and policy suites passed 16 tests with 67 assertions. The broader Soul suite reported one timeout in `definitions-survive-later-responses-and-source-replay`. Running that test against the checked-in Soul session source reproduced the same timeout while waiting for its second response.

## Live attempt

The matching live run attempted the full and recent challenges plus policy construction. The Java HTTP client hit a socket permission error on all three calls. A direct loopback HTTP probe also failed to connect. There were zero provider completions, so model-authored policy quality, live recall, and token cost remain open. The live run terminated with a failed gate and saved its request packets and transport errors. [Live summary](/home/lain/reports/lain-self-compaction-20261126-live-verified/summary.edn)

Run from the workspace with a fresh output path. The optional endpoint is the provider’s API root.

```sh
experiments/self-compaction/run.sh /path/to/new-evidence-directory live
experiments/self-compaction/run.sh /path/to/new-control-directory controlled
```

## Live network recovery

The live self-compaction rerun started after the localhost model-list probe succeeded outside the network sandbox (2026-11-26T10:27:38+00:00).

The approved execution outside the network sandbox reached the same localhost endpoint. Flash returned HTTP 200 and used 2,950 prompt tokens and 1,744 completion tokens. Its full-history response named both values and requesters correctly in prose. The generated recall call included unresolved argument names. The driver timed out waiting for its result and exited before the other arms. [Provider response](/home/lain/reports/lain-self-compaction-network-recovery/full/response-1.edn)

## Application arity and autonomous repair

The active Soul compiler checks known positional arity before compiling the operands. A fixed-signature primitive can publish parameter names. Native closures use the declared input and explicit output port count. The experiment journals an arity rejection and returns it to the same worker, with one repair attempt per recall arm. The control supplied nine arguments including unbound names, received the expected four parameter names and counts, and produced an executable correction. Its retrieval, lexical, and autonomous delivery gates passed. [Control packets](/home/lain/reports/lain-arity-control/full/request-2.edn)

The live comparison and a separate replay of the original nine-argument failure started on November 26 at 10:37 and 10:38 UTC. Both retained the worker defaults and 12,288-token cap.

The targeted replay sent the saved malformed response through the compiler. Flash received the resulting diagnostic and produced a corrected four-string call on its first live repair attempt. Soul executed it and verified both values and both speakers. The repair consumed 3,370 input tokens and 908 completion tokens. The original response in this test was replayed. [Repair evidence](/home/lain/reports/lain-arity-live-repair/summary.edn)

The independent three-arm run terminated without passing recall. Full history produced the correct associations in prose and failed source admission. Recent-only and compacted recall both reached the 120-second HTTP deadline. Flash wrote an admitted policy that selected eight recent events. The first compacted packet omitted the values, but the run produced no retrieval or verified attribution from that arm. The lexical-child and environment-update gates ran in the passing scripted control. The immutable compiler session suite passed 22 tests with 154 assertions. [Live comparison](/home/lain/reports/lain-arity-live/summary.edn) · [Controlled comparison](/home/lain/reports/lain-arity-control-final/summary.edn)

## Session-only recovery

The session-only comparison started at 10:47 UTC on November 26. Each arm uses a 600-second HTTP deadline, temperature 1.0, thinking enabled with a 1,024-token thinking budget, and a 12,288-token completion limit.

The first session-only trial returned all HTTP responses. Full history passed, but the recent and policy arms produced invalid source or no usable action. The compacted prompt saved 1,851 input tokens. [Thinking-budget trial](/home/lain/reports/lain-session-recovery-live/summary.edn)

A matched trial with temperature zero and thinking disabled returned executable full and recent answers. The setup reply quoted the policy definition inside an answer call, so it did not install a callable. The subsequent trial moved the answer interface into the recall phase alone. All arms retained the same sampling and HTTP settings. [Direct-generation trial](/home/lain/reports/lain-session-direct-live/summary.edn)

## Quoted code in the Soul runtime

The default runtime advanced to datalog-research main at c33c211. Its quotation suite passed 8 tests with 37 assertions. Through Soul's model-reply admission interpreter, a scripted reply installed six forms, replaced the head of a quoted expression with multiplication, and evaluated the original and rewritten forms to 8 and 12 in the same lexical environment. The controlled comparison also passed recall, provenance, lexical-child and environment-update checks. The earlier live window trial admitted the policy and failed recall. These runs leave live agent-authored rewriting unmeasured. [Controlled comparison](/home/lain/reports/lain-quotation-main-control-20261126/summary.edn) · [Earlier live trial](/home/lain/reports/lain-session-window-live/summary.edn)

## Twelve retrieval rounds

At 11:12 UTC the live comparison started on runtime c33c211 with a twelve-round ceiling. All three arms share a fresh frozen fixture. The earlier four-round run used a different fixture and runtime. The generation cap remains 12,288 tokens per completion with temperature zero and thinking disabled.

The live trial finished. Full history answered correctly. The self arm saved 1,791 first-prompt tokens, issued two queries and two reads in four retrieval rounds, then submitted its answer with eight rounds available. Its second query found rows linked to the original requesters, but it read later events and supplied an error and query rows as the values. Total self-arm usage was 12,130 tokens. The downstream lexical and environment tests were gated on recall. [Live summary](/home/lain/reports/lain-twelve-rounds-live-20261126/summary.edn)

### Second twelve-round live trial

Started at 11:20 UTC on runtime c33c211 with the same settings and a fresh fixture shared by the three arms. The host reported 21 GiB available at startup. The launcher ran under GNU time to capture peak resident memory.

The trial completed in 64.58 seconds with peak resident memory of 1,005,280 KiB for the experiment command. Full history returned both values and attributed them correctly. Recent history returned UNKNOWN. The self arm installed its eight-event policy and omitted both values. After an invalid event-kind filter, it queried by speaker and read two events, then answered after four rounds without recovering either CLI result. Its first prompt used 1,141 tokens versus 2,868 for full history. Total usage reached 12,320 versus 3,010. The lexical-child and environment-update stages require successful recall and did not run. [Live results](/home/lain/reports/lain-twelve-live-20261126T112020Z/summary.edn)

## Typed CLI results

At 11:25 UTC a scripted comparison and live comparison were queued on runtime c33c211. Each compares three arms sharing its own frozen fixture with twelve retrieval rounds, temperature zero, thinking disabled and a 12,288-token completion cap. The typed schema, write interface and query guidance changed together.

The scripted comparison passed. The first live trial retrieved both original events and returned the exact stdout values, plus the lowercase channel names semi and codex. The original case-sensitive scorer rejected the speaker strings and skipped the subsequent gates. [First typed trial](/home/lain/reports/lain-typed-cli-live-20261126/summary.edn)

For the fresh trial the scorer compares speaker names and registered aliases case-insensitively and continues to compare stdout exactly. CLI storage also checks the requester reference against the archived tool call. Raw responses and earlier scores are preserved.

In the first live trial the compacted answer matched both values and both channel identities from the passing full-history answer when normalizing speaker case. The policy arm used 6,668 total tokens. A fresh live trial with the corrected scorer failed at the reply protocol. Flash submitted duplicate bare queries inside tool-call markup, projected Datomic entity IDs, and omitted recall:continue. It reached neither the exact reads nor a final answer. Full history passed in both trials. The final scripted comparison passed recovery, provenance, lexical-child and environment-update checks. Three focused tests passed 20 assertions, covering the compiled agent write, replay and conflict handling, missing evidence, nonzero CLI exit and mismatched requester rejection. [Fresh live trial](/home/lain/reports/lain-typed-cli-verified-live-20261126/summary.edn) · [Scripted control](/home/lain/reports/lain-typed-cli-verified-control-20261126/summary.edn)

## Complete store and fetch examples

At 11:34 UTC a scripted and a live comparison were queued on runtime c33c211. The twelve-round budget, temperature zero, disabled thinking and 12,288-token completion limit were retained. In the policy setup and compacted recall packets, complete Lain replies illustrate lookup, exact read, evidence-backed write and readback. Sandpiper is the unrelated fixture used for the examples. Each comparison freezes fresh values across its three arms.

The live recall comparison passed. Lain used the supplied discovery query and two exact reads, returned both values with the correct requesters, and omitted both values from the initial packet. The first prompt used 1,203 tokens versus 2,893 for full history. Setup, retrieval and answering cost 9,471 tokens versus 3,036 for full history. Recent history supplied unrelated checkpoints. Live lexical nomination emitted def instead of define and produced no valid child, so environment continuation did not run. The scripted control passed all stages. All four example expressions were extracted from the recorded control packets and executed against an isolated store seeded with the same journal, including storage and readback of the note. All four were present in both live packets. The recall task exercised query and reads only. [Live comparison](/home/lain/reports/lain-complete-examples-live-20261126/summary.edn) · [Control](/home/lain/reports/lain-complete-examples-control-20261126/summary.edn)

## Guide-assisted lexical child

At 11:39 UTC a control and live comparison were queued. The lexical phase archives the runtime's how-to-think-in-lain.md and prompts the worker to read section 17 through Datomic. It verifies the receipt and includes it in both lexical tasks. Guide retrieval, nomination and the next child turn each allow up to three attempts. The unchanged recall acceptance gate precedes the lexical test.

The initial control exposed a document ID being validated as a journal dependency. Receipt records now retain an explicit external archive reference. The corrected control passed. A live comparison passed recall but the provider returned HTTP 400 for the first guide packet, which had a trailing system message. The revised driver puts the guide instruction in the ordinary task message. [HTTP 400](</home/lain/reports/lain-guide-refs-live-20261126/self/transport-error-7.edn>)

The final live comparison passed recall and all lexical checks. The guide read, nomination and child execution consumed four model calls and 2,493 tokens. Nomination and execution each passed on their first attempt. On the same worker the original turn finished in its original child, the nominated child inherited the callable, and its new definition stayed local. CLI updates woke the worker without new user input, but admission and exact-value checks failed. The final scripted control passed every stage. [Live results](/home/lain/reports/lain-lexical-guide-final-live/summary.edn) · [Control](/home/lain/reports/lain-lexical-guide-final-control/summary.edn)

## Autonomous CLI response repair

At 11:45 UTC the live comparison and scripted control were queued. Updates now allow one initial reply plus two repairs. The control supplies malformed source on the first update and an admitted wrong string on the second. Each diagnostic links to the original update and failed response.

The first replay delivered both diagnostics, but Flash repeated journal headers on its retries. The initial independent comparison passed recall and failed the guide-read gate. In the revised packet the task lineage, failed reply and diagnostic are quoted as data. The focused replay used the archived malformed live reply for the first update and a deliberately incorrect admitted string for the second. Live Flash repaired each on its first corrective attempt with no new user input. The final scripted control passed all stages. [Initial replay](/home/lain/reports/lain-cli-feedback-replay/summary.edn) · [Revised replay](/home/lain/reports/lain-cli-feedback-quoted-replay/summary.edn) · [Scripted control](/home/lain/reports/lain-cli-feedback-quoted-control/summary.edn)

The final independent comparison passed recall and failed to complete the guide read in three attempts. It did not reach autonomous CLI delivery. [Independent live run](/home/lain/reports/lain-cli-feedback-quoted-live/summary.edn)

## File-backed context

A controlled and live comparison use typed Datomic file references and a short initial instruction. The new gate requires a successful read of the example file as well as exact recovery of both original observations. The inline example comparison is the historical baseline.

The 11:53 UTC file-backed comparison passed live recall. The first setup packet used 349 input tokens and the first recall packet used 838. In the earlier inline-example run they used 719 and 1,203. Total self-arm cost increased from 9,471 to 12,436 tokens across these independently seeded trials. The guide-read stage failed in the live file-backed comparison; the control passed all stages. [Live recovery](/home/lain/reports/lain-file-library-live/summary.edn) · [Control](/home/lain/reports/lain-file-library-control/summary.edn)

The staged editor catalog contains six facts with path, file type, SHA-256 and a chunked snapshot. The editor uses the read-only projection of this catalog. A direct comparison verified all six against disk and Datomic. The native editor received one user message, read its workspace document, ran two precreated scripts, and recorded a separate wakeup for each output. It displayed FIR PINE and cleared pending. An earlier attempt woke correctly but returned an unresolved expression for the final answer. [Confirmed transcript](/home/lain/reports/lain-editor-file-confirmed/@display.json) · [Editor chronology](/home/lain/reports/lain-editor-file-confirmed/chronology.json)

A fresh browser session on the installed /soul/ entry displayed the native Semi textbox and the Codex supervisor input; the server acknowledged the supervisor message. The dedicated editor runtime uses a single native display sink. The supervisor form targets the second ingress on that same session. Existing sessions stayed active during installation.

## Policy-selected dependency index

At 12:50 UTC a controlled and live comparison were queued with LAIN_DEPENDENCY_INDEX=1. The compacted arm can carry up to eight metadata-only event references independently of the text window. The new gate requires actual Datomic expansions connecting both selected CLI outputs to their originating speakers, plus complete reads of both original outputs. The comparison retains the prior model settings and twelve retrieval rounds.

The first scripted control passed all gates. The first live setup used list syntax for let bindings and failed admission before recall. The follow-up run clarified that both fields contain projected IDs and that the data record can be the network body. A focused test verified both provenance hops, speaker labels, payload omission and rejection of an unknown ID (10 assertions passed). [Initial live run](/home/lain/reports/lain-lineage-live/summary.edn)

The second live trial admitted the model's policy and retained all three output references, including the distractor. The model returned UNKNOWN without retrieval. With an executable first lookup constructed from its own first reference, the next live trial expanded the first chain and read the exact value, then returned UNKNOWN for the retry. That trial used 1,181 initial prompt tokens against 2,923 with full history. [Unguided run](/home/lain/reports/lain-lineage-verified-live/summary.edn) · [Guided run](/home/lain/reports/lain-lineage-guided-live/summary.edn)

The feedback variant gives the model one opportunity to reconsider UNKNOWN when an unexpanded reference remains and retrieval budget is available. It names the first such reference in journal order using only policy selections and observed receipts.

The live feedback variant produced a header-only response twice and spent its repair attempt on the first such response, so this trial did not exercise the unchecked-reference feedback. The next variant generates two executable examples over every selected reference in journal order, including distractors. One expands lineage and the other reads the archived events. The runtime constructs the examples without inspecting their payloads. The model must issue the operations and interpret the receipts. [Feedback trial](/home/lain/reports/lain-lineage-repair-live/self/summary.edn)

With batch examples, live Flash wrote its policy, retained three CLI output references, expanded all three chains and read all three original events. It answered with both exact target values and attributed the requests to Semi and Codex. Neither value appeared in the first compact packet. The full and compact initial packets used 2,923 and 1,396 tokens respectively. Full recall used 3,076 total tokens and the compact arm used 9,079 across setup, retrieval and answer. The separate lexical stage stopped at its guide-read gate, before the CLI wakeup stage. The final scripted control passed all stages. [Live comparison](/home/lain/reports/lain-lineage-batch-live/summary.edn) · [Controlled comparison](/home/lain/reports/lain-lineage-batch-control/summary.edn)

## Automatic editor compaction

The Pi settings for gx10-flash-next-autoround use a 131,072-token window, a 32,768-token reserve and a 20,000-token recent target. The editor measures each text message with Pi's text fallback of one estimated token per four UTF-16 code units, rounded up per message. At the threshold it sends the full request. Above it the role description gains retrieval instructions and up to eight recent output references. The journal retains the exact events. The latest receipt and question take priority over prior turns. A single exact question can itself exceed the target. This deterministic session projection uses one model worker and one lexical child. [Threshold and lookup checks](../test/lain_harness/editor_compaction_test.clj)

Fourteen focused assertions passed, including the exact trigger boundary, CLI-triggered rollover, lossless paged reads and exclusion of queued users. In the live editor, replacing a loaded factory on disk left its previous bindings cached. A distinct compaction factory imported into a fresh session reused the loaded execution handlers. Flash called journal:index and journal:read, received their pages in the same turn, and answered “semi”. The live probe used a short history. [Live chronology](/home/lain/reports/lain-editor-auto-compaction/live-chronology.txt)

## Mobile editor session

The authenticated Soul launcher reopened the same running session from fresh Chromium browser contexts. Touch emulation at 320×568, 390×470, 812×375 and 390×844 kept the Interact transcript and Send control within the viewport. A source edit could be entered and reverted. A chat draft survived switching views. Codex submitted a display check and the live worker answered MOBILE-READY. On reopening, both source and transcript scrolled. Physical iOS and Android keyboards were outside this check. [Launcher](../experiments/editor-chat/open.mjs) · [Mobile layout](../experiments/editor-chat/mobile.css)

## Identity inside a lexical child

Two isolated Soul sessions asked “Who are you?” with the historical conversation role and a common instruction to return the answer as an executable string. The first evaluated to “I am an AI assistant designed to help you with various tasks.” Prepending “You are Lain. This instance of you is created in a lexical child of the Lain network.” produced “Lain”. Both forms were admitted on the first attempt with qwen3.8-flash-next, temperature zero, thinking disabled and a 12,288-token generation limit. One matched pair tests immediate self-identification. [Historical role](../environments/conversation.lain#L21) · [Packets and receipts](/home/lain/reports/lain-network-identity-L7TJoh)

## Clock expression in the Soul editor

In the running November 26 session, the model emitted journal headings and literal write and CLI vectors when asked for the time. A fresh editor prompt documents `(reply (clock:now))`. The first test used an asynchronous clock operator and displayed before its value arrived. The final version samples UTC synchronously when evaluating the expression. In an isolated live editor session, asking “What time is it now?” produced the documented expression and returned `2026-11-26T14:59:48.139847283Z`. The verification compared the returned time with the request and observation bounds. [Clock binding](../experiments/editor-chat/editor_time.clj) · [Editor entry](../experiments/editor-chat/soul-editor.lain)

## Inline language guide

A fresh live Soul editor session loaded the complete role prompt and short Lain guide into its system context. Given a plain-language request to define a reusable tripling network and apply it to 14, the model emitted `(define triple (network [x] (* x 3))) (reply (triple 14))`. The editor displayed 42. [Prompt assembly](../experiments/editor-chat/soul-editor.lain#L9)

## Explicit S-expression prompt

A fresh editor session was asked to run a saved shell script and return its exact output. The prompt required parenthesized S-expressions and showed the difference between a CLI call and an event vector. The script printed a random value absent from the question. The journal recorded a CLI continuation and the editor displayed the exact value, `CLI-f53f348a1fdc`. [Role prompt](../experiments/editor-chat/prompts/editor-system.txt)

## Thinking in chat history

A fresh live Soul editor session ran a saved script and returned its exact random output. The transcript included two Thinking rows in order, one for the call and one for the response after the CLI receipt. The native widget returned 133 and 223 characters respectively. Mobile Chromium rendered both rows in Interact. [Transcript projection](../experiments/editor-chat/editor_chat_history.clj#L64)
