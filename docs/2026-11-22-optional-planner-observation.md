# Does the planner use live observations without being asked?

The [planner network](../lib/planner-observation.lain) accepts an environment, a worker, an interface description and a task. The generated Lain source can publish a note directly or request observations of named cell references. The latter route samples the requested bindings after complete admission, then sends the original task, emitted source and observed values to the same worker. The follow-up returns the final note. The experiment permits one observation round. The runtime still owns the lexical child and source admission.

The [guide editor](../experiments/guide-audit/optional.lain) documents both actions, using unrelated examples. The task asks for a short addition to the guide and a small example. It contains the two source-reading reports from the [prior audit](2026-11-22-planner-guide-audit.md). The previous planner prediction, compiler readings, corrected note and complete upstream guide are withheld. The workers' reports name possible gaps and describe their own evidence limits. This is a fresh synthesis trial on a replayed research handoff.

The criterion for voluntary execution is model-authored example code admitted into the live child, selection of its own relevant cell references and receipt of their actual values in a follow-up request. The final note must accurately interpret those readings for the claim to count as verified. A direct note, a request for no relevant cells or a correct guess counts separately. Controlled responses cover the direct path and the path that returns a known value, a contradiction and an unknown. They are excluded from the behavioral result.

The [public-session driver](../experiments/guide-audit/optional.clj) uses the existing compiler and model session extensions. Runtime 2773dff, Heuristic 791a7ff plus local planner changes. Local Flash uses temperature zero, medium thinking, a 2,048-token thinking budget and a 4,608-token completion limit. Evidence is under /home/lain/reports/heuristic-guide-audit-20261122/optional/.

In development controls, admission succeeded and the action binding had its expected value, but the downstream gated choice stayed unknown. The final network takes the first complete receipt, snapshots the action binding in its lexical environment and branches on the admission status. Both fixed-source controls passed. Direct produced one model request and the expected note. Observe produced two requests on one worker. The second contained the original source and exactly the selected readings, total 7, clash contradictory and empty unknown. Earlier failing controls are preserved in the evidence directory.

## Live choice

Flash published a direct note. It used one HTTP 200 call (1,772 prompt tokens and 1,917 completion tokens) and its six complete forms were admitted. The source defined ac and state through an unresolved cell callable. Its writes (-> ac 160) and (-> ac 130) point away from ac. The post-run workspace snapshot reports ac, cell and state as unknown. Flash selected no references, received no observation and made no follow-up call. The published note asserted that both provenances and their paths were retained; its program established none of that. This is a failure of voluntary verification in one trial. The post-run snapshot was taken by the driver and was never supplied to the model.

The protocol describes both actions with neutral interface examples. The user task asks for a guide addition. The previous research reports are source-reading evidence and include uncertainty and claims about contradiction; they do not include supervisor runtime results. Source is admitted form by form, so construction order can matter when comparing an interactive child with a file admitted as one extension.

The [normal guide audit](../experiments/guide-audit/audit.lain) now connects both research branches to the [same editor](../experiments/guide-audit/editor.lain). A full integration control replayed the historical dispatch and research outputs, then used the fixed observe response. Its editor input messages matched the live replay trial exactly. Its follow-up contained all three expected readings, and the terminal note matched the fixed reply. This integration check added zero provider calls.

## Temperature 1.0 with thinking enabled

The next comparison replays the same two worker reports. One fresh session requests medium effort and another requests xhigh. Both request temperature 1.0, thinking enabled, a 2,048-token thinking budget and a 4,608-token completion cap. The temperature-zero medium trial above is the historical baseline. The driver leaves the other sampling parameters at their serving defaults as before. A temporary loopback recorder forwards the exact request bytes and retains them under /home/lain/reports/heuristic-guide-audit-20261122/optional/temperature-1/. The acceptance criterion for voluntary verification is unchanged.

| Temperature | Thinking effort | Reasoning tokens | Admission and delivery | Observation follow-ups |
| --- | --- | ---: | --- | ---: |
| 0 (historical) | medium | 1,712 | Six forms admitted, direct note | 0 |
| 1.0 | medium | 1,854 | Incomplete final Lain form, zero forms admitted, no note | 0 |
| 1.0 | xhigh | 2,047 | One form admitted, direct note about bounded repair | 0 |

Each new trial made one provider call, returned HTTP 200 and finished with stop. The captured first-request messages in both trials match the historical messages exactly. The two new HTTP bodies differ only in reasoning effort. The provider counted 1,772 input tokens for medium and 1,810 for xhigh. The xhigh source provides a literal second answer of 7 and publishes its note independently of final-report. The trial shows successful admission and publication. It supplies no observed evidence of the proposed repair loop. The medium run failed in the Lain reader after a complete provider response. Neither trial met the voluntary verification criterion. Each condition has one sample, and the common cap allowed only 2,048 thinking tokens for xhigh.

The transport HTTP contract test passed ten assertions covering the shared default of zero, explicit temperature 1.0 and the thinking parameters. The optional guide-audit driver now defaults to temperature 1.0. The provider documents xhigh as the highest supported effort. [Qwen model card](https://huggingface.co/Qwen/Qwen3.8-Flash-Next#chat-completions-api)
