# Can a planner see an environment binding change?

A current environment description can answer “what is its value now?” Answering “what did I observe the first time?” also requires evidence of the earlier revision. Heuristic already has ordered chat and generated-source histories in the [print-shop seed](../environments/printshop-three-stage.lain). The [optional planner](../lib/planner-observation.lain) can also include a requested live observation in a follow-up. This experiment tests retaining two successive observations for one subscription.

## Procedure

The [Lain network](../experiments/context-history/probe.lain) asks the existing model worker to subscribe to a synthetic gauge by emitting executable Lain. The normal planner runtime admits that source. Only an admitted subscription with the expected value enables the observation messages. The [driver](../experiments/context-history/probe.clj) publishes two fresh eight-character strings as revisions 1 and 2 of the same gauge binding. Lain selects each revision and retains its observed value.

Lain assigns occurrence identities and logical times to the user task, actual assistant source, and each observation. Its existing temporal scan accumulates those messages in order. After collecting all four, Lain asks for the first and current values. Once the history readout returns, it asks the same question again with only the earlier observation omitted. Both requests go to one worker through the stateless completion transport. The snapshot request excludes the full-history answer. The observations are user-role messages labeled as runtime observations, the supported text protocol on this path.

The checks compare the exact message arrays, confirm the generated readings were absent from the bootstrap request, require a completed provider response on every call, and score each answer literally. A correct snapshot answer gives UNKNOWN for the unavailable first value. Chronological order and explicit revision labels are both available in the full-history condition. This comparison isolates the effect of retaining the earlier observation. It does not establish that sorting alone improves recall.

The probe uses the local qwen3.8-flash-next model, temperature zero, thinking disabled, and a 128-token completion limit. Heuristic is based on 791a7ff with local planner changes; the runtime checkout is based on 2773dff. The run uses the model and compiler session extensions under the resource watchdog. No simulated model responses are used.

## Development evidence

In trial 1, the real model produced the expected subscription and the compiler admitted it. The event reducer contained only the user task at timeout. The readout never reached the model. The revised network takes the first admission receipt and snapshots the subscribed binding in the child, as the existing optional planner does. Trial 2 used two separate input ports for the two revisions. All nine checks passed. The history answer was FIRST=363c95fd CURRENT=f31701c3. The matched snapshot answer was FIRST=UNKNOWN CURRENT=f31701c3. Both checks and all three requests are in /home/lain/reports/heuristic-context-history-20261125/trial-2/.

## Same-binding result

Both public session publications targeted the same gauge cell. After revision 2 the live cell read only `{:revision 2 :value "67bb6796"}`. The reducer preserved the first observed value, `17cc449c`, alongside the new one. Flash supplied `(-> "gauge" subscribe)` and the compiler admitted it. All three calls returned HTTP 200, finished with stop, and used one worker. All ten acceptance checks passed.

| Readout | Model reply | Input tokens |
| --- | --- | ---: |
| Ordered observation history | `FIRST=17cc449c CURRENT=67bb6796` | 138 |
| First observation withheld | `FIRST=UNKNOWN CURRENT=67bb6796` | 112 |

The complete history took 26 additional input tokens for this example. The raw message arrays, responses, local source admission and final binding snapshot are in /home/lain/reports/heuristic-context-history-20261125/same-binding/. This is one same-binding comparison with synthetic values, a supplied subscription format and two known revisions. It establishes model-visible feedback across a binding change. Automatic capture of arbitrary environment changes, model-selected monitoring and long-horizon recall remain open.
