# Continuations and suspension

A primitive continuation is a unary Lain network `(network [state] step)`. A composite has the same calling convention through [flow execution](../search/flow.clj). Each state has a current `:situation`, an incoming `:value` (initially `:none`) and a `:next` continuation. A handler also receives `:failure`. Read fields with `data:get`. Use the [Lain constructors](../search/continuations.lain) or a tail step to return a result.

Run [sequence](../examples/sequence.lain), [recovery](../examples/recovery.lain) and [develop](../examples/develop.lain) with `./run.sh example NAME`. The [flow suite](../tests/flow_test.clj) checks these operations, both receipt orders, invalid evidence and duplicate receipts.

| Signature | Returned step and evidence contract |
|---|---|
| `(flow:return state v)` | Succeeds with value `v` at the current situation. The value alone certifies no postcondition. |
| `(flow:id state)` | Succeeds with the incoming value and unchanged history. Use the network `flow:id` as a continuation. |
| `(flow:apply state action)` | Succeeds with the same value at the extended situation. Requires a possible action. Errors in extending propagate. |
| `(flow:check state ref)` | Observes a settled Boolean. True succeeds with the observation retained for joins. False or contradiction signals a supported failure. Pending, stale or non-Boolean checks raise an error. |
| `(flow:fail state observation)` | Sends a false or contradictory observation to the nearest handler. A fresh observation must match its cell, status, value, support and versions exactly. Unsupported failures raise an error. |
| `(flow:await state ref k)` | Waits for one external scalar for an open input. The continuation `k` receives the child's supported observation as its value. |
| `(flow:next state key value ...)` | Returns a new step with those fields replaced. For a tail call supply `:next k`. For success with a changed situation supply `:signal :ok :situation child`. Preserve the other fields. |

## Running and resuming

| Signature | Preconditions and return |
|---|---|
| `(flow:begin s k)` | Creates a running machine with one task at situation `s`. Construction does no work on the branch. |
| `(flow:step m)` | Executes one FIFO transition of a machine in its application network. One transition expands a composition or invokes one unary network, including delivery of its result. An idle machine stays unchanged. |
| `(flow:iterate m)` | Runs until no task is ready or a finite solver returns its terminal result. Also accepts the original tail-call record with `:next`. There is no implicit timeout for an infinite continuation. |
| `(flow:run s k)` | Equivalent to `(flow:iterate (flow:begin s k))`. The machine contains answers, failures, waiting tasks, join groups and step count. |
| `(flow:requests m)` | Returns currently resumable request records in suspension order. Each has a fresh ticket, a checkpoint ID and a cell ID. A parked request keeps its identity until reoffered or withdrawn. |
| `(flow:resume m receipt)` | Accepts a current request plus exactly one `:value` field. Revalidates earlier checks, publishes a fresh tell in the suspended branch and queues its continuation. Invalid inputs, altered requests and previously consumed tickets fail. |

```text
ready ──await──→ waiting(ticket, checkpoint, port, k)
  │                       │
  └── other work          └── valid receipt → extend → enqueue k
                              reused ticket → error
```

Thread the **returned** machine forward. This is exactly-once consumption within a single immutable history. Retaining an earlier machine permits an independent replay. There is no external receipt ledger or guarantee about a provider's side effects.

```scheme
(define paused (flow:run prepared develop))
(define request (data:first (flow:requests paused)))
(define done (flow:iterate (flow:resume paused (data:put request :value 0))))
```

Machines expose intermediate `:answers` even while running or suspended. General answers contain `:value`, `:situation` and any `:observations`. A suspended machine has no runnable work and at least one request. A completed machine can have both successes and rejected alternatives. A machine with only unhandled failures ends `:failed`. A finite [solver cursor](execution.md) yields tuples and uses `:done` for the final search result.

## Receiving one result

Let `K` be a continuation. [`flow:arm`](../search/receive.lain) has type `name × K → arm` and `receive` has type `vector<arm> × K → K`. The vector must be nonempty and the names distinct. An arm may itself be a compound continuation such as `both`, following SICP §2.2.4. The handler is a parameter in the sense of §1.3. It decides when to listen again, which work to preserve and which result to promote.

The [executor](../search/flow.clj) starts the arms in vector order. The first successful child hands its name, value, situation and observations to the handler under `:arrival`. The handler starts with the parent's state. It must explicitly validate and adopt any facts it needs from the child. An independently computed result may predate other commits.

During the handler, other arms are parked. A tail call to `receive` reuses a parked arm with the same name and body, including earlier partial joins and outstanding requests. A different body starts fresh, even at the same cell. Omission or leaving the handler discards that arm. Each inbox has one consumer. The host can keep an external effect running while its ticket appears in `search.flow/outstanding`. Only requests returned by `flow:requests` may receive replies.

With the definitions from the [flow tests](../tests/flow_test.clj), the following accepts either the pair or the independent result first.

```scheme
(define pair (flow:arm :pair (both await-x await-y)))
(define first-result (receive (data:vector pair (flow:arm :other await-z)) handle-one))
```

In the test, submit X, then Z. The handler waits for a check. Submitting Y now must fail. After the check, `(receive (data:vector pair) received)` must resume the original Y ticket and complete without another X. Substituting `(flow:arm :pair await-y)` must invalidate both original tickets. The [interaction strategy](goal-graphs.md#checking-as-results-arrive) applies these rules when a changed input invalidates a job but leaves a sibling useful.

## Reusing an application across inputs

The optional machine field `:templates` takes `(flow:templates (world:current) (data:vector step ...))`. The [adapter](../search/adapter.clj) lazily installs each listed unary network once at that lexical snapshot. List only steps whose lexical bindings are fixed there. The author is responsible for this condition. Leave a step that closes over a changing binding out of the list.

Each invocation still receives fresh arguments. Keep job structures and their live slots in Lain, pass the current situation and evidence through the state, and avoid freezing a result for the next input. The [session test](../tests/live_test.clj) checks two different values per owner and a fresh installation for a second owner.

Before exposing a general answer the scheduler re-observes the retained postconditions. A later tell that invalidates a successful check yields a `:stale` failure record instead of an answer. The finite solver's terminal signal is rejected if it would abandon a frame, another runnable alternative or a pending request.
