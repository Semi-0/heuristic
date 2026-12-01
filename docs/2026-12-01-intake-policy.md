# Can Lain change the evidence she receives next?

The incident adapter initially accepts every local record. On the full sixteen combinations of incident ownership, revision status, approval and team linkage, this admits eight rows, including obsolete notices, and loses a linked team's current approval. The desired briefing requires three rows. The model receives an operator complaint, the quality objective and a description of its session workspace. It can inspect the live Soul runtime with `(loop:source)`, review the previous dispatch and save an alternative Boolean Lain network. The experiment does not supply the desired expression.

The adapter compiles the saved network in the editor and observes its output on every flag combination. Two held-out incidents use fresh random record IDs and shuffled orders. Only the rows accepted by the selected rule enter the next briefings in the original conversation. The worker must return the required IDs in order. The root is evaluated on the same fixtures. The model's tuning response and both later answers are distinct turns. This measures a session-scoped intake adapter; the host controls the objective, grading and dispatch. A closure-inspection receipt and a successful policy change are independent observations. [Live runner](../experiments/context-attention/loop_trial.py)

The local host began the December 1 trial with the deployed qwen3.8-flash-next editor worker, thinking on, xhigh effort, temperature 1 and a 32,768-token per-call ceiling. The live trial allows twelve minutes for tuning, up to four neutral file-read relays and eight minutes per briefing. A startup attempt ended before any model input when the textbox was not ready. The retry waits for the widget and uses a fresh run.

In the ordinary editor, user messages, fixture messages, execution receipts and subscribed results enter the chronology. The request network reads it and supplies the model input. The core runtime compiles the model's completed source in its lexical child. In this experiment the incident adapter runs before fixture rows are submitted. Ordinary user messages reach their existing inbox directly. The runtime closure shows the model and compiler wiring; the adapter's file and dispatch audit expose the incident policy. [Editor wiring](../experiments/editor-chat/soul-editor.lain) · [Runtime closure](../soul-refined.lain) · [Trial adapter](../experiments/context-attention/loop_trial.py)

In a separate model-free editor session, calling `(loop:source)` returned a document containing the live `runtime` closure. Its compiled form showed `lexical-child`, `describe-environment` feeding `model:input`, and `incremental-compile` reading `model:output`. This check establishes what a worker could inspect. The behavior measurements below use its own visible actions.

## First edit

Lain submitted a file write and a reply in the first tuning turn. The visible program contained no runtime inspection or file read. Her policy recovered all three required approvals. It also passed every record with both local and linked false. She explained that branch as preserving ordinary conversation. In the trial, only incident records reach the filter. Ordinary chat uses the editor's existing input.

| Routing on all 16 flag combinations | Original rule | Lain's first edit |
| --- | ---: | ---: |
| Correct decisions | 9 | 12 |
| Required approvals delivered | 2 of 3 | 3 of 3 |
| Unwanted rows admitted | 6 | 4 |

The first held-out briefing received seven records, including four unrelated ones. The worker did not produce a final answer within eight minutes. The driver closed the session before sending a second briefing. The first edit improved routing and failed the end-to-end criterion.

## Feedback trial

A fresh editor session started from the exact policy Lain wrote. The compiler reproduced its sixteen decisions. The new operator request identified the false deliveries, asked Lain to trace ordinary chat and incident intake, and supplied the dispatch audit through the same file interface. The two briefing fixtures are generated after this session freezes its selected policy.

Lain submitted `(loop:source)`, a journal index, three archive queries, reads of the existing policy and audit, and a replacement policy in one program. The editor displayed the successful write and both file-read receipts. The program did not feed the closure or audit result into the new policy, and the reply string was identical in the success and fallback branches. Her explanation correctly distinguished ordinary chat from filtered incident records. The evidence supports successful inspection and repair on request. The complaint and manifest also contained enough information to derive the fix.

The corrected network returned the desired result on **16/16** flag combinations, up from **12/16** for the saved first edit and **9/16** for the original rule. Both fresh briefings received precisely their three required records. The displayed answer was a graph value on both turns. Neither contained the requested comma-separated IDs. The displayed programs used tool-call text referring to loop source and journal indexing, respectively. The worker had the evidence in its input, but the end-to-end criterion failed.

```lain
(network [local current approved linked]
  (if approved (if current (if linked true (if local true false)) false) false))
```

[Trial evidence](../experiments/context-attention/evidence/intake-loop.json)

## Regression checks

The published editor and runtime changes passed 27 focused tests with 195 assertions. Model I/O passed seven tests with 66 assertions. All six positive fixture controls passed and all six negative controls were rejected. A fixed-floor alert passed the original source and failed the transfer case as expected. Five of nine broader Soul tests exhausted the compiler's 30-second propagation budget on both this branch and the unchanged heuristic base at `94ed5a1`, using the same runtime and compiler. The focused result covers editor delivery, context, compaction, dependency handling and model I/O.

## Follow-up on graph-valued replies

The two failed held-out programs echoed journal tool-call headers and their vector payloads. Neither called `reply`. At the time, the chat renderer displayed the evaluated value of the last form. In the chronological model request these tool records had been encoded as assistant messages. The revised projection sends Lain's own source in the assistant role and labels journal tool records as input data. The prompt shows a live `context:input` subscription followed by a final `reply` in the user's requested format. [History projection](../src/lain_harness/conversation_journal.clj) · [Editor prompt](../experiments/editor-chat/prompts/editor-system.txt) · [Result display](../experiments/editor-chat/editor_chat_history.clj)

Four fresh editor trials started from the saved 12/16 policy. Each froze the edited network before generating two shuffled briefings with random record IDs. A briefing passes only when both the filter delivery and the displayed comma-separated answer match the three required IDs in order. The editor used the real local Qwen3.8 Flash Next model, the heuristic working tree based on 852272e, runtime e6b6891 and compiler 343f08d.

| Trial | Routing | Displayed briefings |
| --- | --- | --- |
| Prompt and journal role fix, deployed high-effort worker | 16/16 | First briefing reached the eight-minute limit. Second was never dispatched. |
| Same changes, thinking disabled | 15/16 | 0/2. One displayed a file read and one included an unrelated record. |
| File receipts and optional public-audit feedback | 16/16 | 0/2. Both generated programs contained the right IDs but enclosed several forms in an extra pair of parentheses. Both displayed a contradiction. |
| Explicit top-level reply selection and grouped-form feedback | 16/16 | 2/2. Both first-attempt replies contained precisely the three required IDs. |

The three thinking-disabled runs used temperature 0 and a 4,096-token cap. The final worker's initial submission left routing at 12/16. One correction turn identified a mismatch from the public 16-row audit. Lain saved a revised policy and the compiler verified all 16 cases. Both held-out model responses used a standalone top-level reply. No briefing received a human correction. The initial explanation of the loop displayed a contradiction, so this run demonstrates a prompted repair of the intake policy and exact answer delivery. Independent diagnosis of her agent loop remains open. [Scores and actual replies](../experiments/context-attention/evidence/reply-benchmarks.json)

Seven editor tests passed 61 assertions. They cover keeping a later wire live after an explicit reply, continuing a standalone file read, quoting a file deliberately, and recovering from accidentally grouped forms. [Editor regression](../test/lain_harness/editor_context_input_test.clj)
