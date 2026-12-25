# Lain Search Observatory

December 24, 18:01 CET. [Rerunning a team through OpenSession](#rerunning-a-team-through-opensession) checks the lifetime of suspended requests.

December 24, 17:57 CET. [Checking public interactions as results arrive](#checking-public-interactions-as-results-arrive) replaces the wait for all local jobs in new standalone interaction searches. The earlier joined trace remains available for replay.

December 24, 17:36 CET. [Public interaction repair](#repairing-an-interaction-in-an-open-session) adds recovery after local checks pass. The [team session](../experiments/world-search/docs/execution.md#attaching-to-a-running-team) now accepts optional observers.

December 24, 17:13 CET. [Competing authors](#competing-for-the-same-output) extend the standalone OpenSession path. Schema 3 supersedes schema 2 for new journals. [Timing the outer projection](#timing-the-outer-projection) covers the updated tracer.

December 24, 16:51 CET. [Release on verified dependencies](#release-on-verified-dependencies) supersedes the stage barriers below for new standalone searches. [Inspect the repair decision](/home/lain/reports/lain-observatory/dependencies-2026-12-24/graph.html#event-39) in the private replay.

December 24 follow-up. [Open DDB sessions](2026-12-24-swe-observatory.md#ddb-in-an-open-session) now support an optional editor view. The [scene adapter](../experiments/world-search/observatory/scene.clj) now projects the shared tracer directly. The original implementation and results below describe the earlier editor scene compiler.

December 24, 00:03 CET. Started the [observatory](../experiments/world-search/observatory/README.md) implementation at workspace base `667f4ea09474d384a29a336a73dcbc9f60866dcf` and compiler-2 `9f8516b3706a2eaa6b1f8816fc4395dc9ff4af16`. The control will exercise isolated source synthesis, selective repair, integration, trace capture and playback. This environment denies local TCP sockets.

December 24, 00:24 CET. The opt-in Flash probe against the default local endpoint stopped with `transport-error` after 140 ms on the architect request, before any provider reply or logical receipt. The HTTP observer also stopped at socket creation with `Operation not permitted`. No provider result or actual token usage was observed. A sandboxed file feed successfully updated an open Firefox page from event 4 to event 49.

## Implementation

The [standalone experiment](../experiments/world-search/observatory/README.md) compiles an agent-authored Lain job graph in an isolated child process. The trusted controller binds open Boolean receipts, composes jobs with `all` and `then`, and invokes `agent:retry` on a supported failure. Architecture and implementation prompts contain contracts and dependency source. Only the supervisor holds expected answers. [Candidate evaluation](../experiments/world-search/observatory/worker.clj) joins source histories in a clean world. The [supervisor](../experiments/world-search/observatory/engine.clj) compares projections and runs all demonstrations against additional held-out inputs before accepting. A conflict at integration stops the run.

The [semantic scene adapter](../experiments/world-search/observatory/scene.clj) reuses the compiler observation snapshot, semantic capture, existing editor scene compiler and Vijual. [The website](../experiments/world-search/observatory/web/index.html) links jobs, source revisions, agent activity, checkpoints, checks, recovery and replay through the [Lain view composition](../experiments/world-search/observatory/fixtures/layout.lain). The standalone HTML, local file feed and read-only HTTP observer share the same ordered records.

## Controlled outcomes

December 24, 00:27 CET. Four scripted demonstrations completed. Elapsed time includes the controller, request handling, compilation, verification, capture and live snapshot publication after driver setup. A warm worker handles the later tasks in this sequence. These are individual runs.

| Task | ms | Scripted replies | Repairs | Acceptance checks | Held-out results |
|---|---:|---:|---:|---:|---|
| Arithmetic interpreter | 7949 | 6 | 1 | 16 | 4, −9, 72, 13 |
| Bicycles and tricycles | 1245 | 4 | 1 | 4 | 7 vehicles, 17 wheels |
| Recursive synthesis | 973 | 2 | 0 | 4 | 720, 6 |
| Search policy revision | 865 | 3 | 1 | 6 | 1, 0, 0 |

The interpreter's digit and symbol jobs survived the rejected subtraction implementation. For `(calculate 8 2 3)` the first candidate produced −5 instead of 5. The rejection had one current receipt in its support. The retry returned to the parent and reversed the subtraction arguments. Integration included all four verified jobs. A fresh JVM replay took 7432 ms and matched 49 events on operations, source, job structure, checks and recovery. Identifiers, timings and layout were excluded from the comparison.

The fleet example extends the [scalar control](2026-12-23-guided-search.md) to generated programs. The policy revision replaces a left-first rule with a smaller-domain selector on six examples. It establishes candidate evaluation only. Its effect on real search remains unmeasured.

## Benchmark

December 24, 00:28 CET. [Twelve recorded trials](../experiments/world-search/observatory/measurements.edn) passed the same 16 checks. The [benchmark command](../experiments/world-search/observatory/main.clj) warms a team run, then repeats the four arms in table order three times in a single supervisor JVM with a persistent sandboxed worker. The direct script supplies correct candidates immediately. Solo writes all four networks together. Both team arms retry the arithmetic job. All requests in this comparison use scripted replies. There were zero model calls and zero tokens.

| Arm | Median ms | Requests | Repairs | Concurrent requests | Steps | Checkpoints | Futures | Activations | MiB | Capture ms |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Direct script | 2797 | 5 | 0 | 3 | 19 | 5 | 3 | 7426 | 2945.4 | 850 |
| Solo | 1932 | 3 | 1 | 1 | 11 | 2 | 1 | 3692 | 1002.1 | 171 |
| Team | 3195 | 6 | 1 | 3 | 23 | 5 | 3 | 9277 | 3355.0 | 876 |
| Team without semantic capture | 2269 | 6 | 1 | 3 | 23 | 5 | 3 | 9276 | 1633.0 | 0 |

Median time to the single verified solution includes journal writes, requests, compiler work, verification, semantic projection and controller instrumentation. JVM startup, the initial library preparation, live HTML snapshot writes and final export are excluded. Capture ms sums timed worker projections and supervisor scene construction. The team difference was 926 ms between medians. Execution order, warm-up, allocation and GC limit causal interpretation.

Activations count nonempty runner advances in the controller. MiB is cumulative allocation on its calling thread. Both exclude the child JVM and transport threads. Checkpoints count peak distinct active situation ancestors on ready, waiting and retained join paths. Futures count the peak ready and suspended tasks. Concurrent requests count the largest submitted batch awaiting ordered receipt handling. A separate latch test forced three invocations to overlap. The compiler worker consumes queries serially. No measured speedup or reliability estimate for live teams follows from these controls.

## Reproduction and evidence

Run from `experiments/world-search`. Host AArch64, Temurin 21.0.12.1, Clojure 1.12.4, two visible processors per JVM, 896 MiB supervisor heap, 480 MiB worker heap. Compiler-2 stayed clean at the pin above. The executable-source digest is `c5291742205df1d78e1aac55bc14b95f2695153d0fb6565e2847b8cbcef5ab35`.

```bash
LC_ALL=C bash -c 'sha256sum observatory/{*.clj,*.lain,*.py,run.sh,browser-test.cjs,fixtures/*.lain,web/*} world/*{clj,lain} search/*{clj,lain} ../../src/lain_harness/{completion,model_trace}.clj | sha256sum'
./observatory/run.sh demo
node observatory/browser-test.cjs
./observatory/run.sh test
./observatory/run.sh bench 3
WORLD_OFFLINE=1 ./run.sh test
WORLD_OFFLINE=1 ./guided/run.sh test
```

The local artifacts are under `~/reports/lain-observatory/`. Open `demo.html` or `bench.html`. The interpreter journal is `1798068408914-expression-team.jsonl`. Use `./observatory/run.sh replay` with its path. The replay journal is `1798068447285-expression-replay.jsonl`. The failed Flash journal is `1798068272719-expression-live.jsonl`. The [historical overlay](../experiments/world-search/reference/composed/README.md) reproduced both December 23 source digests.

December 24, 00:29 CET. [Observatory tests](../experiments/world-search/observatory/test.clj) passed 10 tests and 85 assertions. The [existing suite](../experiments/world-search/tests/run.clj) passed 23 tests and 260 assertions. [Guided search](../experiments/world-search/guided/guide_test.clj) passed 3 tests and 49 assertions. Firefox passed desktop, mobile, seven coordinated views, revision comparison, semantic scopes, playback and simulated SSE. The local file feed also advanced in a separate running browser. The full compiler and harness suites were outside this focused check.

For the opt-in transport, Flash defaults were temperature 1.0, thinking on with xhigh effort, 12,288 completion tokens and 120 seconds per request. A simulated provider exercised the model adapter, concurrent fleet jobs, retry, usage and truncation checks. Actual model quality, latency, HTTP serving and SSE over a real socket remain unverified. A durable journal supports playback and deterministic re-execution. In-memory continuations, credentials and model connections are never restored from it.

## Release on verified dependencies

December 24, 16:53 CET. The [private replay](/home/lain/reports/lain-observatory/dependencies-2026-12-24/graph.html#event-39) opens at the decision to retry arithmetic. Select **Agents** to distinguish request time from time waiting to process a completed reply. **Acceptance → Source** shows the Lain program and wiring. The [journal](/home/lain/reports/lain-observatory/dependencies-2026-12-24/as-ready.jsonl) is a scripted, four-job interpreter problem with two request slots. The ordinary standalone default is three. No provider, benchmark or deployment was involved.

The [fixture](../experiments/world-search/observatory/fixtures/as-ready.lain) forces the first independent decoder to wait for the arithmetic repair to start. An implementation that waits for every member of the initial batch would time out. The [test](../experiments/world-search/observatory/test.clj) requires the arithmetic worker to receive corrected prerequisite source, the backjump to preserve symbols, the join to carry four supporting premises and replay to reject a changed admission decision. Only validated source enters a dependent request. A syntax failure leaves the ticket available for correction. A supported wrong result enters DDB.

| Seconds from journal start | [Observed event](/home/lain/reports/lain-observatory/dependencies-2026-12-24/graph-check.log) |
|---:|---|
| 0.007 | Architect request dispatched |
| 4.609 | Plan accepted |
| 9.287–9.288 | Digits and symbols dispatched |
| 9.485–9.848 | Invalid symbols source rejected, corrected and verified |
| 9.883 | Arithmetic dispatched 35 ms after symbols passed |
| 10.473 | Arithmetic returned −5 instead of 5 |
| 10.510–10.512 | Repair selected, symbols retained, second arithmetic request dispatched 39 ms after failure |
| 10.767 | Repaired arithmetic passed |
| 10.786–11.009 | Digits reply consumed after 272 ms in the queue, then verified |
| 11.043–11.586 | Interpreter dispatched and verified |
| 15.920–15.923 | Integrated check reported success, then terminal acceptance recorded |

There were seven requests, one source correction, one supported repair, 16 checks and held-out outputs of 4, −9, 72 and 13. The elapsed time includes planning, the owner loop, validation, synchronization and observation after the journal began. It excludes process startup, pre-journal preparation and teardown. The first dispatch delay and the time between the last worker and terminal acceptance both matter. The controlled ordering demonstrates progress without a batch barrier. It gives no estimate of real model latency or net speedup.

[Search composition](../experiments/world-search/docs/goal-graphs.md#choosing-a-plan-at-the-current-situation) now accepts a Lain planner over the current unresolved work. [Competing complete solutions](../experiments/world-search/examples/compete.lain) must each pass the final goal before canceling a sibling. A [job or group](../experiments/world-search/observatory/team-goal.lain) exposes the same live work and verdict slots. A pending verdict does not prevent discovering other requests. The [dispatch network](../experiments/world-search/observatory/team.lain) selects ready requests by phase, priority and free slots. The [owner](../experiments/world-search/observatory/engine.clj) uses the compiler's OpenSession and drains completion notifications. The editor remains optional. One owner and one isolated compiler still process verification serially.

The [scene adapter](../experiments/world-search/observatory/scene.clj) now seeds the shared semantic projection from the observed port. On [one frozen graph](/home/lain/reports/lain-observatory/dependencies-2026-12-24/graph-parity.log), the original path took 6.100 seconds and the direct path 3.001 seconds. Nodes, kinds, edges, nested scopes and rendered projection matched. The original path ran first, so warming could affect the comparison. Total recorded capture time in [the earlier run](/home/lain/reports/lain-observatory/dependencies-2026-12-24/full/graph-check.log) was 7.048 seconds and in the final fixture 3.854 seconds. Capture is included in elapsed time. The displayed scene is bounded to 48 nodes per view.

[Two computational replays](/home/lain/reports/lain-observatory/dependencies-2026-12-24/graph-check.log) matched the new journal and the archived schema 1 interpreter journal. New journals preserve capacity and the order replies reached the owner. Replay recomputes admissions and requires an outstanding request for each reply. Prior journals retain stage order. [Firefox](/home/lain/reports/lain-observatory/dependencies-2026-12-24/progress-verified.log) checked 59 positions including six scheduling decisions, the deep link, phone layout and a local file feed. [The general browser checks](/home/lain/reports/lain-observatory/dependencies-2026-12-24/browser-verified.log) passed seven views and simulated updates. These tests do not establish live network delivery.

The [World suite](/home/lain/reports/lain-observatory/dependencies-2026-12-24/world-first.log) passed 28 tests with 312 assertions. [Observatory](/home/lain/reports/lain-observatory/dependencies-2026-12-24/obs-verified.log) passed 34 with 334. [Headless sessions](/home/lain/reports/lain-observatory/dependencies-2026-12-24/headless.log) passed six with 71 and no editor namespace loaded. [Optional editor attachment](/home/lain/reports/lain-observatory/dependencies-2026-12-24/editor.log) passed two with 25. The [SWE follow-up](2026-12-24-swe-observatory.md#reusing-the-current-goal-planner) records focused integration checks.

The [112-file source manifest](/home/lain/reports/lain-observatory/dependencies-2026-12-24/source-files.sha256) covers the working sources over workspace base `667f4ea09474d384a29a336a73dcbc9f60866dcf`. Compiler-2 stayed clean at `9f8516b3706a2eaa6b1f8816fc4395dc9ff4af16`. Standalone limits are three revisions per role, 24 requests, 160,000 reported tokens and 600 seconds checked at request boundaries. The opt-in Flash transport retains temperature 1, thinking on at xhigh effort, 12,288 completion tokens and a 120-second request timeout. The scripted fixture reported zero model tokens.

## Competing for the same output

December 24, 17:14 CET. In the [private replay](/home/lain/reports/lain-observatory/competition-2026-12-24/graph.html#event-62), select the winning table decoder or either superseded author. Select **Acceptance → Source** for the trusted Lain orchestration. **Architect** contains the isolated [planner program](../experiments/world-search/observatory/fixtures/compete.lain). The [journal](/home/lain/reports/lain-observatory/competition-2026-12-24/verified.jsonl) is scripted. Its [driver](../experiments/world-search/observatory/test.clj) forces the arrival order using promises and actual worker notifications. There was no benchmark, deployment, provider request or official grading.

The [new combinator](../experiments/world-search/docs/combinators.md#competing-authors-for-one-goal) lets three branches share the decoder contract. A waiting parent can use a competition wherever it previously used a single job. The [live program](../experiments/world-search/observatory/competition.lain) races the recoverable implementations in separate situations on the same input port. The [dispatch wrapper](../experiments/world-search/observatory/admission.lain) considers queued answers, remaining calls, revision limits and availability. The supervisor still owns source validation, effect limits, process handles and held-out checks.

| Seconds from journal start | [Final fixture](/home/lain/reports/lain-observatory/competition-2026-12-24/capture.log) |
|---:|---|
| 0.006–4.737 | Architect dispatched and plan accepted |
| 10.570–10.571 | Offset, Table and Count dispatched for Digits |
| 11.382–11.386 | Offset returned 1 for ASCII 48, expected 0. DDB backjumped |
| 11.462 | Count was already queued. Symbols started while Offset waited |
| 11.962–11.966 | Count supplied identical source. The failed check was reused with a new supported receipt and backjump |
| 12.071 | Offset repair dispatched with the other attempt's diagnostic and remaining resources |
| 12.424 | [Table was queued](/home/lain/reports/lain-observatory/competition-2026-12-24/graph.html#event-56). Count's repair stayed on hold while Arithmetic started |
| 12.860–12.864 | Table passed, supplied Digits and displaced the other tickets. The owner canceled the running Offset repair |
| 13.230–14.188 | Interpreter received the winning source only and passed |
| 16.666–16.670 | Integrated join and terminal acceptance |

The integrated result passed 16 checks, including held-out answers 4, −9, 72 and 13. Its four supporting authors were Arithmetic, Interpreter, Symbols and Table. The check cache is local to a solve and requires identical goal, prerequisite sources and candidate text. Reuse applies to a failed check. Each author receives independent support. The graph counts two supported backjumps and one repair call. The test confirmed interruption of the scripted worker. Remote compute and tokens after cancellation remain unknown.

An [early attempt](/home/lain/reports/lain-observatory/competition-2026-12-24/actor.log) failed to compile after a new parameter changed the arity of a recursive call. A [first dispatch wrapper](/home/lain/reports/lain-observatory/competition-2026-12-24/actor3.log) treated the step input as an ordinary associative map and returned an unresolved value. It now projects just the required fields. The [first working race](/home/lain/reports/lain-observatory/competition-2026-12-24/actor2.log) spent nine requests. After [checking queued results](/home/lain/reports/lain-observatory/competition-2026-12-24/actor4.log) the same controlled exchange used eight. Both early checks excluded scene capture. Their wall times cannot predict a speedup with actual models.

[The new journal format](/home/lain/reports/lain-observatory/competition-2026-12-24/capture.log) and both older formats replayed successfully. Schema 3 preserves the queue observed at each admission. A replay checks the pending roles and retained queue order and recomputes the Lain decisions. [Comparison](../experiments/world-search/observatory/main.clj) now checks support and winner identity as well as dispatches, revisions, checks and terminal events. The [tests](../experiments/world-search/observatory/test.clj) reject changes to the winner, reused diagnostic, proof support and retired goal. They also cover invalid contracts, stale replies and a sibling succeeding after an author loses transport or runs out of revisions. A locally passing implementation can still fail integrated verification. That currently stops the run.

## Timing the outer projection

The [initial fully traced example](/home/lain/reports/lain-observatory/competition-2026-12-24/verification.log) took 27.375 seconds including 11.310 seconds of trace capture. On a separate [frozen competition network](/home/lain/reports/lain-observatory/competition-2026-12-24/timing.log), the tracer spent 9.045 of its 9.293 seconds computing the ownership relation. The [outer view](/home/lain/reports/lain-observatory/competition-2026-12-24/view.log) retained 15 of 344 application declarations for the root projection. The [scene adapter](../experiments/world-search/observatory/scene.clj) follows structural child edges, hiding only declarations below an identified enclosing root. It preserves ownership paths and the source snapshot. It leaves components without a reachable root to the ordinary rules. A child scope still sees the complete network.

[Same-snapshot comparison](/home/lain/reports/lain-observatory/competition-2026-12-24/view-parity.log) measured 0.281 seconds filtered and 8.427 seconds unfiltered, in that order. The tracer confirmed equivalent capture facts. All 42 scope nodes, their kinds, edges, aliases and nested scope references matched, as did the 30-node rendered view. The [updated fully traced example](/home/lain/reports/lain-observatory/competition-2026-12-24/capture.log) recorded 0.880 seconds of capture and 16.670 seconds to the terminal event. The journal includes planning, the controller, verification, synchronization, semantic capture and local file feed activity through the join. It omits JVM bootstrap, pre-journal setup and shutdown. Host load, including overlapping tests during the first observation, was uncontrolled. All 77 positions had matching logical events, and every checked result and integrated join had a scene in both journals. The two examples differ by 10.705 seconds, of which 10.430 seconds is accounted for by reported capture. This is diagnostic evidence from a fixture, with no estimate of real model speed.

[Observatory](/home/lain/reports/lain-observatory/competition-2026-12-24/obs-final.log) passed 37 tests with 376 assertions. [Firefox](/home/lain/reports/lain-observatory/competition-2026-12-24/browser-final.log) exercised all 77 event positions, the winning path, reused check, evidence, deep link, mobile layout and local file feed. [Older controls](/home/lain/reports/lain-observatory/competition-2026-12-24/browser-older.log) passed seven views, revision comparison, scopes, playback and simulated streaming. The [SWE check](2026-12-24-swe-observatory.md#shared-author-validation) covers two focused scripted cases.

The [116-file manifest](/home/lain/reports/lain-observatory/competition-2026-12-24/source-files.sha256) pins this work over workspace base `667f4ea09474d384a29a336a73dcbc9f60866dcf`. Compiler-2 stayed clean at `9f8516b3706a2eaa6b1f8816fc4395dc9ff4af16`. The control used the default three slots, at most 12 authors, three requests per role, 24 requests including planning, 160,000 reported tokens and a 600-second budget checked at request boundaries. No tokens were reported. Optional Flash settings remain temperature 1, thinking on at xhigh effort, 12,288 completion tokens and a 120-second request timeout.

## Repairing an interaction in an open session

December 24, 17:36 CET. The [headless fixture](/home/lain/reports/lain-observatory/integration-2026-12-24/verification.clj) exercised the real compiler, one OpenSession owner, an isolated worker and a scripted architect and authors. The [full journal](/home/lain/reports/lain-observatory/integration-2026-12-24/verified.jsonl) is private. [The editor integration](../experiments/world-search/tests/session_editor_test.clj) exercised the same task separately through the optional `:attach-session!` callback. Opening the view used the existing external-session registration. Detaching at the backjump left the owner running. Reopening after the downstream check returned the very same runtime object. The view observed completion, released its registration and the driver closed the owner.

### What failed and what was preserved

All four implementations passed their local checks. The [public interaction](/home/lain/reports/lain-observatory/integration-2026-12-24/graph.html#event-58) gave 10 for `(calculate (number 53) 1 4)`, which should give 9. TTMS identified decoder source #1, arithmetic source #3 and the failed verifier receipt. [The Lain chooser](../experiments/world-search/search/certify.lain) selected digits for revision. Its [new situation](/home/lain/reports/lain-observatory/integration-2026-12-24/graph.html#event-81) kept symbols, arithmetic and the operator check. The repair request supplied the failed expression, observed and expected values, previous decoder and participating arithmetic implementation. It omitted the unrelated symbol source and all held-out expressions.

The [saved interpreter](/home/lain/reports/lain-observatory/integration-2026-12-24/graph.html#event-92) passed on decoder #5. Its author received no further requests. [The interaction passed](/home/lain/reports/lain-observatory/integration-2026-12-24/graph.html#event-104) on #5 and #3. [Final verification](/home/lain/reports/lain-observatory/integration-2026-12-24/graph.html#event-109) ran 12 local expressions, two public interactions and four held-out expressions on the complete program. All 18 passed. Held-out outputs were 4, −9, 72 and 13. The final conjunction had six active premises. [Computational replay](/home/lain/reports/lain-observatory/integration-2026-12-24/verification.log) recomputed the decisions and support with the saved replies.

[Additional controls](../experiments/world-search/observatory/test.clj) forced two identical submissions. The learned failure skipped both repeated interaction calls, with successive repair selections of digits, arithmetic and digits. When a changed dependency finally broke the saved consumer, Lain requested a repair from that consumer. A second problem combined two competing bicycle counters with one tricycle counter. A failed fleet total reopened the competition while preserving the independent counter. The solver verified both original fleet totals. These examples use a fixed topological order for public checks after all local producers finish. A supported combination failure alone cannot identify which author is wrong. The terminal suite supplies no repair information.

### Observed timing

One [instrumented script](/home/lain/reports/lain-observatory/integration-2026-12-24/verification.log) reached the accepted event at 19.348 seconds. Its timer starts at journal creation and includes worker warmup after that point, planning, verification, synchronization, recovery, tracing and snapshot publication through the join. JVM startup, initial library preparation, the final snapshot write, HTML export and subsequent replay are outside it. Concurrent regression tests could affect elapsed time. The figures below sum disjoint intervals rounded to milliseconds.

| Work | Seconds |
|---|---:|
| Planning, isolated graph evaluation and plan publication | 4.172 |
| Compiling the generated graph source | 2.865 |
| Opening and stepping the owner | 1.014 |
| All admission calls | 0.784 |
| Public worker checks before final integration | 2.277 |
| Applying receipts and running continuations | 4.791 |
| Final integration including its 1.014 seconds of worker checks | 1.367 |
| Other setup, observation, request handling, waits and rounding | 2.078 |
| Total | 19.348 |

First worker dispatch was at 10.531 seconds. The check that failed took 154 ms, then the owner took 1.551 seconds to apply that receipt. The journal reports 1.053 seconds of scene capture inside the intervals above. Six scripted requests included planning and one repair. Peak concurrency was three requests. There were 74 continuation steps. The driver thread allocated 20.73 GB cumulatively. This excludes the worker. Peak memory was unmeasured.

An [initial diagnostic](/home/lain/reports/lain-observatory/integration-2026-12-24/timing.log) measured 9.886 seconds applying the failed receipt, including 9.362 seconds inside a recursively expanded recovery. [One pass over the rows](/home/lain/reports/lain-observatory/integration-2026-12-24/timing3.log) with reusable continuation steps took the receipt interval to 2.739 seconds. [Separate wiring for single authors](/home/lain/reports/lain-observatory/integration-2026-12-24/timing4.log) reduced it to 1.608 seconds and graph compilation from 6.885 to 2.957 seconds. These are individual local diagnostics with fixed scalar replies. The [earlier complete scripted trace](/home/lain/reports/lain-observatory/integration-2026-12-24/assembly.log) took 34.643 seconds. None of these measurements compares model performance. The [historical SWE review](2026-12-24-swe-observatory.md#final-review-of-graph-2rum4eoy) stands.

### Checks and limits

December 24, 17:38 CET. The [full Observatory suite](/home/lain/reports/lain-observatory/integration-2026-12-24/headless.log) passed 40 tests and 412 assertions on a [classpath without the editor](/home/lain/reports/lain-observatory/integration-2026-12-24/headless). A failed observer registration still allowed acceptance. A failed unsubscribe during a terminal check failure preserved the original failure and the driver closed the owner.

[OpenSession controls](/home/lain/reports/lain-observatory/integration-2026-12-24/sessions.log) passed six tests and 71 assertions. [Optional editor controls](/home/lain/reports/lain-observatory/integration-2026-12-24/editor.log) passed three tests and 35 assertions. [Firefox](/home/lain/reports/lain-observatory/integration-2026-12-24/firefox.log) exercised interaction evidence, backjump, retained work, source, earlier journals, mobile layout and simulated live updates. [All 109 event positions](/home/lain/reports/lain-observatory/integration-2026-12-24/check.log), the 77-event competition, direct links and the file feed rendered. [Desktop](/home/lain/reports/lain-observatory/integration-2026-12-24/recovery.png) and [mobile](/home/lain/reports/lain-observatory/integration-2026-12-24/mobile.png) show the same session state.

Early diagnostics exposed an [unsnapshotted import](/home/lain/reports/lain-observatory/integration-2026-12-24/probe.log), a [misnamed chooser](/home/lain/reports/lain-observatory/integration-2026-12-24/probe4.log) and a [reserved binding in a tell](/home/lain/reports/lain-observatory/integration-2026-12-24/timing2.log). The generated source now includes its own recovery definitions and uses ordinary local names. The [118-file manifest](/home/lain/reports/lain-observatory/integration-2026-12-24/source-files.sha256) records workspace changes above `667f4ea09474d384a29a336a73dcbc9f60866dcf`. The kernel remained clean at `9f8516b3706a2eaa6b1f8816fc4395dc9ff4af16`. Limits were three parallel requests, 12 authors, three requests per role, 24 total calls, 400 steps for interaction tasks, 160,000 reported tokens and 600 seconds. All responses were scripted with zero reported tokens. No sampling settings applied. No live model, new benchmark, grading or deployment ran.

## Checking public interactions as results arrive

December 24, 17:57 CET. A [scripted assembly problem](../experiments/world-search/observatory/tasks.clj) forced two workers to depend on each other's progress. Symbols could only return after the decoder repair started. That repair could only return after the operator check passed. The [test](../experiments/world-search/observatory/test.clj) would time out if the coordinator waited for either group to finish together.

The [existing compiler OpenSession](../experiments/world-search/docs/execution.md#running-ddb-in-an-open-session) owns the search. An editor may attach and detach. The standalone Observatory reads the trace separately. The [receiver](../experiments/world-search/docs/continuations.md#receiving-one-result) preserves named continuations while the coordinator checks a result. The [Lain policy](../experiments/world-search/search/incremental.lain) chooses eligible roles, checks, repairs and withdrawals. Each checked version is revalidated against the coordinator's current situation. The [assembly network](../experiments/world-search/observatory/arrival.lain) requests reuse of fixed lexical steps. Arguments and job slots remain live. A second owner prepares its own steps.

### What happened in the trace

Times are seconds since journal creation. Links open one-based event positions in the [private replay](/home/lain/reports/lain-observatory/arrival-2026-12-24/graph.html).

| Time | Evidence |
|---:|---|
| 11.813–11.816 | The three initial implementation requests started. |
| 12.876, 14.020 | Digits and arithmetic passed their local checks. |
| [16.373](/home/lain/reports/lain-observatory/arrival-2026-12-24/graph.html#event-46) | The public expression returned 10 instead of 9 with digits version 1 and arithmetic version 2. |
| [16.412](/home/lain/reports/lain-observatory/arrival-2026-12-24/graph.html#event-71) | DDB reopened digits and retained arithmetic. Symbols was still running. The interpreter had no source yet. |
| 16.486, 16.488 | The repair started 113 ms after the failure. The symbol reply was consumed next. |
| [17.352](/home/lain/reports/lain-observatory/arrival-2026-12-24/graph.html#event-87) | The operator check passed before the repair reply was consumed at 17.404. |
| [18.234](/home/lain/reports/lain-observatory/arrival-2026-12-24/graph.html#event-107) | Digits version 4 and arithmetic version 2 passed together. The interpreter was requested once at 18.322. |
| [20.441](/home/lain/reports/lain-observatory/arrival-2026-12-24/graph.html#event-128) | The final suite passed 12 local, two public and four held-out checks. Held-out values were 4, −9, 72 and 13. |

Another control made symbols depend on digits. The coordinator withdrew the pending request when its input lost support. The interrupted worker's late answer could not publish. Only a fresh request with the repaired input could contribute. A repeated counterexample test also checked reuse of a refutation, changing the selected participant and repairing a previously accepted consumer. The final suite remained outside the repair loop.

### Timing two scripted traces

The [instrumentation](/home/lain/reports/lain-observatory/arrival-2026-12-24/verification.clj) measured the first execution before any replays. The [initial log](/home/lain/reports/lain-observatory/arrival-2026-12-24/initial/verification.log) and [updated log](/home/lain/reports/lain-observatory/arrival-2026-12-24/verification.log) record the same forced ordering. Each column is one local observation in seconds. The totals use the accepted event. The final integration row includes its own isolated checks exactly once.

| Elapsed interval | Initial | With reusable steps |
|---|---:|---:|
| Planning, first isolated evaluation and plan publication | 4.117 | 4.559 |
| Compiling the graph | 3.661 | 3.760 |
| Opening and advancing the session | 1.042 | 1.042 |
| Admissions | 0.790 | 0.807 |
| Isolated checks before integration | 1.721 | 1.768 |
| Applying receipts including recovery | 10.939 | 4.956 |
| Final integration | 1.423 | 1.443 |
| Remaining setup, waits, publication, tracing and rounding | 2.054 | 2.106 |
| **Journal start through acceptance** | **25.747** | **20.441** |

The observed difference was 5.306 seconds. Applying receipts accounted for the largest change. In the updated trace the failed receipt alone took 2.168 seconds. The arithmetic reply spent 1.109 seconds queued. These intervals can overlap other work. Scene capture totaled 0.981 seconds within the elapsed time. The runtime recorded 84,917 activations, 94 steps, seven peak checkpoints, three peak requests and one backjump. JVM startup, preparing the library and worker handle before journaling, teardown, site export and replay are outside the interval. Cold evaluation, local machine load and artificial synchronization affect these results. The [earlier 19.348-second trace](#repairing-an-interaction-in-an-open-session) used different synchronization. These diagnostics establish neither an end-to-end speedup over the joined strategy nor a SWE result.

### Reproduction and limits

The [121-file manifest](/home/lain/reports/lain-observatory/arrival-2026-12-24/source-files.sha256) identifies local source above workspace `667f4ea09474d384a29a336a73dcbc9f60866dcf`. The unmodified kernel was `9f8516b3706a2eaa6b1f8816fc4395dc9ff4af16`. The offline headless process used a maximum heap of 896 MiB and two active processors. Limits were three concurrent requests, 12 authors, three requests per role, 24 total calls, 160,000 reported tokens, 400 steps and 600 seconds. Six calls were scripted with zero reported tokens. No sampling settings applied. Repair context included the failed expression and relevant participating source. The controller serializes checks and commits. Remote cancellation latency remains untested.

An [early fixture](/home/lain/reports/lain-observatory/arrival-2026-12-24/collect.log) had an unmatched delimiter. An [early flow test](/home/lain/reports/lain-observatory/arrival-2026-12-24/flow.log) used a conflicting network name. Both were corrected. The [World and search suite](/home/lain/reports/lain-observatory/arrival-2026-12-24/world.log) passed 30 tests and 328 assertions. [Observatory without the editor](/home/lain/reports/lain-observatory/arrival-2026-12-24/headless.log) passed 41 tests and 422 assertions. [Session and optional editor tests](/home/lain/reports/lain-observatory/arrival-2026-12-24/sessions.log) passed seven tests with 75 assertions and three with 35, respectively.

The [recorded journal](/home/lain/reports/lain-observatory/arrival-2026-12-24/verified.jsonl) and the [earlier joined trace](/home/lain/reports/lain-observatory/arrival-2026-12-24/joined.html) matched computational replay under schemas 4 and 3. [Firefox](/home/lain/reports/lain-observatory/arrival-2026-12-24/firefox.log) exercised [desktop](/home/lain/reports/lain-observatory/arrival-2026-12-24/recovery.png) and [mobile](/home/lain/reports/lain-observatory/arrival-2026-12-24/mobile.png) views. [Playback checks](/home/lain/reports/lain-observatory/arrival-2026-12-24/check.log) covered all 128 and 109 positions, direct links and updates from a local feed. New interaction searches use schema 4. Tasks without public interactions retain schema 3. The [historical SWE comparison](2026-12-24-swe-observatory.md#final-review-of-graph-2rum4eoy) remains unchanged. No new benchmark, provider, grade or deployment ran.

### Rerunning a team through OpenSession

December 24, 18:01 CET. A [headless four-job graph](/home/lain/reports/lain-observatory/arrival-2026-12-24/session-restart.log) opened with three requests. Two remained after the first receipt. Calling `session/rerun` on that snapshot restored all three initial requests under a new run ID and rejected the previous receipt. A [regression test](../experiments/world-search/tests/live_test.clj) then took a snapshot during a public check. With the same source and session identity, the new run rejected the earlier consumed, parked and deliverable tickets, then completed with new receipts. To follow the current search, attach to the same owner. Rerunning restarts the program.

The [updated session suite](/home/lain/reports/lain-observatory/arrival-2026-12-24/sessions-final.log) passed eight tests and 86 assertions. The [source check](/home/lain/reports/lain-observatory/arrival-2026-12-24/generated-source.log) confirmed that the two-argument controller API generates the current program and explicit schema selection reproduced both recorded programs byte for byte. The [manifest](/home/lain/reports/lain-observatory/arrival-2026-12-24/source-files.sha256) includes these final changes. These were local API checks with scripted scalar inputs.
