# Execution and host entry points

The [launcher](../run.sh) adds this experiment to the pinned runtime classpath. [examples/run.clj](../examples/run.clj) selects a world-only sample, a program using the continuation library or a lexical finite question. All Lain relationships are installed before sampling. The [world tests](../tests/world_test.clj), [solver tests](../tests/search_test.clj), [cursor tests](../tests/ddb_test.clj) and [external receipt tests](../tests/flow_test.clj) are runnable Clojure examples.

## Session API

```clojure
(require '[world.primitives :as world] '[search.adapter :as search])
(def library (search/prepare))
(def text "(let-cell [a] (domain a (range 1 2)) (require (= a 1)) (solve ddb a))")
(select-keys (search/run (search/question library text)) [:status :answers])
;; {:status :completed, :answers [[1]]}
(def first-ten (nth (iterate search/step (search/cursor library text)) 10))
(select-keys (:machine first-ten) [:status :answers])
;; {:status :running, :answers [[1]]}
```

| [World host](../world/primitives.clj) | Inputs, result and failure behavior |
|---|---|
| `(world/prepare)`, `(world/prepare inputs extensions)` | Returns an unsampled session with TTMS bindings and the two World libraries. Optional inputs map lexical symbols to fresh node IDs. Extensions are opt-in bundles. |
| `(world/source session file text)`, `(world/library session path)` | Returns a new session extended at the current environment with source text or a classpath resource. Use unique source names. Invalid declarations and absent resources fail. |
| `(world/start session)` | Samples one settled session and publishes the world to the root port. Returns a new session. Starting an already sampled session fails. |
| `(world/start-in session frame)` | Returns a World at a settled lexical frame. The frame must inherit the session's root port. See [sampling a library](#sampling-a-library). |
| `(world/result session file)`, `(world/base datum)` | Reads the strongest designated output, then optionally extracts its base. Keep the original datum when support is needed. A pending result can be the runtime's nothing sentinel. |
| `(world/current session)`, `(world/checkpoint w)`, `(world/network w)`, `(world/lineage w)` | Wrap a settled session directly for host experiments, or read its session, network and history. These accessors preserve the original immutable objects. |
| `(world/tell target value)`, `(world/extend w action)`, `(world/child s action)` | Construct a scalar action, apply it to a world or extend a situation. The same [validity and publication rules](world.md) apply. |
| `(world/cell-id w target)`, `(world/observe w target)`, `(world/inspect w target)` | Resolve a name or ID, observe its value and evidence or include topology. Unknown targets fail. |
| `(world/current-evidence? network evidence)` | Checks the exact active version of every supplied source. Invalid or unusable support returns false. |
| `(world/once-content w action target)`, `(world/once-value w action target)` | Private tell with a scalar projection. Returns publication content or its strongest supported value. Invalid projections fail. |

| [Search host](../search/adapter.clj) | Inputs, result and failure behavior |
|---|---|
| `(search/prepare)`, `(search/prepare inputs)` | Unsampled library with World, continuations and DDB. The optional input map has the same contract as above. |
| `(search/expand text)`, `(search/question library text)` | Validate a [finite lexical question](ddb.md). Return its expanded source or a session containing it. Malformed declarations fail. |
| `(search/run question)` | Sample the prepared question and return the final status, tuples, compact knowledge and counters. No live branch handles are returned by the solver. |
| `(search/cursor library text)` | Returns an unstarted enumeration cursor for a finite question with available domains. The first ten transitions of the example above expose the first tuple before exhaustion. |
| `(search/open-flow library source)` | Accepts source text or [ordered modules](#linking-lain-modules). Samples a Lain program returning a flow machine, such as a call to `flow:begin` or `flow:run`. A missing machine fails. The cursor retains its application network and machine. |
| `(search/prepare-query cursor entry)` | Returns a function from input fields to a pure result. Each declared stage runs at most once per invocation. [Prepared folds](combinators.md#prepared-folds) reuse a declared unary reducer over a finite vector. Current inputs and results stay local to that invocation. |
| `(search/step cursor)` | Returns a cursor after one transition, preserving the previous cursor. Inspect `:machine` for current answers, pending work or a finite solver's `:done`. Idle machines remain unchanged. |
| `(search/requests cursor)`, `(search/resume cursor receipt)` | Read ordered requests or queue one checked receipt on a new cursor. [Receipt rules](continuations.md) apply. Call step to run the queued continuation. |

For a real host boundary, the [two-request test](../tests/flow_test.clj) supplies the reply outside the Lain source. Feed each request back with a scalar value, for example `(search/resume cursor (assoc (first (search/requests cursor)) :value 1))`. The caller owns the current cursor and can drop old copies.

## Sampling a library

For a library that needs to be visible inside later forks, use [program/install](../world/program.clj). Each file can refer to its predecessors. The optional file name identifies the source in `session/source-files`. Keep the returned session and frame together.

```clojure
(require '[propagators.compiler-2.session :as session]
         '[world.primitives :as world] '[world.program :as program])
(let [s (world/prepare)
      [a parent] (program/install s (session/environment s) "math.lain"
                   "(define triple (network [x] (* 3 x)))")
      [b frame] (program/install a parent "problem.lain"
                  "(define root (world:current)) (define input 4)")
      live (world/start-in b frame)
      root (:value (world/observe live "root"))]
  (world/evaluate root "(triple input)"))  ;; 12
```

The captured root sees both files, including declarations made after the `world:current` consumer was installed. That consumer is pending in the captured root. The returned World includes its publication. Sample the untouched pair again for another independent root. [Tests](../tests/world_test.clj) check late inputs, inherited evidence, source names, root isolation and rejection of a shadowed root port.

## Linking Lain modules

For a trusted policy with many declarations, pass a vector of `[label source]` pairs to [open-flow](../search/adapter.clj). Each file has a small private lexical scope. Top-level definitions have one cell each. Other modules use aliases to those cells. The compiler resolves closures and local shadowing. Nothing copies a compound object's current field values into its callers.

```clojure
(require '[search.adapter :as search])
(def policy
  [["choice" "(define choose (network [s] (data:record :done (score (data:get s :x)))))"]
   ["rating" "(define score (network [x] (+ x 1)))"]
   ["entry" "(flow:machine (data:record :next choose))"]])
(def choose (search/prepare-query (search/open-flow (search/prepare) policy) :next))
(assert (= [4 8] (mapv choose [{:x 3} {:x 7}])))
```

Supply distinct top-level definitions followed by the result expression. The [linker](../world/program.clj) uses the existing World source reader. It accepts up to 32,768 characters per module and takes its dependencies from the parent session. The [arithmetic test](../tests/flow_test.clj) uses the same verifier and DDB recovery rule with two proposers. The [live slot test](../tests/live_test.clj) reads one slot in two forks while a sibling slot remains open.

For lower-level use, `(world.program/link base id modules)` returns the unstarted OpenSession and result file name. Keep the parent and original modules for a new run. When the parent includes the live port extension, call `(world.program/link (session/rerun base (random-uuid)) id modules)`. Directly rerunning a linked snapshot can try to install child frames before the extension has created their parent. Ordinary single-source sessions and the editor adapter keep their original lifecycle.

## Running DDB in an open session

The public compiler API is `propagators.compiler-2.session/OpenSession`. Pass a prepared compiler session to [`search.live/install`](../search/live.clj), load a program, then call `live/open!`. The returned host owns the running session. Read the current snapshot with `host/current-session` and inspect the saved Lain declarations with `session/source-files`. To observe the same search, attach to that host. Use `session/rerun` only for a fresh run of the saved declarations.

The [optional editor](#optional-editor) can discover the host in the same JVM. A [conversation worker](#optional-model-worker) uses the separate Lain `session:open` network to connect a request to a model. Neither is required to run [DDB](ddb.md).

The [private SWE interpreter](../observatory/swe/README.md#interpreter-lifetime-and-timing) keeps the compiled declarations from before the first `world/start`. Each sequential search calls `live/open!` on those untouched declarations and closes its own host. Never supply the current snapshot of a previous search as the starting point for an independent proof. The internal compiler session and run IDs can repeat in this private path. For a new visible run in an editor, use `session/rerun`. The [isolation tests](../tests/live_test.clj) check rejection of stale replies after backjump, completion and cancellation.

[search:connect](../search/session.lain) takes a machine produced by `flow:begin` or `flow:machine` and returns a Lain `struct` with live slots. Read status, waiting count or steps through `slot`. Each application owns separate state and receipt cells. A late subscriber can follow one slot without waiting for all the others. The [two-search test](../tests/live_test.clj) connects a new waiting-count reader after suspension and checks that it sees the next update.

Run these checks in `experiments/world-search`. The [Observatory launcher](../observatory/run.sh) supplies both this experiment and the workspace's `src` on the compiler classpath. Neither command starts an HTTP server or contacts a provider.

```sh
./observatory/run.sh test-sessions
./observatory/run.sh test-editor
```

Start `./observatory/run.sh repl` and load the [number problem](../examples/session-goal.lain). The number must satisfy `x + 8 = 50`.

```clojure
(require '[observatory.controller :as controller]
         '[propagators.compiler-2.session :as session]
         '[propagators.compiler-2.session.host :as host]
         '[search.flow :as flow]
         '[search.live :as live]
         '[world.primitives :as world])

(def owner (-> (controller/compiler)
               live/install
               (world/library "examples/session-goal.lain")
               live/open!))
(assert (satisfies? session/OpenSession (host/current-session owner)))
(keys (session/source-files (host/current-session owner)))
(defn propose! [x]
  (let [run 'example:solve
        request (first (flow/requests (:machine (live/state owner run))))]
    (live/submit! owner run (assoc request :value x))
    (host/interface-values owner)))
(propose! 41)  ;; The failed equality sends the search back to the open port.
(propose! 42)  ;; The Lain verifier establishes the goal.
```

[live/open!](../search/live.clj) returns the existing compiler host boundary. The owner samples the World once and commits inputs in order. `session:feedback` checks the version. Each receipt carries a ticket, checkpoint, cell and scalar observation. Receipts for other searches, earlier runs or consumed tickets fail. Independently issued tickets can arrive in either order. The [bridge](../observatory/swe/bridge.clj) keeps the owner per active solve and closes it on cancellation or completion. It still uses immutable templates for scheduling queries.

### Constructing a runner in Lain

Let `K` denote any ordinary [continuation](../search/continuations.lain), including a compound such as `(both left right)`. The [runner constructor](../search/runner.lain) returns another `K`. A caller can use it in `then`, `recover`, `race`, a budget or another runner. Like the parameterized split in SICP §2.2.4, the constructor keeps the recursive connection fixed while the caller supplies the rule for composing one step.

| Constructor | Inputs | When control returns |
| --- | --- | --- |
| `runner:make` | `choose(State, K) → K` | The chosen continuation finishes without scheduling the supplied return edge. |
| `runner:while` | `more?(State) → Boolean`, turn `K` | The guard is false. The caller receives the latest value, including the original value on zero iterations. |
| `runner:listen` | `select(State) → [Arm]`, handler `K`, finish `K` | The selector returns no arms and the finish continuation completes. The caller supplies the verifier. |

For example, the old recursive input sampler named its own next step explicitly. These two forms express the same guarded loop. The short form also accepts a compound turn.

```clojure
(define explicit
  (runner:make
    (network [s again]
      (if (more? s) (then turn again) flow:id))))
(define repeated (runner:while more? turn))
```

In the first form, `again` is a continuation value. `then` schedules it after the turn succeeds. The selector can also return a different strategy or a verifier. An unconditional return of `again` without doing work spins until a step budget stops it. Wrap the entire runner in `with-budget` so successive turns share the allowance.

For several agents, the handler sees the named result under `:arrival`. The construction `(receive arms (then handle again))` leaves the peer inbox available when the selector runs again. Placing the return edge outside `receive` would discard those peers. Reusing the same named arm preserves its outstanding request. Removing an arm withdraws its continuation. A replacement gets a fresh ticket. The handler decides which evidence to import. The [example](../examples/session-runner.lain) extends the current Situation with one answering port and rechecks it, preserving facts from earlier replies.

Use the aliases from the OpenSession example above. The compiler snapshots imported files before use, so include the two opt-in modules in dependency order. This example uses local numeric receipts and no model.

```clojure
(def team (-> (controller/compiler)
              live/install
              (world/library "search/receive.lain")
              (world/library "search/runner.lain")
              (world/library "examples/session-runner.lain")
              live/open!))
(try
  (let [pending #(flow/requests (:machine (live/state team 'stream)))
        send! #(live/submit! team 'stream (assoc %1 :value %2))
        [left right] (pending)]
    (send! left 0)
    (let [[sibling repair] (pending)]
      (assert (= right sibling))
      (send! right 7)
      (assert (= [repair] (pending)))
      (assert (= :completed (get-in (send! repair 5) [:machine :status])))))
  (finally (host/close! team)))
```

The [OpenSession tests](../tests/live_test.clj) check both arrival orders, peer and repair ticket identity, rejected stale replies, budget exhaustion and cancellation after verification. They also compare two and forty iterations for bounded continuation depth. This API is independent of the Flash driver's model transport and chat loop.

### Attaching to a running team

The [standalone engine](../observatory/engine.clj) already opens a compiler session for the validated graph. A trusted application in the same JVM can supply `:attach-session!` to `observatory.engine/execute`. The callback receives the live host after its first step and before any implementation is dispatched. The current immutable session satisfies `propagators.compiler-2.session/OpenSession`. Its `source-files` and `rerun` operations are separate from the host's ordered input and observation operations.

```clojure
(require '[observatory.engine :as engine]
         '[observatory.isolate :as isolate]
         '[observatory.tasks :as tasks])

(def seen (atom nil))
(defn follow-team! [owner]
  (host/observe! owner :team-reader
    (fn [s] (reset! seen (session/session-identity s)))))

(let [worker (isolate/open!)]
  (try
    (select-keys
      (engine/execute (assoc (controller/prepare) :worker worker :task tasks/assembly
                             :attach-session! follow-team!))
      [:status :metrics])
    (finally (isolate/close! worker))))
```

Return an unsubscribe function or nil. The engine calls the function before closing its owner on success or failure. A failed view attachment or release increments `:observer-errors`. Interrupts still propagate. Keep callbacks short and read-only. In-process code receiving the owner is trusted and has access to its full authority. An isolated agent only receives its ordinary task request. No owner, callback or editor service enters the journal. Schema 1 replay has no connected owner.

### Optional editor

In the same JVM, the editor service already has an owner catalog. Use the service's `:editors` and `:detached` registries. The following works before, between or after the two proposals, while the owner is open.

```clojure
(require '[graph.lain-editor.runtime.session :as editor])
(let [{:keys [editors detached]} service
      source (get (session/source-files (host/current-session owner))
                  "examples/session-goal.lain")]
  (locking editors
    (let [entry (editor/register-compiler-session! detached owner source)]
      (editor/reopen! editors detached (assoc entry :pane "number")))))
```

Register once. Use `reopen-session` with the returned session ID for later views. `conversation-status` with that ID and generation reads the three exported scalars. An external view may detach. It cannot replace the program, submit a verdict or stop the owner. The [editor test](../tests/session_editor_test.clj) exercises the command handler. The editor's own `open-session` command creates a new editor-owned program, so it cannot attach to a running proof.

For an [executing team](../tests/session_editor_test.clj), use this registration inside `:attach-session!` and read `"graph.lain"` from the current session. The test declares an interaction over `:ports ["interpret"]` so all of the interpreter's inputs participate. It removes the view during a backjump, reconnects to the same runtime after a downstream check, then reads the completed status before the driver closes the owner. In a shared editor service, release only the panes and discovery entries created for this session.

For teardown, release views and discovery entries owned by the integration, then call `(host/close! owner)`. To start over, save the compiler snapshot before closing and call `(live/open! (session/rerun snapshot (random-uuid)))`. This preserves the session ID and declarations. The new run has fresh tickets and starts at the initial goal. For a separate concurrent owner, prepare a fresh compiler.

The [rerun test](../tests/live_test.clj) takes a snapshot during a public check, with a second implementation still pending. The new run rejects the old consumed, active and parked tickets. Use `(host/current-session owner)` to read the current snapshot while the owner is alive. Use `(session/source-files snapshot)` to inspect its declarations. To keep following work in progress, attach to the same owner. Rerunning starts that program from the beginning and cannot recover an external request.

### Optional model worker

The [worker example](../examples/session-worker.lain) uses [session:open](../../../lib/conversation-session.lain) with a lexical seed, a request packet and a model. The [offline check](../tests/session_worker_test.clj) uses a separate headless owner with a scripted transport. The worker's response compiler evaluates trusted fixture source. Only its scalar result enters the number problem's input port. The two compiler environments share a JVM. Agent-authored strategies still require the [isolated child](../observatory/isolate.clj).

## Execution boundaries

A transition either expands a combinator or calls a unary network through compiler-2's application installer. During `flow:iterate`, each reachable unary application has a local settled template with an empty argument cell. Each call supplies a fresh input to that immutable template. A separate external step rebuilds its template. No mutable plan cache is stored in a child situation. The scheduler processes one task at a time and appends work in FIFO order.

The public Lain surface is the World and situation API, the [step constructors](continuations.md), [combinators](combinators.md), [goal operations](goal-graphs.md) and [solver and proof library](ddb.md). Internal bindings such as `proof:coverage`, `goal:open`, `flow:machine` and the solver's tail steps serve those networks. The `data:*` helpers in the [adapter](../search/adapter.clj) and [world extension](../world/primitives.clj) manipulate ordinary immutable data. In examples `data:record` takes key/value pairs, `data:vector` takes its elements, `data:get` returns a field or `:none`, and `data:put` returns an updated record. Use explicit cell references when passing an unresolved port through these operations.
