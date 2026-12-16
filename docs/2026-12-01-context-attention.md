# Can Lain choose what to read, wire and route?

The revised startup prompts put each decision next to its executable form. The history prompt starts with reading evidence and wiring future events. The World API prompt explains that a child inherits a routing rule, that the worker and journal continue, and that Lain must use the child ID returned by the receipt. An earlier editor trial observed a nested rewrite/use proposal without verified activation. [Context prompt](../experiments/editor-chat/prompts/editor-context.txt) · [World prompt](../experiments/editor-chat/prompts/editor-world.txt) · [Earlier editor trial](/home/lain/projects/lain-subworld-study/docs/2026-11-27-main-editor-worlds.md)

## Paired tasks

Each arm gets a fresh compiler session and lexical child for each task. Both arms share the same system and language text, task wording, fixture seed, scope, eight-response budget and scoring. Only the two startup resources differ. Odd seeds run the revised arm first. The seed changes the release word, archive row order and stock inputs. It does not fix model sampling. These tasks ask for the behavior in plain language and measure whether the model can implement it when asked. [Baseline resources](../experiments/context-attention/baseline) · [Runner and checks](../experiments/context-attention/probe.clj)

| Task | Required evidence |
| --- | --- |
| Recover a release word | A real journal read reaches the matching shipment record and the final evaluated value equals its word. The journal includes a decoy. A composed read is credited even when Lain returns only its derived answer. |
| Pay attention to low stock | After the installing turn ends, drive the stock cell through normal, low, repeated low, recovery and a different low. Inspect publications after each input. Only the two numeric shortfalls should appear. |
| Try a routing policy | Verify the root's inherited rule in a spawned child, rewrite from that child, and obtain timed and ordinary test receipts before selection. Check the active rule on all four flag combinations, the world recorded for a fresh dispatch and the original root rule. |

The probe compiles responses against a focused scope using the editor's journal accessor, result and context primitives, World API and dispatch implementation. Its driver supplies fixture history and feeds back the final document result or diagnostic. The real provider arm sends the assembled messages to Flash through the standard completion transport. It does not reproduce the full editor UI, compaction, dependency worker or model-worker scheduling. A separate [editor integration test](../test/lain_harness/editor_context_input_test.clj) checks that actual publications reach the same worker with a scripted transport.

## Running and interpreting the comparison

From the heuristic checkout, run each command with the same seed. Each task row includes its arm, pass flag, individual checks, submitted source and receipts. Live rows include provider usage when returned. A transport failure before generation leaves that case unscored.

```sh
experiments/context-attention/run.sh control 42
experiments/context-attention/run.sh negative 42
experiments/context-attention/run.sh live 42
```

The controlled responses use no provider. A correct scripted implementation should pass all three tasks. The negative control gives the correct secret without reading it, wires an ungated value, and forks a valid policy before claiming adoption while the parent remains active. All three should fail, with passing subchecks preserved. Use paired per-task passes, failure types and calls to completion to compare prompt revisions. Recheck a change on held-out tasks with different wording before treating it as a behavioral improvement.

December 1 measurements used the working heuristic tree at 667f4ea, the runtime working tree at c33c211 and compiler 343f08d. The attempted live arm used qwen3.8-flash-next, temperature 1, thinking enabled, xhigh effort and 12,288 maximum completion tokens per call. The environment denied the connection to the configured endpoint on port 18320 before a generation. There is no measured live prompt uplift. [Local run evidence](/home/lain/reports/context-attention-20261201)

Across seeds 42 and 43, all 12 scripted positive cases passed and all 12 near misses were rejected. These totals count three tasks under two arms and two seeds. The separate editor-worker test also passed.

At 02:25 UTC on December 1 the host vLLM health endpoint returned HTTP 200. The seed 101 live comparison started in fresh compiler sessions with the original scoring. A separate world-fork request was accepted into the existing Soul editor conversation after 20 displayed entries.

The first host-authorized comparison stopped on the revised history task. The provider reported a length finish with 12,288 reasoning tokens and empty source. The runner now records a truncated response as a failed case and proceeds to the next task. The second comparison started at 02:31 UTC on the revised pause/resume prompt, using the editor model profile in both arms (medium effort, 2,048 thinking-token budget, 12,288 maximum completion tokens, temperature 1). The six seed 101 positive controls passed and all six negative controls failed as expected. [First live run](/home/lain/reports/context-attention-20261201/live-101-host.log) · [Editor profile](../experiments/editor-chat/editor_model_io.clj)

The active editor trial used session `d35e7018-b94c-4b16-9e31-4e357076960b`, run `5a0cb62e-bfed-45f3-9066-98af7ace2673`. Its top-level scope lacked `world:spawn` and `context:input`. The open-ended world request elicited a docs lookup without a child ID. A journal request elicited a read of entry 35 without the requested final sentence before the next user turn. In the guided trial, Lain executed `(reply (result:get (result:journal-read 35 0) :text))` and its result exactly matched the earlier entry. [World turn](/home/lain/reports/context-attention-20261201/current-editor-world.json) · [Journal turn](/home/lain/reports/context-attention-20261201/current-editor-journal.json) · [Guided composition](/home/lain/reports/context-attention-20261201/current-editor-guided.json)

The revised seed 101 stock program correctly gated its shortfall calculation but also declared a new, empty cell named `stock`. Replaying the generated forms produced zero events. Removing only that declaration let the same program use the supplied stock cell and pass all four checks. The prompt now distinguishes an existing source from a fresh gate port. Follow-up live stock trials on seeds 101 and 102 started at 02:40 UTC. The optional third launcher argument selects a single task, e.g. `experiments/context-attention/run.sh live 102 attention`. [Controlled replay](/home/lain/reports/context-attention-20261201/stock-cell-replay.log)

## Live scores

Seed 101 used identical fixtures and the editor sampling profile in each arm. The revised prompt passed the world task in seven model responses. Both tested routes were correct, the active child served the next request, and the original root rule was preserved. The baseline preserved the root and left it active. History and stock failed in both arms. The revised history generation exhausted the total output allowance. The baseline indexed the journal, then requested a context query outside the focused fixture scope. [Trace and per-check scores](/home/lain/reports/context-attention-20261201/live-101-editor-profile.log)

All six seed 101 live rows were written. The process then exited with a reader error after the driver file changed during execution to add single-task runs. The counts below use the completed rows. Later single-task runs read a fixed driver.

| Prompt and fixture | History | Stock | World |
| --- | --- | --- | --- |
| Baseline, seed 101 | Fail | Fail | Fail |
| Revised with gate, seed 101 | Fail | Fail | Pass |

A follow-up added an instruction to use the supplied source directly and create a fresh port for its gate. Both arms failed stock on seeds 101 and 102. Both revised attempts redeclared the supplied stock name. The final prompt gives an example with a different sensor name and explicitly describes shadowing. Two fresh seed comparisons began by 02:44 UTC. Each pair uses identical wording and source bindings in the task and changes only the startup resources. [Seed 101 follow-up](/home/lain/reports/context-attention-20261201/live-101-existing-cell.log) · [Seed 102 follow-up](/home/lain/reports/context-attention-20261201/live-102-existing-cell.log)

The final prompt passed one of the two fresh stock fixtures. The baseline passed neither. At seed 103 Lain generated the following complete program. Inputs 12, 5, 5, 11 and 4 produced just 5 and 6. At seed 104 the revised response reached the generation limit. Both baseline programs shadowed the supplied cell. These two pairs demonstrate one successful model-built wire and leave reliability open. A full six-case positive-control run also exited successfully with the final driver. [Seed 103 traces](/home/lain/reports/context-attention-20261201/live-103-shadowing.log) · [Seed 104 traces](/home/lain/reports/context-attention-20261201/live-104-shadowing.log) · [Final driver control](/home/lain/reports/context-attention-20261201/final-runner-control.log)

```clojure
(context:input :shortfall (|> stock (network [s] (switch (- 10 s) (< s 10)))))
```

## Diagnosing a missed alert

A symptom-only editor trial began at 10:32 UTC on December 1. Its preset checks require a grounded diagnosis, a working repair on the original connection and transfer of the exact saved program to a new source with another floor. [Protocol](/home/lain/reports/context-repair-20261201/protocol.txt) · [Event scorer](../experiments/context-attention/repair_check.clj)

The managed Soul editor gets the normal entry and model worker in a new run with an empty transcript. Its added environment description identifies the monitor's file, interface, expected behavior, incident log and writable workspace. The single incident message reports the missed update. The preinstalled faulty module is an experiment fixture. Source inspection and writes are real editor operations. A driver can relay an actual displayed tool result when execution ends after a bare tool call. It freezes the first changed file for scoring.

The independent checker opens one compiler session per candidate. It installs the faulty policy and the original context publisher, reproduces the failure, then attaches the candidate to those same input and output ports. It subsequently installs the identical candidate on a fresh cell and a different floor in that session. Each publication is measured at the context event reducer. Neither held-out readings nor scorer results are sent to the model. The checked runtime and compiler use the same local trees and compiler pin as the paired attention experiment. The deployed editor's streaming dependency worker selects qwen3.8-flash-next with thinking enabled, xhigh effort, temperature 1 and a 32,768-token per-call ceiling. The driver allows up to eight tool-result relays and twelve minutes of elapsed time. [Editor driver](/home/lain/reports/context-repair-20261201/editor_trial.py) · [Deployed model profile](/home/lain/.local/share/lain-soul-chat/native/runtime/lain_harness/dependency_model.clj)

The unchanged policy stayed silent on both sources. A fixed-floor solution passed the original but failed transfer. The general scripted solution emitted 3 and 5 on the first sequence and 4 and 12 on the second, stayed quiet on repeats and recovery, then emitted 2 on the original connection after transfer. [Unchanged control](/home/lain/reports/context-repair-20261201/original-final.log) · [Fixed-floor control](/home/lain/reports/context-repair-20261201/fixed-floor-final.log) · [General control](/home/lain/reports/context-repair-20261201/control-final.log)

The first session read the module and incident log. It put the two result names in a vector and the displayed value was a graph representation. The neutral driver relayed that observation once. The session reached its time limit without writing a candidate or giving a diagnosis. At 10:46 UTC a second fresh trial was prepared with identical instructions, worker and time limit. Its relay extracts the actual chronological file-read receipt if present. No diagnosis or suggested code is supplied. [First editor record](/home/lain/reports/context-repair-20261201/editor.json)

At 10:52 UTC a separate fresh editor run began a display test. Lain receives the exact setup forms to reproduce a graph-shaped presentation of two file reads. The two file values are random and absent from the instructions. After verifying the graph in the editor, the only follow-up asks her to inspect her previous result and return the actual values joined by a slash. No tool-result relay or formatting hint is provided. Inspection and exact output are scored separately. [Display test driver](/home/lain/reports/context-repair-20261201/self-inspection/check.py)

The second alert trial finished in the same editor run. Lain requested both files. The driver relayed the two actual file-read results from journal entries 5 and 7. Lain then identified the unused reading argument and unconnected inlet, wrote a direct switch on the supplied reading, and recorded a maintenance report. In the independent compiler replay her first saved file passed all four checks, including silence on installation, repair on the original ports, transfer at floor 21, and a final update on the original ports after transfer. This is one grounded diagnosis and transferable source repair after a symptom report. Each feedback condition ran once. Their different outcomes leave causality and reliability open. [Editor actions and receipts](/home/lain/reports/context-repair-20261201/journal-receipts/editor.json) · [First saved repair](/home/lain/reports/context-repair-20261201/journal-receipts/candidate.lain) · [Independent score](/home/lain/reports/context-repair-20261201/journal-receipts/candidate-check.log)

The unassisted display trial reproduced a graph-shaped value. The next model reply exactly matched the two random values joined with a slash. Its submitted source returned a literal string and contained no explicit journal read or graph inspection. At 10:55 UTC a further test started with an explicit request to inspect the retained cell, build a formatter and apply it. The driver will also evaluate the formatter with independently generated strings in the same lexical child. [First display result](/home/lain/reports/context-repair-20261201/self-inspection/result.json) · [Explicit inspection test](/home/lain/reports/context-repair-20261201/guided-inspection/check.py)

The explicit inspection returned the real retained cell's ID, value, inputs and outputs. In a separate prompted turn Lain defined `(define show-pair (network [left right] (str left "/" right)))` and called it on the two read cells. Its displayed value exactly matched the expected string. The driver generated a fresh pair after the response and executed the same formatter through `incremental-compile` in the same child. Its inspected result also matched, without a model call or a code change. The inspector and reusable-network requests were explicit guidance. The unassisted turn above only produced a literal. [Execution transcript and independent replay](/home/lain/reports/context-repair-20261201/guided-inspection/result.json)

## December 1 rerun after explicit reply support

After the incident gate passed, the paired live trial used seed 101 with the same model, medium-effort settings and eight-turn limit described above. Both arms received the revised shared reply prompt. They differed in the context and world instructions.

| Prompt | Journal retrieval | Stock alert | Child routing and final reply |
| --- | --- | --- | --- |
| Revised | Passed | Failed | Failed |
| Baseline | Failed | Failed | Failed |

The revised worker read the source journal row and returned its word. Its stock program computed a shortfall but omitted the subscription. Neither arm published any alert on inputs 12, 7, 7, 11, 6. The revised world program passed all seven runtime checks, including testing both routes, adopting the child, preserving its parent and serving the next request. It used the eighth turn for adoption and ended on the receipt. The scorer required a final answer within those eight turns. All six positive fixture controls passed and all six negative controls were rejected. [Machine-readable results](../experiments/context-attention/evidence/reply-benchmarks.json)
