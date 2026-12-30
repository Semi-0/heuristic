# Guided choices

A model can propose a candidate at an open port. A Lain predicate determines whether it works. This optional example uses the [existing cursor](../docs/execution.md), [continuations](../docs/continuations.md), [DDB operations](../docs/ddb.md) and [Heuristic completion transport](../../../src/lain_harness/completion.clj). It installs no effects inside a hypothetical world.

From the [experiment directory](../README.md), run the local demo and tests. The offline flag handles the sandbox's network interface restriction. The choice of command determines whether the model transport runs.

```sh
WORLD_OFFLINE=1 ./guided/run.sh demo
WORLD_OFFLINE=1 ./guided/run.sh test
```

The [fleet problem](cycles.lain) asks how many bicycles and tricycles make seven vehicles and seventeen wheels. The two branches solve for their own count. Each can check its answer from the totals before seeing the other branch. Their parent combines checked results and verifies the totals again.

```scheme
(then (both bicycles tricycles) (then verify-fleet report))
```

The scripted transport returns IDs 4, 2 and 3. The second proposal fails the tricycle predicate. The bicycle result waits at the join. A new request for tricycles excludes 2 and ultimately joins 4 bicycles with 3 tricycles. The demo prints `:status :completed`, `:calls 3`, `:steps 26` and `:proposals [4 2 3]`. Here the values happen to equal their IDs. The [tests](guide_test.clj) also use IDs 0 and 1 for values 10 and 20.

## Reuse the choice

[In Lain](choices.lain), call `(guide:choose state port predicate question choices)` inside a unary continuation. Supply a fresh input reference, a Boolean verifier reference, a vector of prompt lines and a vector of distinct scalar values. The verifier must settle after the tell. The choice succeeds with true and the checked observation in its state. A supported failure that includes the port triggers `ddb:explain` and `ddb:backjump`. The branch retries at its previous prefix and retains its local rejected values. A failure independent of that port propagates to the enclosing handler. Keep this check local to the proposal. Use a separate downstream verification for joined results.

[On the host](guide.clj), `(guide/prepare)` installs the choices library on a normal search session. `(guide/example library)` opens the fleet program. For other programs use `search/open-flow` and return a `flow:begin` machine. `(guide/run cursor transport options)` drives ready work and handles the oldest request at suspension. A non-guided request returns control to its owner. Only declared prompt lines, rejected values and the remaining ID-to-value map go to the model. Include any relevant branch context in the prompt lines. The host checks a complete plain decimal reply against this menu and resumes the original ticket. It never evaluates model text as source.

```clojure
(require '[guided.guide :as guide])
(def c (guide/example (guide/prepare)))
(def first-pass (guide/run c (guide/scripted ["4" "2"]) {:max-calls 2}))
;; :call-limit with one pending request
(def second-pass (guide/run (:cursor first-pass) (guide/scripted ["3"]) {}))
(mapv :value (get-in second-pass [:cursor :machine :answers]))
;; [{:bicycles 4, :tricycles 3}]
```

Each run returns the latest cursor, status, step and call counts and proposed values. Defaults are eight calls and 200 transitions per invocation. A call or step limit preserves the cursor. A malformed, truncated or unavailable reply returns `:invalid-reply` or `:transport-error` without consuming the request. An empty remaining menu returns `:no-candidates`. None of those outcomes proves unsatisfiability. Resume from the returned cursor to preserve receipt consumption. Model calls are sequential and an earlier cursor can replay work.

## Optional live path

`./guided/run.sh live` explicitly enables provider calls. It uses the Heuristic transport defaults for the endpoint and model, with optional `GUIDE_ENDPOINT` (base URL including `/v1`), `GUIDE_MODEL` and `GUIDE_API_KEY` overrides. The transport appends `/chat/completions`. The timeout is 120 seconds per request. The transport's [trace writer](../../../src/lain_harness/model_trace.clj) saves local request and response records. Use only inputs intended for the selected provider. The control used scripted replies and made zero provider requests. See the [dated report](../../../docs/2026-12-23-guided-search.md) for what was verified.
