# Lain Observatory

An [open search session](../docs/execution.md#running-ddb-in-an-open-session) can run headlessly with live Lain ports. The Lain Editor can observe the same owner. The standalone Observatory reads the trace independently.

The optional [`:attach-session!` callback](../docs/execution.md#attaching-to-a-running-team) lets a trusted in-process observer register with the actual team session and release its view on exit. Normal execution starts without a view.

[Watch an interaction fail](/home/lain/reports/lain-observatory/arrival-2026-12-24/graph.html#event-46), [see which jobs survive](/home/lain/reports/lain-observatory/arrival-2026-12-24/graph.html#event-71) or [watch an independent check pass during repair](/home/lain/reports/lain-observatory/arrival-2026-12-24/graph.html#event-87). Run `./observatory/run.sh demo assembly` for the same scripted problem. The [test](test.clj) controls reply order to demonstrate overlap. The demo lets workers return freely.

[Competing authors](#racing-implementations) can try different implementations of one goal concurrently. [Inspect the three-way race](/home/lain/reports/lain-observatory/competition-2026-12-24/graph.html#event-62) in the private scripted replay.

The [SWE goal search pilot](swe/README.md) connects the isolated planner, continuation controller, offline repository agents and official SWE grader. It has a separate [live graph view](http://127.0.0.1:8743/#goal).

The observatory runs the [World and search libraries](../README.md) with an optional agent and tracing layer. An architect writes a Lain goal graph. Workers write Lain implementations, including helper networks and recursion. A trusted controller checks each candidate in a child world, joins compatible work and runs the integrated program on fresh inputs. The website follows these decisions and plays back recorded runs.

## Try it locally

Run in `experiments/world-search` on Linux with Clojure CLI, Java 21, Python 3, Bubblewrap, libseccomp and working unprivileged user namespaces. The [launcher](run.sh) uses the sibling compiler-2 checkout pinned in the [report](../../../docs/2026-12-24-observatory.md). `LAIN_RUNTIME` overrides its path. `OBS_DIR` selects an output directory, by default `~/reports/lain-observatory`.

```bash
./observatory/run.sh demo
./observatory/run.sh test
node observatory/browser-test.cjs
./observatory/run.sh bench 3
```

1. Open `demo.html` from the output directory directly in a browser. It contains four recorded runs, CSS and JavaScript. No server, credentials or model are needed. Select **Architect** to see the authored [decomposition](fixtures/architect.lain). Select **Acceptance → Source** to inspect the trusted Lain orchestration built from it.
2. Select **Arithmetic** and switch between v1 and v2. Subtraction changed from `(- b a)` to `(- a b)`. The first failing check returned −5 for `8 − 3`. **Evidence** shows the current TTMS premise for that attempt. **Inspect network** opens the semantic capture for the first test. **Inner scope** opens a captured closure when available. Drag to pan, use the zoom buttons or Ctrl + wheel, and use Fit to reset.
3. Choose **Agents** to see overlapping requests in event order, **Worlds** for checkpoint histories and **Recovery** for the failure, restored parent and retained siblings. Use **Timeline**, the colored event marks, the slider or arrow keys to step through the run. Play advances one event every 350 ms. The timestamps show the original elapsed times. Save the selected run as JSON Lines with the download button.
4. Switch runs to check the fleet totals, recursive factorial, and a revision of a domain-ordering policy. The [controlled programs](tasks.clj) are deterministic. The policy test evaluates a selector on examples. It does not install a new policy in the running solver or estimate speedup.

The [Firefox check](browser-test.cjs) uses the sibling editor's Playwright installation, or `PLAYWRIGHT_PATH`. It takes an optional path to `demo.html`.

## Observation and replay

Schema 4 applies to new standalone tasks with public interactions (`:relations`). It records which requests remain outstanding during a check and which the continuation withdraws. Replay compares these decisions and the jobs still awaiting their first result. Other new tasks use schema 3. Older schema 3 journals with interactions retain the original behavior of waiting for local completion before checking interactions.

Open `watch.html` alongside `current.html` in the output directory during `demo`, `replay` or `live`. Keep the two files together. The local feed refreshes the latest snapshot inside a sandboxed frame every 700 ms. A replay seek freezes following. **Follow live** rejoins the newest run. Use separate output directories for concurrent supervisors. The benchmark skips these snapshot writes.

For machines with loopback networking, run `./observatory/run.sh serve` in another terminal. Open `http://127.0.0.1:8742/`. An optional port follows `serve`. The read-only [HTTP service](site.clj) serves `GET /` and a reconnectable `GET /events` stream. It watches the most recent 24 journals, sending complete snapshots on change. `./observatory/run.sh export` writes `index.html` from the same directory without opening sockets. A path argument selects another export file.

```bash
# Choose the newest recorded team run of the interpreter.
runs=("${OBS_DIR:-$HOME/reports/lain-observatory}"/*-expression-team.jsonl)
./observatory/run.sh replay "${runs[-1]}"
```

The replay command reruns a complete accepted journal through the isolated compiler, controller and verifier using recorded replies keyed by job and revision. Schema 3 preserves the queue observed at each admission, including unavailable authors. Already observed replies must remain in order until consumed or retired. Replay checks that every recorded reply has an outstanding request. It recomputes Lain decisions, operations, source, graph, attempts, checks, support, recovery, promotion and retirement. Schema 2 retains its original dispatch policy and reply order. Schema 1 retains its old batch schedule. Fresh UUIDs, scene layout, timers and resource counters may vary. Browser playback only reads the event stream. Neither mode restores a process, model request or suspended cursor.

In the timeline, purple marks show dispatch decisions. Select a mark to see free slots, selected jobs, requests still in flight, jobs awaiting dependencies and verified jobs. **Agents** separates worker time from time waiting to consume a completed reply. **Acceptance → Source** includes the generated wiring, [team goal](team-goal.lain) and [dispatch rule](team.lain). Append `#event-39` to an offline replay to open the 39th event.

## Racing implementations

The [planner](strategies.lain) can write a custom network to construct jobs. To race two or more authors, [compose jobs](../docs/combinators.md#competing-authors-for-one-goal) with the same ordered needs and outputs. A downstream job depends on the competition's name. Give each author a different brief and a unique name. Set priorities on the leaves. The standalone validator accepts up to 12 authors in total. The SWE protocols keep their own plan contract.

```scheme
(define decoder
  (network [role tactic]
    (job role (data:vector) (data:vector "number") tactic)))
(define digits
  (compete "digits" (decoder "offset" "Subtract the ASCII offset.")
                    (decoder "table" "Use a table.")))
```

In the [three-author example](fixtures/compete.lain), the [admission network](admission.lain) defers a repair while another author has a queued answer for that goal. The open slot can go to an unrelated job. On resumption an author sees the remaining request, token and time allowances and the latest failed checks from its peers. Exact duplicate failed implementations with the same goal and prerequisite sources share a verifier result. Each still needs a current receipt in its own situation.

A [competition](competition.lain) settles with the first verified implementation. The [owner](engine.clj) withdraws external requests whose Lain tickets closed. This does not guarantee a remote provider stops computing. Only the winner supplies source to later jobs. A failed integrated check still stops the search. Earlier local checks do not prove the integrated program is correct.

The graph uses dashed edges for alternatives and highlights the selected path. In the inspector select any author to see its implementation and TTMS support. **Agents** shows queued replies, deferrals and requests retired after promotion. A backjump restores a choice point even if no repair request is subsequently needed. The [Firefox check](competition-test.cjs) accepts the HTML export from the [scripted case](test.clj) alongside its local file feed.

## Opt-in model run

```bash
./observatory/run.sh live expression
```

`live` is the only CLI mode that invokes the [existing completion transport](../../../src/lain_harness/completion.clj). It defaults to `qwen3.8-flash-next` at `http://127.0.0.1:18320/v1`. Set `GUIDE_ENDPOINT`, `GUIDE_MODEL` or `GUIDE_API_KEY` to override it. The model receives the problem and assigned contracts, prerequisite source, and its own failed source and diagnostic on correction. No tools are offered. Thinking is enabled at xhigh effort, temperature 1.0, maximum 12,288 completion tokens and a 120-second request timeout. The harness keeps its own private [model logs](../../../src/lain_harness/model_trace.clj). The public journal contains authored code, tests, timings, reported token totals and compact scene data. Treat that output as project data when sharing.

The [owner](engine.clj) admits up to three revisions per role, 24 requests including planning and corrections, a reported usage threshold of 160,000 tokens, and a 10-minute elapsed budget checked at request boundaries. In-flight calls can consume budget before the next check. Missing token reports contribute zero. A multi-port live problem requires a graph with at least two parallel jobs. `fleet`, `synthesis` and `policy` also work as task IDs. A transport stop, malformed plan, exhausted budget or failed integration exits nonzero and preserves the observed prefix. A real model run needs an available endpoint. The local sandbox blocked the endpoint in the [recorded probe](../../../docs/2026-12-24-observatory.md).

## Source worlds

The [optional bindings](../world/source.clj) expose [pure compiler-2 extensions](../world/program.clj). The host prepares the API with `observatory.library/prepare`. World operations remain independent of agent or search policy. Child frames inherit lexical bindings. Each action returns a new immutable checkpoint.

| Lain form | Contract |
|---|---|
| `(define-action name expr)`, `(rewrite-action name expr)`, `(load-action source)` | Produce action data for `extend` or `replay`. Names and Lain source are strings. An individual definition takes exactly one expression. |
| `(world:define w name expr)`, `(world:rewrite w name expr)` | Add a fresh name or shadow an existing binding in a new frame. Rewriting leaves earlier closures and siblings intact. Invalid names or wrong binding status fail. |
| `(world:load w source)` | Compile a pure source unit in a child. Imports, collisions and source over 32,768 characters are rejected. |
| `(world:evaluate w expr)` | Evaluate a disposable source unit and project a settled scalar. Pending or compound results fail. |
| `(world:bindings w)`, `(world:source w)`, `(world:diff ancestor w)` | Return source-action names, ordered source texts, or the action suffix. Unrelated histories fail. These names exclude the initial library. |
| `(world:join base left right)` | Replay disjoint histories from the common base in left then right order. Return the joined world or `:incompatible`. Named observations are remapped and rechecked by [situation join](../world/situations.clj). |

```scheme
(world:evaluate (world:define (world:current) "local-answer" "42") "local-answer")
```

This returns 42 in the [source tests](test.clj). The host uses this trusted API directly. Model text goes through the [isolated worker](worker.clj). The [launcher](sandbox.py) starts a separate JVM with a cleared environment, private namespaces and scratch space, a read-only runtime and dependency classpath, dropped capabilities, and a seccomp filter denying sockets and namespace changes. It limits CPU to 100 seconds per worker process, address space to 2,304 MiB and JVM heap to 480 MiB. The [client](isolate.clj) kills a worker on a 45-second query timeout. There is no unsandboxed fallback. The implementation reuses one child process per invocation and starts each query at its immutable base. It serializes compilation and evaluation. Worker projections are bounded EDN. The supervisor retains expected values and compares only scalar results.

## Continuations

A continuation takes a situation, value and observations inside a flow state. It produces another scheduled step, a verified result, suspension or supported failure. A compound can occupy any continuation slot. This follows the closure of the painter combinators in *Structure and Interpretation of Computer Programs* section 2.2.4 and the fan-out and join design in *Software Design for Flexibility* section 2.1. Here a fork duplicates possible work. A model request is an external effect with a specific receipt.

The [Lain API](api.lain), [data constructors](library.clj) and [existing FIFO machine](../search/flow.clj) extend the original [continuation laws](../docs/combinators.md).

| Form | Result and operational law |
|---|---|
| `(agent model role capabilities)` | A descriptor. The role and operation vector authorize the shape of a request. Host configuration owns credentials and the actual transport. |
| `(inspect-agent a target)`, `(ask a target)`, `(implement a target)`, `(decompose a target)`, `(delegate a target)`, `(repair a target)` | Suspended continuations with operation tags. A target declares an open `:port` and Boolean `:cell` to check after resumption. A missing capability fails. The demonstration handles architecture separately and services implementation and repair tickets. Other operation tags are available to custom drivers. |
| `(verify target)`, `(recover work agent:retry)` | Check a settled Boolean cell. The nearest handler accepts a current supported failure. `agent:retry` uses `ddb:explain` and `ddb:backjump` only if the failed request's port contributes. |
| `(all ks)`, `(any ks)`, `(race f g)` | Nonempty vectors fold `both` or `either` from the left. A singleton is the original continuation. `any` enumerates alternatives. `race` keeps the first result with a new current check and invalidates the other pending tickets. Cancellation does not undo external effects already sent. |
| `(repeat-until cell k)`, `(with-budget limits k)` | Test before each iteration. A true check terminates. Bound steps, agent calls, reported tokens or elapsed milliseconds with `:steps`, `:calls`, `:tokens` and `:ms`. Exceeding a limit stops the branch. |
| `(with-world w k)`, `(with-agent a k)`, `(with-tracer t k)` | Scope the situation, owner or step subscription. The inner value survives scope exit. Child-world checks stay local. Owner and tracer scopes restore outer settings. |
| `(memoize-by evidence k)` | Machine-local reuse of verified results in the same checkpoint, keyed by observations, body, input value and agent. Stale evidence fails. A world-changing path is ineligible. |
| `(goal:status s g)`, `(goal:evidence s g)`, `(goal:producers s g)` | Read status, current support or unresolved declared producers from the goal's upstream slice. |
| `(goal:source g)`, `(goal:dependencies g)` | Read optional `:source` and `:needs` fields. |
| `(solve-with plan)`, `(goal:arrange join)`, `(goal:compete a b)` | [Compose plans in Lain](../docs/goal-graphs.md#choosing-a-plan-at-the-current-situation). The solver reads the target from its incoming value. A race between complete plans verifies the objective in each branch before cancellation. Earlier `solve-unresolved` calls still accept the four named joins. |

## Building a problem

[Register a task](tasks.clj) with a problem statement, owned port contracts, visible cases and independent held-out expressions. A job is `(job id needs owns brief)`. Its strings and two vectors describe a unit of work. `(all-goals a b)` combines jobs or subgraphs into another graph. The [architect](fixtures/architect.lain) uses an ordinary helper network. After the worker evaluates `accepted`, the supervisor checks unique IDs, complete and exclusive ownership, known dependencies and acyclicity. Only validated identifiers enter the trusted [controller generator](controller.clj).

A hand-written `(both f g)` can be written `(all (data:vector f g))`. Each [job in a live team](team-goal.lain) exposes the work and its independently connected Boolean verdict. The equivalent continuation for one job is

```scheme
(define author (agent :flash "digits" (data:vector :implement :repair)))
(define work
  (recover
    (implement author
      (data:record :id "digits" :port (cell:reference receipt0)
                   :cell (cell:reference valid0)))
    agent:retry))
```

The [engine](engine.clj) opens a headless compiler owner. The [Lain policy](team.lain) admits a request when its own prerequisites pass. Independent siblings may continue. Topological levels order the display and break ties. `schedule:by` in an isolated plan can assign ranks of 0 through 3, with lower ranks first. `:open` applies before any success, `:verify` after the first success, and `:repair` takes precedence when a ready request needs another attempt. The owner accepts a `:capacity` of 1 through 12 and defaults to three in-flight requests. Each submitted request holds its slot until consumed or retired.

Only scalar receipts enter the controller world. Source and lexical evaluation remain in isolated worlds. A malformed source triggers correction on the same ticket without publishing a failure. Ordinary jobs report a Boolean. A task with [public interactions](#public-interactions) uses a positive source version on success and zero on failure. In both cases each job exposes a live Boolean verdict. After the join, the integrated candidate must pass the complete suite, including held-out checks. Replay conflicts and terminal failures halt. The [decoder test](test.clj) holds one worker until a dependent of another worker has received a repair request. Its [plan](fixtures/as-ready.lain) supplies priorities and dependencies. Verification and publication are serial on one owner.

## Public interactions

The [assembly task](tasks.clj) declares public expressions that can inform repair. The supervisor binds the named exports to their actual producers and the prerequisites needed to compile them. Use a unique name for every check, job and author. A check can cover multiple exports, including two ports implemented by one job.

```clojure
{:id "decode-and-add" :ports ["number" "calculate"]
 :cases [["(calculate (number 53) 1 4)" 9]]}
```

The digit decoder passes four local examples, then the interaction returns 10 instead of 9. As soon as digits and arithmetic have verified versions, the [Lain controller](arrival.lain) can [check their interaction](../docs/goal-graphs.md#checking-as-results-arrive) and reopen the decoder. The repair prompt includes the arithmetic source because it participated in the failed expression. The independent symbol decoder can keep running. The interpreter waits for its inputs. If an earlier interpreter already exists, the coordinator [rechecks its source](/home/lain/reports/lain-observatory/integration-2026-12-24/graph.html#event-92) before requesting a rewrite.

Select **Recovery** to find each backjump. Select an event to inspect the failed version combination and surviving jobs. Numbers after `#` identify exact source versions within this solve. The TTMS panel shows premise timestamps separately. A `recheck` reuses a saved implementation. If the dependencies and source are byte-identical to a previous local check, that observation can be reused. A `reopen` marked as a reused failure came from Lain's learned proof. The final verifier always runs the full suite. Held-out expressions enter only this last check.

## Traces and views

A tracer projects one public event to a smaller event or no match. A view is a description interpreted by the [browser](web/app.js). [The layout](fixtures/layout.lain) names a composition of both. The [journal](trace.clj) records sequence numbers and matching view names. [Semantic capture](scene.clj) selects topology directly from a frozen compiler-2 observation. Vijual lays out the bounded upstream graph and the first available nested application. At most 48 nodes per scope are projected. The job-level graph is laid out by dependency stage.

- `trace:goals`, `trace:agents`, `trace:worlds`, `trace:continuations`, `trace:evidence`, `trace:recovery` and `trace:source` select a channel with a job ID or a broad scope such as `"run"`. `(trace:combine a b)` merges matches, `(trace:filter t key value)` tests a field and `(trace:project t keys)` retains selected fields. `(trace:record t)` wraps a recorded subscription. `(trace:apply t event)` returns a projection or `:none`. The durable journal retains the whole public event for computational replay.
- `view:graph`, `view:source`, `view:inspect` and `view:timeline` consume trace descriptors. `(view:beside a b)` and `(view:below a b)` arrange children. `(view:tabs views)` groups inspector views. `(view:link "selection" layout)` synchronizes the selected job and timeline position. Browser controls operate on projections and cannot submit work.

The [test suite](test.clj) exercises source isolation, supported failure, branch and scope behavior, concurrent calls, plan validation, bounded retries, a simulated live transport and deterministic replay. The [benchmark report](../../../docs/2026-12-24-observatory.md) documents the measured costs and remaining constraints.
