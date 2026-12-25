# Current design

The [Flash replay publisher](../experiments/world-search/observatory/flash/observe.py) displays inter-trial cooling separately from solver activity and projects a launcher stop when a journal ends without grading. [The browser check](../experiments/world-search/observatory/flash/browser-test.cjs) compares completed grade labels and worker lanes against the redacted data. [Final slot evidence](2026-12-25-flash-slots.md#completion-evidence) keeps both execution windows and the interrupted attempt distinct.

[Flash allocation](../experiments/world-search/observatory/flash/slots.lain) accepts a width network and an ordered list of roles. On a timer, new refutation, length stop or change in public success, it selects unseen roles within the available capacity. The [host](../experiments/world-search/observatory/flash/pilot_projects.py) enforces the ceiling, starts isolated workspaces and records observed occupancy. [The study](2026-12-25-flash-slots.md#what-varies) keeps parallel verification fixed.

The [Flash observer](../experiments/world-search/observatory/flash/observe.py) reads complete assignment events and atomically updates the existing Observatory export with a separate Flash field. The [viewer](../experiments/world-search/observatory/flash/view.html) reconstructs each worker's current public checks, resets them when the candidate changes and distinguishes a proof from an independent grade. It can replay recorded choices without rereading private model text or executing agent code.

The [Flash project policy](../experiments/world-search/observatory/flash/policy.lain) ranks public checks on a fixed pool of predicted outcomes. Its [adapter](../experiments/world-search/observatory/flash/pilot_projects.py) supplies isolated checkouts, concurrent shell and grading effects, and observed outcomes to the [OpenSession bridge](../experiments/world-search/observatory/swe/bridge.clj). Predicted passes carry no proof. Every handoff requires the public receipts and the original driver. The independent held-out grader runs after freeze.

The [isolated planner](../experiments/world-search/observatory/worker.clj) installs each trusted library in a child scope using [named OpenSession sources](../experiments/world-search/world/program.clj). [Sampling that scope](../experiments/world-search/world/primitives.clj) exposes the same bindings to the author and to `world:current`. Late inputs retain support, library declarations stay out of portable action history and independent requests get fresh roots. [Example and API](../experiments/world-search/docs/execution.md#sampling-a-library).

[Question selection](../experiments/world-search/observatory/strategies.lain) is a Lain policy over live hypotheses, available measurements and a preference network. Its default minimizes the largest predicted group of survivors. The [binary selector](../experiments/world-search/observatory/../docs/combinators.md#choosing-the-next-measurement) shares each row of predictions across offers for one decision. [The example](../experiments/world-search/observatory/fixtures/questions.lain) reconsiders only unused offers when new evidence arrives. The [shared collection primitives](../experiments/world-search/observatory/../world/rows.clj) now include the existing exclusion operation. The [worker](../experiments/world-search/observatory/worker.clj) can return the same bounded cost vector on callbacks as on an initial plan. [Projection](../experiments/world-search/observatory/swe/projection.py) derives instruction redactions from the local controller catalog. [Scripted controls](../experiments/world-search/observatory/swe/controls.py) associate forecast bounds with offer names for display. See [measurements](2026-12-25-swe-observatory.md#choosing-the-next-measurement).

[Screening](../experiments/world-search/observatory/history.lain) keeps the candidate situations and their networks inside Lain. One observation can eliminate multiple candidates. The [example policy](../experiments/world-search/observatory/fixtures/diagnostics.lain) can carry the survivors to a subsequent wake, choose a repair or yield. [The worker](../experiments/world-search/observatory/worker.clj) exports an optional bounded trace. The [receiver](../experiments/world-search/observatory/swe/graph.clj) and [projection](../experiments/world-search/observatory/swe/projection.py) check its shape and referenced observations. [Observatory](../experiments/world-search/observatory/swe/web/graph.js) shows how the surviving set changed and which evidence informed a new job. Predictions do not count as verification. See [the API](../experiments/world-search/observatory/../docs/combinators.md#screening-competing-hypotheses) and [measurements](2026-12-25-swe-observatory.md#screening-competing-hypotheses).

[`schedule:hedge` and `schedule:pace`](../experiments/world-search/observatory/strategies.lain) keep a conditional tool job in the Lain plan. The [generic reducer](../experiments/world-search/observatory/gates.lain) takes a view of observations, tracks the first match per surviving sibling and calculates the earliest wake time. The [SWE frontier](../experiments/world-search/observatory/swe/frontier.lain) supplies trial evidence, outstanding verification and capacity. The [host](../experiments/world-search/observatory/swe/explore.py) passes the accepted condition through the existing offer and launches the frozen operation on selection. [Team instructions](../experiments/world-search/observatory/swe/guide.lain) and the [conditional section](../experiments/world-search/observatory/swe/hedge-guide.lain) describe this option. [Replay](../experiments/world-search/observatory/swe/policy_replay.py) checks the original grant and rule. The [Observatory](../experiments/world-search/observatory/swe/web/graph.js) links the timing sample and signals to the decision and measures the time through launch. [Evidence and constraints](2026-12-25-swe-observatory.md#queuing-a-fallback-on-evidence)

A [Lain callback](../experiments/world-search/observatory/history.lain) can keep watching earlier jobs. `strategy:await` supplies newly published rows to the next handler, while `strategy:carry` supports mixed groups and the full selected window. The [dispatcher](../experiments/world-search/observatory/swe/explore.py) records the current publication count when the callback starts. [Scope validation](../experiments/world-search/observatory/swe/review.py) binds the aliases to jobs in the immediately preceding watch. [Lain settlement](../experiments/world-search/observatory/settlement.lain) preserves pending verification across that boundary. The [worker](../experiments/world-search/observatory/worker.clj) keeps the handler in its child world. [Replay](../experiments/world-search/observatory/swe/policy_replay.py) and [projection](../experiments/world-search/observatory/swe/projection.py) use the same cursor and role checks. The [timing panel](../experiments/world-search/observatory/swe/web/graph.js) shows how much of the response time coincided with planning.

[`strategy:learn-each`](../experiments/world-search/observatory/history.lain) folds the current ordered observation view through a Lain refinement, keeping only the rows that contributed. A single continuation receives the resulting situation, selected records and current budget. The [parallel and serial example](../experiments/world-search/observatory/fixtures/combine.lain) uses the same three grants in both paths. [Edition 31](../experiments/world-search/observatory/swe/feedback-guide.lain) describes the combinator. [Admission](../experiments/world-search/observatory/swe/graph.clj) checks a single ID or an ordered vector of distinct IDs in the callback window. The [projection](../experiments/world-search/observatory/swe/projection.py) and [timing panel](../experiments/world-search/observatory/swe/web/graph.js) trace each cited observation through the revision to its tool launch. Multiple citations can share one launch.

A [saved Lain handler](../experiments/world-search/observatory/history.lain) can revise its situation after a selected observation, then either schedule more work or return to its author. [Predicate composition](../experiments/world-search/observatory/strategies.lain) lets each revision preserve earlier restrictions and leave unrelated options open. The [example](../experiments/world-search/observatory/fixtures/remember.lain) keeps the proposal records, menu and recursive handler in the child world. The [worker](../experiments/world-search/observatory/worker.clj) exports the bounded source history and a reference to the observation. [Admission](../experiments/world-search/observatory/swe/graph.clj) checks that the observation was available on this wake. The [projector](../experiments/world-search/observatory/swe/projection.py) links the revision to its evidence and later use. [Replay](../experiments/world-search/observatory/swe/policy_replay.py) checks the selected reference by evaluating the source again. [Edition 30](../experiments/world-search/observatory/swe/memory-guide.lain) explains retention on return.

The [strategy instruments](../experiments/world-search/observatory/strategies.lain) attach a unary policy to fresh cells in a source situation. The [event view](../experiments/world-search/observatory/history.lain) selects one observation for both contenders. Each measurement lives in its own descendant and can contain another instrument waiting for a later input. A comparison exposes the selected observation and any ready alternative. A saved handler can advance either in its owning situation. Retention exports the selected source history only. The [SWE example](../experiments/world-search/observatory/fixtures/contrast.lain) supplies the remaining budget after a failed check. The [graph](../experiments/world-search/observatory/swe/web/graph.js) links the shared measurement and displays only validated operation names in public views.

[Team setup](../experiments/world-search/observatory/teams.lain) constructs the initial members, owners and limits. [`schedule:room-for-tools`](../experiments/world-search/observatory/tool-room.lain) can expand a team's graph while keeping its author capacity fixed. The [SWE composition](../experiments/world-search/observatory/swe/prepare-team.lain) applies this transformation before checking whether an outstanding request can overlap isolated planner startup. The timer never receives agent code. [Planner preparation](../experiments/world-search/observatory/preparation.lain) clears a prior preparation flag if the allowance is withdrawn. Helper cells are local to the network. The [generic controller](../experiments/world-search/observatory/controller.clj) imports both scheduling and team definitions. Editions 1–27 retain their previous Lain source via the [controller catalog](../experiments/world-search/observatory/swe/controllers.json).

The [projection](../experiments/world-search/observatory/swe/projection.py) checks the resource limits against the opening policy, validates the timer against the exact pending request and replaces its private ID with an event number. The [timing view](../experiments/world-search/observatory/swe/web/graph.js) links back to the outstanding briefing and distinguishes waiting, plan submission, actual use and unused reservations at verification. The reserved interval includes idle time. It cannot be added to active wall time.

The [one-author configuration](../experiments/world-search/observatory/swe/prepare-team.lain) separates model capacity, authors and graph actors. The [SWE restriction](../experiments/world-search/observatory/swe/granted.lain) wraps the existing admission reducer with [`actor:require-tools`](../experiments/world-search/observatory/grants.lain). The solver can submit a [clean check and a foreground plan](../experiments/world-search/observatory/swe/plan-pairs.lain) together. The check runs on the base while the isolated world chooses operations. The split owns the continuation. [Instructions](../experiments/world-search/observatory/swe/solo-guide.lain) expose the options for this role. The effect boundary freezes the patch, resolves labels and enforces physical resource limits.

The [example](../experiments/world-search/observatory/fixtures/solo.lain) keeps the network and candidate situations in Lain until a refutation arrives. Each new job needs a distinct remaining grant. A handler can [yield](../experiments/world-search/observatory/history.lain) when it lacks the evidence to proceed. The [validator](../experiments/world-search/observatory/swe/graph.clj) permits the empty group only as the complete reply from a resumed exploratory handler. The author sees fresh evidence and can submit a new action. [Replay](../experiments/world-search/observatory/swe/policy_replay.py) checks the submitted grants, pairing, job count, proof and reconstructed plan. The [viewer](../experiments/world-search/observatory/swe/web/graph.js) links a return to the original invocation.

The [admission networks](../experiments/world-search/observatory/capacity.lain) and [dispatch selector](../experiments/world-search/observatory/congestion.lain) declare their local cells explicitly with `let-cell`. This lets a caller compose them in one OpenSession even if the caller uses the same names. The [sibling situation tests](../experiments/world-search/observatory/test.clj) bind the slot count after constructing the queue.

[Callback admission](../experiments/world-search/docs/combinators.md#scheduling-callbacks-independently-of-model-slots) uses [a Lain selector](../experiments/world-search/observatory/congestion.lain) to test whether a saved network could lose its turn to the model limit. In that case the [capacity network](../experiments/world-search/observatory/capacity.lain) classifies the ranked, eligible packets after the application has decided who should act. Every model request, including a fallback, still needs a free slot. [The SWE policy](../experiments/world-search/observatory/swe/dispatch.lain) shares an [assignment reducer](../experiments/world-search/observatory/invoke.lain) across both paths. The [driver](../experiments/world-search/observatory/swe/explore.py) enforces actual resource limits. The [graph](../experiments/world-search/observatory/swe/web/graph.js) counts outstanding requests and shows the time from the triggering observation to callback submission.

The [timed follow-up](../experiments/world-search/docs/combinators.md#choosing-between-a-saved-network-and-an-agent) binds the next network inside the isolated world. Only a bounded margin leaves with the plan. The [driver](../experiments/world-search/observatory/swe/explore.py) reports the time from the same author's request to polling its reply and the time from submitting the preceding callback to admitting its jobs. [Lain](../experiments/world-search/observatory/latency.lain) composes the current capacity check with an interchangeable preference over those observations. The [SWE controller](../experiments/world-search/observatory/swe/adaptive.lain) requires a strict advantage over the margin. The [private replay](../experiments/world-search/observatory/swe/policy_replay.py) rederives both clocks and the requested margin before dispatch. The [public view](../experiments/world-search/observatory/swe/projection.py) links the decision to those two events without exposing the agent's text.

[Successive Lain continuations](../experiments/world-search/docs/combinators.md#responding-to-successive-observations) use `strategy:then` to attach a next network to a reply inside a planner's child world. The [worker](../experiments/world-search/observatory/worker.clj) invokes it from the previous Lain cell and projects only the selected work, wake rule, retention actions and handler availability. The [driver](../experiments/world-search/observatory/swe/explore.py) binds a single-use event reference to the original source, prior, frozen edit, remaining grants and ordered observation packets. [Replay](../experiments/world-search/observatory/swe/policy_replay.py) derives that history from the validated decisions and reconstructs the handler without repeating effects. The [Observatory](../experiments/world-search/observatory/swe/web/graph.js) links each invocation to the preceding plan and its wake signal.

The [SWE launcher](../experiments/world-search/observatory/swe/bridge.sh) emits classes for the trusted OpenSession compiler as part of interpreter startup. The [manager](../experiments/world-search/observatory/swe/solve.py) owns a fresh private directory for that JVM. [Isolated planners](../experiments/world-search/observatory/isolate.clj) get a [read-only mount](../experiments/world-search/observatory/sandbox.py) after compilation, before receiving agent inputs. The classes carry no Lain values, strategy decisions or live sessions. [Plan replay](../experiments/world-search/observatory/swe/graph.clj) uses a separate worker loading from source. [Plan timing](../experiments/world-search/observatory/swe/web/graph.js) identifies the first use of a worker with this mount.

[OpenSession modules](../experiments/world-search/world/program.clj) use a separate lexical frame for each trusted file. A cross-file reference is an alias to the definition's cell, so a Lain network can still observe a slot that fills later. [Search clients](../experiments/world-search/search/adapter.clj) can supply source text or a vector of named modules. The [SWE controller](../experiments/world-search/observatory/swe/programs.clj) links the local files and reconstructs the original edition text for replay from one frozen set of sources. The [timing view](../experiments/world-search/observatory/swe/web/graph.js) separates opening and dispatch through the first recorded request.

The [private interpreter](../experiments/world-search/observatory/swe/bridge.clj) retains the compiled [proof declarations](../experiments/world-search/observatory/swe/seek.lain) before the first World starts. After an idle check, [live/open!](../experiments/world-search/observatory/swe/../../search/live.clj) starts a separate World and owner from this unstarted session. Slots stay late bound in Lain. Concurrent owners use independent compilations. The [OpenSession adapter](../experiments/world-search/observatory/swe/../../docs/execution.md#running-ddb-in-an-open-session) remains headless with optional editor access. [Opening measurements](../experiments/world-search/observatory/swe/review.py) are observations outside the [decision record](../experiments/world-search/observatory/swe/policy_replay.py). The [Timing panel](../experiments/world-search/observatory/swe/web/graph.js) shows them inside the original opening interval.

The [guide reader](../experiments/world-search/observatory/guide.lain) maps a request packet to an ordered selection of instruction sections. The [SWE guide](../experiments/world-search/observatory/swe/guide.lain) binds text and conditions in Lain. It decides which actions to describe after scheduling. A saved [route](../experiments/world-search/observatory/history.lain) receives the event view and remaining budget directly. The [renderer](../experiments/world-search/observatory/swe/briefings.py) joins the selected sections at delivery, with a compatibility path for older journals. [Private replay](../experiments/world-search/observatory/swe/policy_replay.py) checks the selected instructions and [public projection](../experiments/world-search/observatory/swe/projection.py) removes their text from the exported scheduler and controller. [Context](../experiments/world-search/observatory/swe/web/graph.js) shows section names and sizes on the relevant requests.

The [notice rule](../experiments/world-search/observatory/notice.lain) intersects shared observations with the pattern chosen by an agent. The [watch combinators](../experiments/world-search/observatory/strategies.lain) apply to parent resumption and sibling dependencies. Their conditions and inputs stay in Lain until an effect or admission boundary. [Edition 17](../experiments/world-search/observatory/swe/controllers.json) permits an integer trial exit in that pattern. The [SWE briefing](../experiments/world-search/observatory/swe/resume.lain) can pass a single selected trial to the [child world](../experiments/world-search/observatory/worker.clj). The [host](../experiments/world-search/observatory/swe/explore.py) supplies command statuses. Only the proof network and the clean checks decide acceptance.

The [reservation wrapper](../experiments/world-search/observatory/preparation.lain) lets a Lain policy choose whether to load a trusted strategy library while inference is outstanding. The [SWE application](../experiments/world-search/observatory/swe/prepare-team.lain) applies it to the existing one-second reservation. The [pool](../experiments/world-search/observatory/isolate.clj) starts the isolated process and consumes its readiness signal under the first query's timeout. The [worker](../experiments/world-search/observatory/worker.clj) defers sampling the world until submission. [Phase validation](../experiments/world-search/observatory/swe/review.py) keeps overlapping library preparation separate from the elapsed proposal time shown by the [Observatory](../experiments/world-search/observatory/swe/web/graph.js).

The [continuation combinators](../experiments/world-search/observatory/on-wake.lain) let an agent put its next decision in a Lain network. A [child world](../experiments/world-search/observatory/worker.clj) keeps the original bindings and supplies new observations at invocation. [SWE dispatch](../experiments/world-search/observatory/swe/resume.lain) uses the ordinary agent queue and [OpenSession](../experiments/world-search/docs/execution.md#running-ddb-in-an-open-session). The [effect boundary](../experiments/world-search/observatory/swe/explore.py) binds unused command grants to the original patch. [Scoring and adoption](../experiments/world-search/observatory/history.lain) stay in Lain. The [Observatory](../experiments/world-search/observatory/swe/web/graph.js) links the invocation to the original plan, wake signal and result. See the [laws](../experiments/world-search/docs/combinators.md#resuming-an-agent-authored-lain-network).

The [job constructor](../experiments/world-search/observatory/strategies.lain) lets an agent bind a tool label after wiring the goal graph. A [child world](../experiments/world-search/observatory/fixtures/choose-work.lain) can compare a retained strategy with a revision on the same observations and choose the constructor. [Lain admission](../experiments/world-search/observatory/assignments.lain) checks capacity, distinct labels and grants. [The SWE policy](../experiments/world-search/observatory/swe/assign.lain) publishes the result and closes the leaf. The [driver](../experiments/world-search/observatory/swe/explore.py) isolates the author's submitted patch and executes only the selected operations. The isolated compiler receives no command table.

The [dispatcher](../experiments/world-search/observatory/swe/conditional.lain) uses [a separate Lain continuation](../experiments/world-search/observatory/before.lain) to prepare eligible offers. [A settled parent](../experiments/world-search/observatory/settlement.lain) can await verification of a child's patch while independent work proceeds. Explicit wake evidence takes precedence. Decisions and supporting receipts pass through the same [OpenSession](../experiments/world-search/search/live.clj). The [graph](../experiments/world-search/observatory/swe/web/graph.js) shows tool assignments and delivery of evidence. Editor attachment is optional.

The [dispatch combinator](../experiments/world-search/observatory/window.lain) lets an application temporarily remove a repair from the offers before assigning slots. The [SWE rule](../experiments/world-search/observatory/swe/repair.lain) checks that another candidate can finish with checks already under way. It uses the first published refutation as the clock origin. The [effect boundary](../experiments/world-search/observatory/swe/explore.py) supplies publication times and [replay](../experiments/world-search/observatory/swe/policy_replay.py) checks them. The [prepared check selector](../experiments/world-search/observatory/preview.lain) takes a Lain ordering function and width. Its inputs, decisions and continuations remain in Lain until an effect or observation. The [graph](../experiments/world-search/observatory/swe/web/graph.js) links the deferred action to both supporting events. [Local comparison](2026-12-24-swe-observatory.md#deferring-repair-during-competing-verification)

The [OpenSession owner](../experiments/world-search/search/live.clj) keeps the proof live across agent replies. The [isolated planner](../experiments/world-search/observatory/worker.clj) uses a separate session. Its [history queries](../experiments/world-search/observatory/history.lain) and the [briefing](../experiments/world-search/observatory/feedback.lain) share ordered views built from [pure row operations](../experiments/world-search/world/rows.clj). The [Lain strategy](../experiments/world-search/observatory/strategies.lain) can leave a provider open and choose a predicate or supply known event names. The [eighth controller](../experiments/world-search/observatory/swe/cost.lain) requests the previous accepted split time. The [driver](../experiments/world-search/observatory/swe/explore.py) records this observation for the author and new children. A [child strategy](../experiments/world-search/observatory/fixtures/refine-route.lain) chooses how to weigh it. The [graph](../experiments/world-search/observatory/swe/web/graph.js) shows the current cost beside the corresponding arrival gap. [Timing evidence](2026-12-24-swe-observatory.md#reducing-the-cost-of-a-routing-experiment)

The [sixth SWE controller](../experiments/world-search/observatory/swe/timeline.lain) lets an agent replay the observations in its own briefing when it proposes a split. The [isolated worker](../experiments/world-search/observatory/worker.clj) extends an unsampled [OpenSession](../experiments/world-search/docs/execution.md#running-ddb-in-an-open-session) with the selected event IDs, sources, kinds and publication times before forking. [Lain predicates and comparison](../experiments/world-search/observatory/history.lain) select a situation. Descendants inherit only bounded strategy source. The [proof owner](../experiments/world-search/search/live.clj) runs independently of the editor. [Decision replay](../experiments/world-search/observatory/swe/policy_replay.py) rebuilds the exact observation set at dispatch. The [viewer](../experiments/world-search/observatory/swe/web/graph.js) links comparisons to earlier evidence.

The [planner's `schedule:upon-any`](../experiments/world-search/observatory/strategies.lain) lets an agent attach alternative providers to a job. The predicate and providers remain in Lain until an [isolated plan](../experiments/world-search/observatory/worker.clj) is observed. [Validation](../experiments/world-search/observatory/swe/graph.clj) bounds the plan and checks all edges together. The [live scheduler](../experiments/world-search/observatory/scheduling.lain) chooses the newest eligible evidence or waits for all surviving reports. During withdrawal the [Lain fold](../experiments/world-search/observatory/providers.lain) separates indispensable inputs from alternatives. The [effect boundary](../experiments/world-search/observatory/swe/explore.py) can narrow pending subscriptions only within their delegation. It preserves the observation cutoff. [Decision replay](../experiments/world-search/observatory/swe/policy_replay.py) checks this change, and the [viewer](../experiments/world-search/observatory/swe/web/graph.js) highlights the actual evidence path only from the selection event onward.

The [OpenSession owner](../experiments/world-search/docs/execution.md#running-ddb-in-an-open-session) accepts checked receipts. A conversation worker can use [`session:open`](../lib/conversation-session.lain) independently. [Pairing](../experiments/world-search/observatory/pairing.lain) selects a Lain network by the original action and admits its effects against current state. [SWE rules](../experiments/world-search/observatory/swe/pairs.lain) allow a finding to accompany work. The [driver](../experiments/world-search/observatory/swe/explore.py) commits the finding after admission. The [briefing](../experiments/world-search/observatory/swe/handoff.lain) carries it to eligible peers before the check finishes. The [scheduler](../experiments/world-search/observatory/swe/available.lain) skips provisional checks until a candidate exists. A numeric [catalog](../experiments/world-search/observatory/swe/controllers.json) preserves prior source for [decision replay](../experiments/world-search/observatory/swe/policy_replay.py). An [optional editor](../experiments/world-search/docs/execution.md#optional-editor) can follow the same host without owning the search.

The [verification combinator](../experiments/world-search/observatory/conclusion.lain) composes a judge with a readiness predicate in Lain. The [SWE predicate](../experiments/world-search/observatory/swe/verdict.lain) reads the open ports of the [current OpenSession](../experiments/world-search/search/live.clj). When an accepted check completes one candidate and no queued or active prerequisite remains, the judge can select that candidate immediately. The [driver](../experiments/world-search/observatory/swe/explore.py) validates identity, coverage and proof before closing outstanding checks without verdicts. The [replayer](../experiments/world-search/observatory/swe/policy_replay.py) reconstructs the judge's inputs and selects the recorded [local controller edition](../experiments/world-search/observatory/swe/programs.clj). Optional editor views attach in the same JVM. The proof owner has no editor dependency.

[One pending observation can support several competing experiments](../experiments/world-search/docs/combinators.md#competing-measurements). The [Lain scheduler](../experiments/world-search/observatory/scheduling.lain) accepts an ordering function and bounded width. The [SWE application](../experiments/world-search/observatory/swe/responses.lain) chooses the two newest eligible patches and allocates only spare slots. The [driver](../experiments/world-search/observatory/swe/explore.py) keeps effects isolated, registers admitted checks before consuming held replies and interrupts discarded work. [Replay](../experiments/world-search/observatory/swe/policy_replay.py) checks identities, order, capacity and prerequisite evidence. [Projection](../experiments/world-search/observatory/swe/projection.py) and [the viewer](../experiments/world-search/observatory/swe/web/graph.js) track each held result individually.

The [compiler session API](../experiments/world-search/docs/execution.md#attaching-to-a-running-team) separates attaching to an existing owner from rerunning a snapshot. The [team source generator](../experiments/world-search/observatory/controller.clj) accepts the validated waves and obligations directly. Replay can pass the previous schema explicitly. A [fresh run](../experiments/world-search/tests/live_test.clj) receives new input tickets even if the snapshot was taken with an outstanding check.

[Standalone public checks](../experiments/world-search/observatory/arrival.lain) now run in the existing OpenSession as soon as their inputs have verified versions. [Lain](../experiments/world-search/search/incremental.lain) selects ready work, learns a failed combination, preserves independent jobs and rechecks affected sources. A [receiver](../experiments/world-search/search/receive.lain) composes named continuations. Its [executor](../experiments/world-search/search/flow.clj) parks outstanding requests during a decision and resumes matching arms. The [adapter](../experiments/world-search/search/adapter.clj) reuses the initial application of explicitly listed, lexically fixed networks per session. Current situations, compound job slots and evidence remain inputs. See [the receiver contract](../experiments/world-search/docs/continuations.md#receiving-one-result) and [the measured timeline](2026-12-24-observatory.md#checking-public-interactions-as-results-arrive).

The [team driver](../experiments/world-search/observatory/engine.clj) exposes its existing compiler owner to an optional trusted [session observer](../experiments/world-search/docs/execution.md#attaching-to-a-running-team). DDB has no editor dependency. The driver owns input publication and shutdown. [Agents and checks](../experiments/world-search/observatory/contract.lain) share the same live slots. [Lain recovery](../experiments/world-search/search/certify.lain) chooses a supported participant, rebuilds the unaffected situation, requests downstream checks and matches learned failures. The host scopes verifier inputs to declared source dependencies and checks evidence before releasing source. [Interaction recovery](2026-12-24-observatory.md#repairing-an-interaction-in-an-open-session) applies to opt-in standalone tasks.

The [isolated planner](../experiments/world-search/observatory/strategies.lain) can compose competing implementations behind one job contract. [The validator](../experiments/world-search/observatory/tasks.clj) checks disjoint author names, dependency and output equality, and keeps graph references at the job level. [team:contest](../experiments/world-search/observatory/competition.lain) wraps a live job with the same slots. Lain scopes an author to each branch, races the continuations and closes losing tickets on verification. [team:current](../experiments/world-search/observatory/admission.lain) binds remaining calls, unavailable authors and queued replies before dispatch. [The owner](../experiments/world-search/observatory/engine.clj) observes the surviving tickets and cancels superseded external requests. [The scene reader](../experiments/world-search/observatory/scene.clj) restricts only the declaration index used for the outer projection. Child scopes still read the complete frozen network.

[Goal composition](../experiments/world-search/search/continuations.lain) now takes a planner or binary Lain join. It observes current open ports on entry and verifies the objective after the chosen work. The standalone [team goal](../experiments/world-search/observatory/team-goal.lain) groups connected work and verdict slots inside an OpenSession. The [dispatch network](../experiments/world-search/observatory/team.lain) uses the same eligibility and priority rules as the SWE application. The [owner](../experiments/world-search/observatory/engine.clj) submits admitted requests, consumes notifications in arrival order, checks dependency source and publishes supported receipts. [Replay](../experiments/world-search/observatory/agents.clj) restores arrival order for the current graph and keeps the earlier stage behavior for schema 1. The [renderer](../experiments/world-search/observatory/scene.clj) supplies the observed root directly to the shared semantic projection.

The [SWE verifier](../experiments/world-search/observatory/swe/briefing.lain) asks whether the target port is still present in the current branch table. A closed probe therefore loses permission to publish even when another branch remains active. Only rules that examine evidence, such as [refutation matching](../experiments/world-search/observatory/exploration.lain), need the branch's situation and knowledge.

[Live search](../experiments/world-search/search/session.lain) connects a machine to a versioned state cell and a receipt port. Lain composes resume, propagation to suspension and feedback. A separate observer exports three scalars. [The compiler host](../experiments/world-search/search/live.clj) validates external ticket identity and serializes publication. The [SWE bridge](../experiments/world-search/observatory/swe/bridge.clj) retains that owner through completion or cancellation. The [editor](../experiments/world-search/tests/session_editor_test.clj) can discover the same owner without taking control. The [model helper](../src/lain_harness/model_io_session.clj) can omit the display dependency for a [session:open worker](../experiments/world-search/examples/session-worker.lain). The [standalone view](../experiments/world-search/observatory/scene.clj) reads shared tracer topology directly.

[Evidence dependencies](../experiments/world-search/docs/combinators.md#starting-a-dependent-job) reuse one Lain rule for waking a parent or starting a sibling. The [child planner](../experiments/world-search/observatory/strategies.lain) composes a job, a priority policy and a condition before export. [Validation](../experiments/world-search/observatory/swe/graph.clj) checks the union of both edge types as a single acyclic graph. The [scheduler](../experiments/world-search/observatory/scheduling.lain) evaluates the condition against fresh evidence. The [frontier](../experiments/world-search/observatory/swe/briefing.lain) selects either the trigger or a completed report, preserving hard dependencies. [Exploration](../experiments/world-search/observatory/swe/explore.py) consumes the condition at initial dispatch and [private replay](../experiments/world-search/observatory/swe/policy_replay.py) checks the trigger, report references and remaining withdrawal edges. The [viewer](../experiments/world-search/observatory/swe/web/graph.js) links selection to its originating event.

[Actor handlers](../experiments/world-search/observatory/coordination.lain) keep default transitions, overrides and their composition in Lain. A [selected handler](../experiments/world-search/observatory/swe/responses.lain) receives the current context, the matching request and its default. Fixed responses bypass handler activation. Foreground and companion requests use the same rule before the existing compatibility check. [World and Situation tests](../experiments/world-search/observatory/test.clj) check late inputs and distinguish simultaneous assignments to the same port.

[The bridge](../experiments/world-search/observatory/swe/bridge.clj) stamps effect completion on its monotonic clock and returns completed futures in completion order within a poll. [Exploration](../experiments/world-search/observatory/swe/explore.py) drains additional ready batches before leaving the remote completion loop. [Journal review](../experiments/world-search/observatory/swe/review.py) bounds time waiting for a poll and time from polling to recording a response within the corresponding request. The [viewer](../experiments/world-search/observatory/swe/web/graph.js) reports both waits as portions of the request interval.

The [source observation primitive](../experiments/world-search/observatory/swe/source_context.py) reads pinned Git blobs once at opening. [SWE orchestration](../experiments/world-search/observatory/swe/responses.lain) supplies the limits and composes [generic Lain views](../experiments/world-search/observatory/feedback.lain) over locations, counts and flags. One conditional query builds two role preferences. [Briefings](../experiments/world-search/observatory/swe/briefings.py) resolve ordered indices to untrusted text only for admitted requests. [Private replay](../experiments/world-search/observatory/swe/policy_replay.py) checks observation identity, order and delivery. [The graph](../experiments/world-search/observatory/swe/projection.py) records time, counts, flags and excerpt numbers without publishing the source. These observations cannot establish a regression or verify a patch.

The [verification scan](../experiments/world-search/observatory/exploration.lain) prunes a candidate only after matching the failed experiment against learned knowledge at its restored checkpoint. [A release rule](../experiments/world-search/observatory/scheduling.lain) restricts an observation view to pending experiments of those candidates. The [SWE frontier](../experiments/world-search/observatory/swe/responses.lain) selects all of them. The [driver](../experiments/world-search/observatory/swe/explore.py) sends a stop signal per experiment and removes only its active disposable containers. It keeps the slot occupied through collection of the future. Late values and exceptions from that work stay out of proofs, briefings and strategy measurements. [Replay](../experiments/world-search/observatory/swe/policy_replay.py) checks identities, pruned support, capacity and release. [The projection](../experiments/world-search/observatory/swe/projection.py) links each [displayed release](../experiments/world-search/observatory/swe/web/graph.js) to the stop request and pruning event.

A [check strategy](../experiments/world-search/docs/combinators.md#ordering-after-a-refutation) can depend on the last supported failure. In an isolated world, [planner combinators](../experiments/world-search/observatory/strategies.lain) lift a fixed order, override a predicate or promote the previous failure. [The worker](../experiments/world-search/observatory/worker.clj) projects all valid inputs and [the supervisor](../experiments/world-search/observatory/swe/graph.clj) checks the finite table. [The driver](../experiments/world-search/observatory/swe/explore.py) records which failure preceded each candidate's first check. [Lain selection](../experiments/world-search/observatory/exploration.lain) and [strategy comparison](../experiments/world-search/observatory/learning.lain) use the same per-candidate input. [Replay](../experiments/world-search/observatory/swe/policy_replay.py) derives it from verified outcomes. The [viewer](../experiments/world-search/observatory/swe/web/graph.js) links dispatches to earlier failures and separates local worker shutdown from the verified join.

The [SWE briefing policy](../experiments/world-search/observatory/swe/briefing.lain) composes a [view](../experiments/world-search/observatory/feedback.lain) over the last private command of each agent. When reproduction is open, it selects an unseen command that exited 1 and has had no follow-up request. The [presenter](../experiments/world-search/observatory/swe/briefings.py) tracks command identity, exit and dispatched request count. [Response handling](../experiments/world-search/observatory/swe/solve.py) resolves only references in that actor's current briefing before action validation. A valid reference enters the same clean verification path as a literal probe. [Decision replay](../experiments/world-search/observatory/swe/policy_replay.py) checks the original command and delivery. The [graph](../experiments/world-search/observatory/swe/web/graph.js) links private observations to requests and submissions without exposing the commands.

The [scheduler](../experiments/world-search/observatory/scheduling.lain) can add one conditional check to an existing decision. [SWE](../experiments/world-search/observatory/swe/responses.lain) chooses the newest alternative and the first running or selected regression when a normal tool slot would otherwise be idle. If a conditional check ends first, Lain requests another scheduling decision only when a tool needs capacity or ordinary verification has opened.

The [driver](../experiments/world-search/observatory/swe/explore.py) keeps a provisional future separate from facts, check history, ranking and proof. It can only be admitted for the same accepted base check and immutable candidate. [Replay](../experiments/world-search/observatory/swe/policy_replay.py) checks dispatch, identities, dependency order, verdict and duration. [Projection](../experiments/world-search/observatory/swe/projection.py) hides provisional values. [Observatory](../experiments/world-search/observatory/swe/web/graph.js) links admission to the check start and to the public fact that supports it.

The [protocol 3 campaign](../experiments/world-search/observatory/swe/graph_solve.py) leases a trusted interpreter to one issue at a time. [Acquisition](../experiments/world-search/observatory/swe/solve.py) starts inside the opening policy call. The [bridge](../experiments/world-search/observatory/swe/bridge.clj) retains trusted Lain source and compiled policy queries. Each seek creates a new goal world, tickets, effect executor and planner pool. Cancellation removes the cursor, interrupts jobs and closes the pool. Reuse requires an acknowledgement and a subsequent idle check covering retiring executors. A broken or busy channel is discarded before another issue enters it. No failed search is replayed automatically.

The [projection](../experiments/world-search/observatory/swe/projection.py) exposes a readiness event and elapsed acquisition time without a process identifier. [Timing](../experiments/world-search/observatory/swe/web/graph.js) counts acquisition inside the first policy call. [Replay](../experiments/world-search/observatory/swe/policy_replay.py) checks placement and duration when the event is present. Older traces lack this observation.

The [Timing panel](../experiments/world-search/observatory/swe/web/graph.js) joins a bounded helper to the event that introduced it and an evidence trigger to the fact that caused it. It reports elapsed time to withdrawal and parent selection separately. The [browser checks](../experiments/world-search/observatory/swe/browser-test.cjs) compare these intervals against the visible event stream. No additional solver observations or model calls are required.

[Conditional work](../experiments/world-search/docs/combinators.md#conditional-work-in-a-pure-query) combines an ordered selection primitive and Lain reducers. The [adapter](../experiments/world-search/search/adapter.clj) filters rows by membership across named columns. The [explorer](../experiments/world-search/observatory/exploration.lain) chooses the required dependency maps, applies the filter and checks a DDB proof only for the first failed observation of each candidate. The [scheduler](../experiments/world-search/observatory/scheduling.lain) selects kind, source and direct parent, then tests the most recent matching ID against the delegation boundary. The [conditional fold](../experiments/world-search/search/continuations.lain) can skip a watch or timer without evaluating its body. The [frontier](../experiments/world-search/observatory/swe/frontier.lain) composes the named groups of reducers.

The [bounded delegation rule](../experiments/world-search/docs/combinators.md#bounded-delegation) attaches a deadline and one direct helper to a child-authored evidence predicate. The [validator](../experiments/world-search/observatory/swe/graph.clj) checks that the helper belongs to this plan. The [scheduler](../experiments/world-search/observatory/scheduling.lain) uses the same evidence selection for timed and untimed waits. A matching finding takes precedence over expiry. The [application](../experiments/world-search/observatory/swe/frontier.lain) prioritizes verified completion, then withdrawal, then normal dispatch.

[Dependency closure](../experiments/world-search/observatory/coordination.lain) runs in Lain. The [driver](../experiments/world-search/observatory/swe/explore.py) withdraws the selected roles, preserves check obligations, and records the observed clock for later experiments. [Decision replay](../experiments/world-search/observatory/swe/policy_replay.py) rebuilds the group and dependencies, checks the clock against plan acceptance and verifies the withdrawal sequence. [The graph](../experiments/world-search/observatory/swe/web/graph.js) shows the request to withdraw and the subsequent retirements at separate replay positions.

[The placement combinator](../experiments/world-search/observatory/scheduling.lain) constructs an ordinary and a timed reducer from the same eligibility and priority calculation. The [frontier](../experiments/world-search/observatory/swe/responses.lain) declares both. Lain selects one when it starts the fold. A timed offer carries the provider and absolute deadline only in the private decision. Public evidence retains the named provider, window duration and whether it is still waiting or expired.

[Bounded waiting](../experiments/world-search/docs/combinators.md#bounded-waiting) composes with the existing scheduling fold. The [SWE controller](../experiments/world-search/observatory/swe/responses.lain) assigns a window to the missing regression only while its owner has an outstanding call and no clean-base check is pending. The [scheduler](../experiments/world-search/observatory/scheduling.lain) compares a candidate's first recorded time with the current clock. It folds eligible deadlines into the earliest wake-up. The [driver](../experiments/world-search/observatory/swe/explore.py) reports call ownership, samples a monotonic clock and wakes the scheduler. Lain decides which work resumes and constructs the next hint. [Replay](../experiments/world-search/observatory/swe/policy_replay.py) reconstructs the active set and creation times before re-evaluating the recorded inputs. The [public trace](../experiments/world-search/observatory/swe/projection.py) exposes the role, time limit and decision. The [Timing panel](../experiments/world-search/observatory/swe/web/graph.js) measures the arrival order of the first patch and accepted regression and the interval until a check is dispatched.

[Delayed reservation](../experiments/world-search/docs/combinators.md#delayed-resource-reservation) is a team transformation. The [SWE network](../experiments/world-search/observatory/swe/prepare-team.lain) selects a one-second timer only for teams with delegation capacity, idle process capacity and a positive [reservation allowance](../experiments/world-search/observatory/swe/solve.py). The [campaign](../experiments/world-search/observatory/swe/graph_solve.py) records this allowance. The [driver](../experiments/world-search/observatory/swe/explore.py) measures each outstanding call and drains available effects before servicing the timer. The [bridge](../experiments/world-search/observatory/swe/bridge.clj) can start a [sandbox](../experiments/world-search/observatory/isolate.clj) with zero uses. No generated source enters that process before normal admission. The [first reply](../experiments/world-search/observatory/swe/graph.clj) reports use of a reserved process separately from the plan. [Replay](../experiments/world-search/observatory/swe/policy_replay.py) checks the selected timing rule against recorded events without reserving another process.

[Delegation rules](../experiments/world-search/observatory/swe/README.md#resuming-a-parent-after-delegation) let a parent choose when to spend its next model turn. [Lain predicates](../experiments/world-search/observatory/strategies.lain) run in the [isolated worker](../experiments/world-search/observatory/worker.clj). [Validated event names](../experiments/world-search/observatory/swe/graph.clj) and an optional validated deadline cross the boundary for scheduling. The [driver](../experiments/world-search/observatory/swe/explore.py) binds them to the new helpers and the current fact count. The [bridge](../experiments/world-search/observatory/swe/bridge.clj) preserves full role paths across JSON, including dependency keys. The [Lain scheduler](../experiments/world-search/observatory/scheduling.lain) selects the newest matching observation and releases the parent on matching evidence or completion of all helpers. Ordinary capacity and proof gates still apply.

The [frontier](../experiments/world-search/observatory/swe/briefing.lain) puts the triggering fact first in the [next briefing](../experiments/world-search/observatory/swe/briefings.py). The [replayer](../experiments/world-search/observatory/swe/policy_replay.py) rebuilds the rule from the selected source and checks its scope and timing. The [public projection](../experiments/world-search/observatory/swe/projection.py) links a resumption to the original shared event without exporting the observation body.

[Check and edit pairs](../experiments/world-search/observatory/swe/README.md#checking-and-editing-in-one-turn) apply the same [independent action constructor](../experiments/world-search/observatory/coordination.lain) to a clean-base operation and a foreground change. [Lain](../experiments/world-search/observatory/swe/pairs.lain) selects compatible operations, judges the base result and retains the foreground continuation. The [scheduler](../experiments/world-search/observatory/scheduling.lain) defers the owner of the unfinished check and follow-ups for candidates awaiting a prerequisite. Independent actors remain eligible. The [driver](../experiments/world-search/observatory/swe/explore.py) queues both effects under one tool budget. The [worker](../experiments/world-search/observatory/swe/solve.py) provides separate checkouts. [Replay](../experiments/world-search/observatory/swe/policy_replay.py) checks the source revision, pair, outstanding ownership, experiment identity and returned verdict before the corresponding proof receipt. The [viewer](../experiments/world-search/observatory/swe/web/graph.js) records the first patch and first verification dispatch separately.

[Independent actions](../experiments/world-search/docs/combinators.md#independent-actions) combine two admitted transitions. The [coordination rules](../experiments/world-search/observatory/coordination.lain) preserve the foreground continuation and downgrade a background wake-up to a remembered observation. The [SWE policy](../experiments/world-search/observatory/swe/pairs.lain) defines the permitted pairings and suppresses further plans by the same actor until the active one returns. The [scheduler](../experiments/world-search/observatory/scheduling.lain) distinguishes pending background work from a waiting foreground continuation. The [driver](../experiments/world-search/observatory/swe/explore.py) submits the isolated plan to the bridge and offers the other operation under the existing tool budget. [Replay](../experiments/world-search/observatory/swe/policy_replay.py) checks submissions, planner availability, outcomes, delivery and cancellation. [Timing](../experiments/world-search/observatory/swe/web/graph.js) measures the union of active spans for each activity and the time when both actions and planning are in flight.

[Isolated planning](../experiments/world-search/observatory/swe/README.md#isolated-planning-costs) starts a separate world for every proposal. The [SWE limits](../experiments/world-search/observatory/swe/responses.lain) choose how many idle processes to retain and how many times to use one. The [bridge](../experiments/world-search/observatory/swe/bridge.clj) scopes job IDs and [process handles](../experiments/world-search/observatory/isolate.clj) to a solve. Busy workers stay exclusive. The [planner](../experiments/world-search/observatory/worker.clj) samples the immutable library again before applying only the supplied observations and validated source history. The [effect boundary](../experiments/world-search/observatory/swe/graph.clj) keeps the process use count outside the proposal. [Replay](../experiments/world-search/observatory/swe/policy_replay.py) recompiles independently and fails on a worker error. The [viewer](../experiments/world-search/observatory/swe/web/graph.js) shows per-proposal elapsed time only after the outcome is visible.

[Prepared folds](../experiments/world-search/docs/combinators.md#prepared-folds) reuse a settled unary Lain network for a finite sequence of inputs. The [adapter](../experiments/world-search/search/adapter.clj) starts each item at the same immutable checkpoint with the current accumulator. The [frontier](../experiments/world-search/observatory/swe/frontier.lain) declares the permitted reducers and chooses when to run them. [Search](../experiments/world-search/observatory/exploration.lain) stops scanning at the first complete witness. [Briefings](../experiments/world-search/observatory/feedback.lain) reuse common evidence across recipients in one dispatch. The [Timing tab](../experiments/world-search/observatory/swe/web/graph.js) reconstructs overlapping activity intervals from the visible trace prefix.

[Check order proposals](../experiments/world-search/observatory/swe/README.md#learning-a-check-order) are child situations. The [isolated evaluator](../experiments/world-search/observatory/worker.clj) applies the proposed Lain network to each registered slot. A [trusted Lain comparison](../experiments/world-search/observatory/learning.lain) scores both permutations on the same completed observations. The [scheduler](../experiments/world-search/observatory/exploration.lain) uses the selected ranking to order missing checks. The [SWE policy](../experiments/world-search/observatory/swe/responses.lain) bounds attempts and decides eligibility. The [adapter](../experiments/world-search/search/adapter.clj) provides projection, exclusion, map construction and stable sorting outside the kernel.

The [effect driver](../experiments/world-search/observatory/swe/explore.py) records the current parent when compilation starts. When the result arrives, the comparison uses the latest evidence and incumbent. Winning source histories are available within that solve. Team strategies and check strategies have separate parents. [Replay](../experiments/world-search/observatory/swe/policy_replay.py) rebuilds the order from dispatched checks, worker durations and returned verdicts, then checks the planning charge against the original timestamps. The [Order tab](../experiments/world-search/observatory/swe/web/graph.js) displays estimated time per verdict alongside serial counts and actual concurrent launches.

The [worker](../experiments/world-search/observatory/swe/solve.py) measures service time including checkout and cleanup. [Two nested folds](../experiments/world-search/docs/combinators.md#estimating-time-to-a-verdict) simulate both orders at equal capacity. Lain retains a proposal when mean predicted savings exceed measured planning time. The same Lain predicate determines whether an agent sees revision instructions and whether a proposal can start. [Agent briefings](../experiments/world-search/observatory/swe/briefings.py) include individual check timings when eligible. The [projection](../experiments/world-search/observatory/swe/projection.py) exposes aggregate times and capacity for the comparison.

[Feedback networks](../experiments/world-search/observatory/feedback.lain) compose pure views over ordered observation references. The [SWE continuation](../experiments/world-search/observatory/swe/briefing.lain) uses the current candidate, refutations and remaining capacity to choose feedback and available action instructions for admitted agents. The [query adapter](../experiments/world-search/search/adapter.clj) invokes each selected static stage at most once per query from an immutable checkpoint. It rejects signals, cycles and undeclared stages. [Local completions](../experiments/world-search/observatory/swe/explore.py) enter a FIFO queue. The owner processes available results before asking Lain to allocate capacity again.

The [renderer](../experiments/world-search/observatory/swe/briefings.py) reads private bodies, includes every accepted check and marks shortened excerpts. The [worker](../experiments/world-search/observatory/swe/solve.py) checks the selected instructions and evidence after context compaction. [Replay](../experiments/world-search/observatory/swe/policy_replay.py) rebuilds them at dispatch time, before later results can arrive. The [public projection](../experiments/world-search/observatory/swe/projection.py) emits backward references to earlier sharing events, check counts and open goal names. The [Context tab](../experiments/world-search/observatory/swe/web/graph.js) follows these links without receiving prompt or observation bodies.

The [standalone exporter](../experiments/world-search/observatory/swe/controls.py) runs 21 scripted tests and uses the ordinary [sanitized graph projection](../experiments/world-search/observatory/swe/projection.py). Only exact matches against named repository fixtures can add example source to the [offline page](../experiments/world-search/observatory/swe/web/controls.html). It accepts no run path. The [shared renderer](../experiments/world-search/observatory/swe/web/graph.js) reconstructs proof goals, assignments, priority choices and held requests from the visible event prefix. It separates elapsed reservation time from active planning. A proof remains distinct from the actor supplying its evidence.

[Team selection and scheduling](../experiments/world-search/observatory/scheduling.lain) separate the number of proof goals from the workers available to satisfy them. The [SWE application](../experiments/world-search/observatory/swe/responses.lain) chooses a team and recovery assignments within the supplied model capacity. [Admission rules](../experiments/world-search/observatory/coordination.lain) check depth, width and remaining resources before and after planning. A [child ranking network](../experiments/world-search/observatory/strategies.lain) compiles to three validated numbers. The scheduler chooses the relevant phase at each decision and defers a continuation waiting on its own check. The [session adapter](../experiments/world-search/search/adapter.clj) supplies stable field sorting and ordered vector concatenation. The [effect driver](../experiments/world-search/observatory/swe/explore.py) passes named offers and capacity observations, then issues the selected effects. [Replay](../experiments/world-search/observatory/swe/policy_replay.py) checks that the rankings and recovery assignments agree with the accepted plans.

The [coordination networks](../experiments/world-search/observatory/coordination.lain) compose event rules, choose when to wake an agent and compute which dependent jobs to withdraw. The [application](../experiments/world-search/observatory/swe/responses.lain) adds the SWE action vocabulary, resource limits and evidence rules. Each isolated planner can receive numeric search observations and an explicit history of source actions. The [worker](../experiments/world-search/observatory/worker.clj) checks these inputs and rebuilds the selected strategy from the root of a fresh situation. The [decision recorder](../experiments/world-search/observatory/swe/policy_replay.py) normalizes ticket and checkpoint identities and replays the Lain decisions against the recorded effect results. The [projection](../experiments/world-search/observatory/swe/projection.py) keeps original planner source and strategy definitions out of exported files. The [observer](../experiments/world-search/observatory/swe/observe.py) offers a separate in-memory loopback mode for inspecting that code.

In [protocol 3](../experiments/world-search/observatory/swe/README.md#exploratory-search-in-protocol-3), [Lain](../experiments/world-search/observatory/exploration.lain) assesses candidates, checks DDB explanations and allocates verification work. The [SWE policy](../experiments/world-search/observatory/swe/frontier.lain) defines proof obligations, readiness and selection. [Strategy networks](../experiments/world-search/observatory/strategies.lain) experiment with revisions inside a [sandboxed planner](../experiments/world-search/observatory/worker.clj). The [effect driver](../experiments/world-search/observatory/swe/explore.py) handles actor sessions, immutable diffs and isolated commands. The following protocol 2 and fixed-pilot descriptions document the historical paths.

The [SWE worker](../experiments/world-search/observatory/swe/solve.py) treats a native tool finish as an invalid text action. It records usage, discards the action and returns format feedback within the current worker’s budget. No tool or DDB receipt is issued.

The [SWE review](../experiments/world-search/observatory/swe/review.py) links a completed watchdog unit to its evidence directory, reconciles trace usage by request ID and verifies official grade reports. The [score exporter](../experiments/world-search/observatory/swe/score.py) preserves missing grades and uses the watchdog cutoff for interrupted work. It leaves raw journals, progress files and the absence of a terminal file intact.

The [agent-authored SWE arm](../experiments/world-search/observatory/swe/README.md) starts with [decompose](../experiments/world-search/observatory/swe/architect.lain). The [isolated plan validator](../experiments/world-search/observatory/swe/graph.clj) checks ownership, dependencies and the final patch. The [search driver](../experiments/world-search/observatory/swe/graph_solve.py) delegates jobs and nested checks, replays the public probes on the patch and validates a supported join. The [graph projection](../experiments/world-search/observatory/swe/projection.py) exports controller source and metadata to the [viewer](../experiments/world-search/observatory/swe/web/graph.js).

The [SWE solve flow](../experiments/world-search/observatory/swe/solve.lain) joins a reproduction check and a patch through supported receipts. The [driver](../experiments/world-search/observatory/swe/solve.py) keeps tools in isolated Docker working copies. Its [bridge](../experiments/world-search/observatory/swe/bridge.clj) uses traced completions, current tickets and DDB repair.

The [SWE replay adapter](2026-12-24-swe-observatory.md) applies frozen patches in isolated Git indexes and checks archived grade receipts via a Lain flow per issue. The [snapshot exporter](../experiments/world-search/observatory/swe/score.py) supplies request timing, scores, branch states and counts of calls, tool results and retries. The [loopback observer](../experiments/world-search/observatory/swe/observe.py) serves the dashboard and sanitized JSON by default. The hosted dashboard optionally reads JSON from that observer in the browser.

The [observatory](../experiments/world-search/observatory/README.md) layers [source actions](../experiments/world-search/world/source.clj) over settled World checkpoints. The [isolated compiler](../experiments/world-search/observatory/sandbox.py) evaluates architect and worker networks in child worlds. The [controller](../experiments/world-search/observatory/controller.clj) composes checked ports using the existing search cursor. A [single owner](../experiments/world-search/observatory/engine.clj) submits concurrent model requests and verifies replies in graph order, keeping verifier answers and credentials outside generated code. [Semantic capture](../experiments/world-search/observatory/scene.clj), [trace selectors](../experiments/world-search/observatory/trace.clj) and [Lain view combinators](../experiments/world-search/observatory/fixtures/layout.lain) feed a standalone read-only website. See the [experiment report](2026-12-24-observatory.md) for boundaries and measurements.

In the [guided search extension](../experiments/world-search/guided/README.md), a [Lain choice](../experiments/world-search/guided/choices.lain) suspends an open port. The [host](../experiments/world-search/guided/guide.clj) sends a bounded menu to a scripted function or the opt-in [completion transport](../src/lain_harness/completion.clj). It maps one ID to a trusted scalar and resumes the original request. Lain verifies the result, explains supported failures and controls retries. World propagation and the FIFO scheduler are unchanged.

[Composable search](../experiments/world-search/docs/architecture.md) separates immutable [situations](../experiments/world-search/world/situation.lain) from [continuations](../experiments/world-search/search/continuations.lain). The [FIFO scheduler](../experiments/world-search/search/flow.clj) runs unary Lain steps, joins replayed branches and resumes checked receipts. [DDB](../experiments/world-search/search/ddb.lain) threads proofs and alternatives separately from checkpoints. [Goal inspection](../experiments/world-search/search/goals.clj) discovers declared open producers. Scripted evaluations use the same interface. No compiler or deployed harness change is required.

The [profiling harness](../experiments/world-search/benchmarks/profile/control.clj) runs the stock and Lain solvers with and without instrumentation. Lain maps and vectors pass through the normal propagator network. The [opaque collection experiment](2026-12-23-world-search-profile.md) was cancelled.

The [standalone world library](../experiments/world-search/world/primitives.clj) samples immutable compiler-2 sessions, with [lineage](../experiments/world-search/world/world.lain) and [situations](../experiments/world-search/world/situation.lain) composed in Lain. A separate [search adapter](../experiments/world-search/search/adapter.clj) connects supported contradictions to [Lain DDB](../experiments/world-search/search/ddb.lain). The editor and deployed runtime are unchanged. [Design and evidence](2026-12-23-world-search.md)

An isolated question-rooted context prototype uses a shared Lain model worker, Datomic event and dependency records, lexical bindings and TTMS observations. A session-side driver resolves model-selected evidence and delivers revision-checked fixture receipts. [Experiment and results](2026-11-26-dependency-context.md)

Reviewed 2026-11-14 against heuristic `00c1ead`. This is an implementation map; the [original proposal](lain-agent-harness-proposal.md) remains the research specification. See [status](STATUS.md) for acceptance limits.

## One Lain orchestration path

1. A Lain seed installs task, role, language documentation, capabilities, memory and output ports as lexical bindings.
2. Lain captures an environment description and constructs the request, including explicit role-tagged messages where used.
3. The existing model worker sends the request and exposes source separately from provider thinking.
4. `soul-refined.lain/runtime` creates a lexical child and connects completed model output to `incremental-compile`.
5. Admission validates completion, admits forms sequentially and records identities/receipts. A failed form retains its accepted prefix.
6. Experiment-specific Lain policies observe outputs, select subsequent phases and request bounded repairs. Host probes supply external inputs and independently evaluate outcomes.

| Responsibility | Source |
| --- | --- |
| Small runtime composition | [soul-refined.lain](../soul-refined.lain) |
| Existing model and IO | [model-refined.lain](../model-refined.lain), [model_io.clj](../src/lain_harness/model_io.clj) |
| Completed-response compilation/admission | [compiler.lain](../lib/compiler.lain), [soul_session.clj](../src/lain_harness/soul_session.clj) |
| Environment seeds | [environments](../environments/) |
| Request construction example | [catalog-common.lain](../experiments/catalog-common.lain), `stage-in` |
| Language guide and examples | [language-context.lain](../lib/language-context.lain), [guide](how-to-think-in-lain.md), [examples](how-to-think-in-lain-examples.md) |
| Immediate value/edge observation | [experiment_observation.clj](../src/lain_harness/experiment_observation.clj) |
| Catalog and source restoration | [catalog.clj](../src/lain_harness/catalog.clj), [catalog_selection.clj](../src/lain_harness/catalog_selection.clj), [source_restore.clj](../src/lain_harness/source_restore.clj) |
| Missing-output repair | [output-repair.lain](../lib/output-repair.lain) |
| Candidate semantic repair | [semantic-repair.lain](../lib/semantic-repair.lain) |
| Public extension producers | [session_publication.clj](../src/lain_harness/session_publication.clj) |

## Environment and prompt

There is no single universal prompt file. The selected seed determines the task and capabilities. The conversation seed provides the four default context/language/observation/memory cells and source history; catalog seeds add discovery, restoration and phase-specific contracts. Documentation examples are text, not preinstalled solved task networks. Details: [conversation environment](environment-conversation.md).

The current cumulative pilot deliberately uses a smaller environment: `role-cell`, `current-task`, `language-introduction-cell`, `memory-cell`, `user-output`, arithmetic/string/reference/inspection capabilities. Its isolated `retained.lain` and `fresh.lain` seeds are under the local report directory, not replacements for repository environment seeds. The corrected request has an environment-derived system message and a user message from the current-task cell, following `stage-in`. The task is currently repeated in both. See [pilot record](2026-11-14-cumulative-history-pilot.md) for exact locations and scope.

## Memory and validity

Distinguish generated source, provider thinking, delivered conversation replies, current cell values, supported observations and catalog metadata. They are not interchangeable histories. Callable reuse is checked through actual applications and declaration/environment identity; a model claiming reuse is insufficient.

Durability currently stores selected source and dependency metadata, then reconstructs fresh runtime objects. The demonstrated subset does not cover arbitrary-depth restoration, persistent suspended TTMS state, full causal provenance, or automatic safe replay of external effects.

## Repair boundaries

Missing-output repair can add connections to existing parent ports in the same child. Semantic repair uses descendant candidate environments with fresh output ports; rejected candidates stay inspectable and only an accepted candidate reaches public outputs. Current inequalities are necessary conditions, not a universal correctness proof. These experiments repair before public delivery; correction of already-delivered wrong answers is separate work.

## Scope boundaries

Keep `soul-refined.lain` small, environment seeding separate, one existing model, and scheduling/repair policy in Lain. Use public session extension/admission paths rather than pre-seeded domain cells or hand-built low-level networks. Numeric external publication has its documented public API. Kernel changes, production restarts and broad integration work require separate scope decisions. Proposal-only Xiaobao integration is not an implemented second controller.

## Experiment completion scheduling

A small [Lain scheduler](../tools/scheduler/README.md) now observes job state and selects wait/launch/wake actions through a public session extension. Its bounded host adapter performs watchdog launch and `codex queue --resume` effects. The deployed instance monitors the existing pilot; it does not replace Lain model-stage orchestration or launch another benchmark. Notification claims/receipts are durable and interrupted jobs are not automatically restarted.

### Executed shared-clock refinement

The [live-queue runtime](../tools/scheduler/live_queue/runtime.lain) now expresses queue traversal, per-task observation, `cond` alert selection, notification and acknowledgment in Lain. One clock is shared; task completion does not stop it. A public session extension supplies managed IO capabilities. A controlled real-clock run passed; durable production adapters and lifecycle work remain separate from this executable draft.

## Real queue IO and lifecycle follow-up — November 15

[The full IO run](../tools/scheduler/live_queue/FULL-RUN.md) passed using real receipt files and one Codex CLI notification. Extension replay, duplicate queue entry and a fresh owner with saved acknowledgment caused no duplicate send; closed-owner callbacks were rejected. The queued self-test event subsequently arrived in this conversation and both receipts were reviewed. The shared-clock version remains undeployed. That map-list version retains completed watchers; the disposable-session map-task implementation below supersedes the earlier proposal, but does not remove parent queue nodes.

## Disposable task scopes — November 15

[map-task runtime](../tools/scheduler/map_task/runtime.lain) maps an open Lain queue to `task:run` effects. Each effect admits [worker source](../tools/scheduler/map_task/worker.lain) through session extension into a separate owned session; Lain chooses completion/deadline, notification, acknowledgment and retirement. The [adapter](../tools/scheduler/map_task/adapter.clj) owns session creation/closure and a shared tick broadcaster. Retirement closes the child on a separate executor, removes its subscription, releases the owner, and then delivers its receipt. This uses registered source modules, not transported captured lexical closures. Duplicate active entries return `already-active`; completed identities return cached receipts. Parent graph nodes are retained. See the [contract and evidence](../tools/scheduler/map_task/README.md).

## Corrected pilot transport boundary — November 15

The corrected-2 retained arm confirms Lain-built system/user messages reach the provider (three HTTP 200 responses); later requests include earlier generated source. It does not confirm callable reuse: generated arithmetic uses separate definitions. The fresh arm failed before HTTP/source admission, likely in its idle gate. That wrapper waits outside its exception recorder, leaving a diagnostic gap; the runner can exit 0 after recording an arm's exit 1. These are experiment-adapter limitations, not established heuristic/kernel faults. See the [dated pilot review](2026-11-14-cumulative-history-pilot.md).

### Plural operator name and parent GC boundary

The public operator is now [`map-tasks`](../tools/scheduler/map_task/runtime.lain).
This symbol-only rename does not change the measured child cleanup behavior or
add parent-entry GC; previous tests used the singular name. Code review found
whole-session retirement/replacement but no public selective graph deletion API.
Complete per-task reclamation requires changing ownership so parent per-task nodes
are disposable too, or a runtime scope-removal facility. Whole-parent replacement
would retire its clock and active effects, so it was not substituted silently.
Kernel remains unchanged; no deployment or new JVM run.

## Disk-backed map-tasks effect — November 15

The [disk-backed implementation](../tools/scheduler/disk_tasks/README.md) supersedes
the map-list prototype. One managed parent effect admits bounded child sessions
from a disk queue; Lain workers choose completion/deadline, notification and
acknowledgment. An acknowledged completion record is synced to disk before the
child is retired. Completed identities are checked on disk, not accumulated in a
RAM index or parent result cell. The queue producer is a capability, not per-task
parent source extension. Public session APIs only; kernel unchanged.

Final controlled test on runtime `3c3f643`: 10 completed tasks, parent unchanged at
595 graph nodes and 2 effect receipts, zero live sampled weak owners/networks.
A concurrent waiting task did not block a deadline alert. Fresh-owner completed
replay was suppressed; unfinished disk records were not automatically restarted.
Injected persistence failure retained the active task. Format/lint: 0 errors and
0 warnings. Guarded combined job exited 0, 50.240 s wall, 48.698 s CPU, 288.9 MiB
peak. Evidence: `/home/lain/reports/heuristic-scheduler-20261115/disk-tasks-2/`.

This is controlled IO, not real notification integration or deployment. Remaining
gates: real durable notification adapter; process-kill/restart and reconciliation
tests; coordinated multiprocess producers; queue fairness and disk retention;
long-lived active-task growth and sustained-load measurements. Directory iteration
is not FIFO, concurrency defaults to four, diagnostics retain 16 samples. No claim
of whole-JVM bounded memory or exactly-once external delivery.

## Production replacement — November 15

The [single-writer disk scheduler](../tools/scheduler/disk_tasks/README.md) now has
real notification integration and deployment acceptance tests. Producers submit
immutable inbox requests; one effect executor owns queue changes. Priority then
admission-time ordering is explicit. Lain workers renew after 900 seconds, keeping
notification claims on disk and leaving the shared clock alive. Completed records
are intentionally retained, not deleted; six tasks measured 3,024 logical bytes
for archive plus replay records (504 bytes/task; 8 KiB/task filesystem allocation).

Tests passed: ten producer processes yielded six unique ordered deliveries; fresh
processes suppressed completed replay; SIGKILL during a synthetic send quarantined
the task; explicit operator-confirmed reconciliation completed it without resend.
Two controlled renewals produced one eventual alert. Parent remained 595 nodes /
2 receipts, and sampled retired networks were collected. Python Ruff and Clojure
format/lint passed. One real Codex smoke queued message
`01a1dcb9-aba0-75c3-8f00-1378658ae815` with exit 0 and no warning, persisted the result
and retired the child. The queued self-test subsequently arrived in this conversation and its recorded result was reviewed. This confirms delivery and follow-up in this thread, not disconnected-client or daemon-restart recovery.

The replacement service uses the same name, `heuristic-experiment-scheduler.service`,
with config `/home/lain/.local/state/lain-scheduler/config.json`. It monitors only;
no experiment-launch capability. The previous pilot is finished and not requeued.
Deployment health/result and backup unit are under
`/home/lain/reports/heuristic-scheduler-20261115/deployment/`. Read its result.json
for confirmed service state; pre-deployment historical sections above are superseded.

Remaining operational boundaries: ambiguous external delivery still needs verified
operator evidence; finite tests do not prove lifetime reliability or power-loss
behavior; priority can starve low-priority work; large backlogs and slow IO add
latency. Disk records deliberately grow. No kernel changes, commits or pushes.

## Lain ingress and separate observers — November 15

[The reactive scheduler](../tools/scheduler/reactive_scheduler/README.md) adds actual
`receive-tasks` and `observe-scheduler` networks while reusing the task runner.
New commands are versioned values from `inbox:subscribe`; Lain connects them to
`queue:enqueue`, then its admission receipt to `inbox:acknowledge`. Native runner
polling no longer reads/admit the inbox. The write effect waits for the exclusive
runner lease. `map-tasks` still selects the registered `:watch-task` Lain module;
it is not an arbitrary closure-taking operator.

Independent queue/runtime observation streams connect to `log:append`. Logs are
immutable JSON event files under `/home/lain/.local/state/lain-scheduler/queue/log/`.
A compiled negative control kept a request untouched without ingress; adding the
network admitted it. Attaching observers later drained prior events. An injected
sink failure did not stop a task. Command replay and duplicate-runner rejection
passed. The real smoke logged runtime-start, queue-admission, worker-create and
worker-retire, and queued one Codex message without warnings.

Retention is explicit: ten further tasks kept the warmed graph at 1459 nodes but
raised receipts from 11 to 61. Post-GC heap grew about 0.5 MB in this short controlled
run (not a long-run slope); serialized network growth was about 0.85 MB. Per user
preference, this small live history and disk records are retained; no bounded-parent
history claim. Observer failure retains the event until restart. Worker renewal,
priority among admitted tasks, durable replay and manual ambiguity reconciliation
remain unchanged.

Evidence: `/home/lain/reports/heuristic-scheduler-20261115/ingress-final/`,
`ingress-lease/`, `ingress-real/`. Formatting/lint, concurrent producers, fresh-process
replay and crash/reconciliation checks passed. Deployment health/rollback is in
`ingress-deployment/`; the previous disk scheduler is preserved. No experiment
launch/restart, kernel change, commit or push.

The ingress self-test event subsequently arrived in this conversation. Its successful receipt and four observer events were reviewed; production status showed an advancing clock, zero active tasks, and no scheduler/observer errors. This confirms follow-up delivery in this thread, not universal recovery guarantees. No experiments were launched or restarted.

## Fresh-only pilot follow-up — 2026-11-15T06:24:49.404387+00:00

The user authorized one fresh-arm rerun using the same corrected seed and settings.
It was registered as `lain-test-b0893239ea334e73b58ff95b0552ca6c.service`. The initial
idle-wait checkpoint is superseded by the completed terminal review below.
Per-call idle timeout is six hours instead of fifteen minutes; a separate copied
probe driver allows nineteen hours for the arm, preserving the ten-minute HTTP
timeout and all generation settings. The wrapper now records full exceptions from
both idle wait and transport. The harness/seeds remain byte-identical to corrected-2.

Retained will not be rerun: its historical 3/3 correct result is the comparison arm.
It produced no reusable callable; q1/q2 constructed separate networks, so cumulative
reuse is not yet shown. Evidence and automatic side-by-side report:
`/home/lain/reports/heuristic-cumulative-20261114/fresh-rerun-20261115/`.
The deployed Lain scheduler watches the terminal receipt. No automatic retry,
watchdog reset, kernel/heuristic implementation change, commit or push.

## Fresh-only pilot terminal review — November 15

The single authorized fresh rerun completed: three HTTP 200 responses with `stop`,
three admitted results, answers 3611 / 89 / UNKNOWN, 3/3 correct, zero reusable
callables, clean owner closure. Historical corrected-2 retained also had 3/3 correct
and zero reusable callables; it was not rerun. Retained q1/q2 built separate networks.
Thus correctness is demonstrated for both arms, but cumulative callable reuse and
a retained-history benefit are **not** demonstrated. The earlier fresh failure
remains a separate no-call attempt.

Seed/harness hashes and recorded generation settings were independently verified
unchanged. Six-hour idle limits and full exception capture were installed; no
exception occurred. Job receipt: exit 0, not interrupted, 12 min 19.995 s wall,
56.279 s client CPU, 432.5 MiB peak client memory. These exclude server resources;
noncontemporaneous arm timings are not a performance comparison.

Side-by-side report:
`/home/lain/reports/heuristic-cumulative-20261114/fresh-rerun-20261115/RESULTS.md`.
The scheduler delivered the terminal event and receipts were reviewed. No additional
attempt, restart, kernel change, commit or push. Next scientific question is whether
a task/context elicits a reusable abstraction; no new experiment is authorized here.


## Staged cumulative pilot — November 15

The isolated staged pilot binds phase, stage-guide, analysis-record and generalization-record into each environment snapshot. Lain gates successive requests using the existing print-shop plan validator. Only qN implementation replies enter the unchanged runtime. The host records calls and checks outcomes; it does not choose phases or answers. Evidence and executable Lain: [/home/lain/reports/heuristic-cumulative-20261114/staged-20261115](/home/lain/reports/heuristic-cumulative-20261114/staged-20261115/README.md).


## Staged pilot terminal review — November 15

Observed Lain phase gating rejected non-plan responses before admission. The implementation phase was supplied the generalization record, but the real model emitted direct arithmetic instead of its proposed callable. Format validation does not enforce plan-to-code consistency. Failure-path observer currently omits partial answer/topology snapshots. See [reviewed evidence](/home/lain/reports/heuristic-cumulative-20261114/staged-20261115/RESULTS.md). Prior running checkpoints are superseded.


## Print-shop scale campaign — November 16

Scale experiment preserves the successful historical Lain stage policy, main runtime and model unchanged, on a clean 2773dff runtime export. Retained uses five-question episodes; fresh uses one independent session per matched question. The host only publishes questions and records observations; Lain chooses phases and bounded repairs. This measures five-question reuse repeatability, not one continuously growing 150-question context. [Frozen plan and evidence](/home/lain/reports/heuristic-printshop-scale-20261116/PLAN.md).


### Scale launch checkpoint — November 16

Launch review verified frozen driver/case hashes and clean control closure. Lain stage/repair orchestration remains the historical version. Real retained sessions span five questions; fresh sessions one matched question. Host scheduling changes no model answer or phase decision. [Evidence](/home/lain/reports/heuristic-printshop-scale-20261116/CHECKPOINT.md). Earlier prepared/control-running checkpoints are superseded.


## Print-shop scale terminal review — November 16

Real scale evidence verifies recurring reuse at five-question horizon using declaration/captured-environment identity, stable reference and new applications. It does not establish 150-question accumulated memory or an accuracy benefit. Printed internal runtime symbols can make diagnostic evidence unreadable by the offline EDN evaluator; this stopped the campaign without modifying kernel. [Reviewed report](/home/lain/reports/heuristic-printshop-scale-20261116/RESULTS.md).


## Pi model extension — November 16

Pi backend lives in pi_session.clj + SDK subprocess bridge; same model-refined.lain and main Lain runtime. Lain retains phase/admission/repair ownership, Pi has only a scoped bounded inspection tool loop. No shell, hidden persistent history, compaction or second source compiler. See [implementation and evidence](2026-11-16-pi-model-extension.md).


## Pi comparison terminal review — November 17

Same model-refined.lain/main orchestration identity verified in terminal artifacts. Pi inspection loop ran successfully (two scoped sessions, five provider calls, six tools). Existing Lain plan validator rejected the raw provider decision string and stopped before source admission; implementation-only repair policy did not cover this planning error. [Full evidence](/home/lain/reports/heuristic-pi-20261116/RESULTS.md). Previous running checkpoints are superseded.

## Queryable context draft — November 17

[Implementation checkpoint](2026-11-17-queryable-context.md): new session extensions
add immutable evidence, evidence-backed claims, paginated catalog queries and
bounded topology observation to the existing Datomic catalog. Storage effects
dispatch after commit. This is an unverified foundation, not an integrated context
cycle; model/runtime composition remains unchanged. Lain policy, tokenizer budget
enforcement, environment examples and matched Qwen trials remain outstanding.

The draft above is superseded by the implemented composition in
[context-policy.lain](../lib/context-policy.lain), composed with unchanged
`soul-refined.lain` / `model-refined.lain`. Request preparation archives the
packet, then measures it through the serving tokenizer adapter; execution is a
separate network selected in Lain only within the input budget. One-time receipt
and completed-stage snapshots prevent historical supports from delaying later
field projections. Task-boundary evidence selection, bounded retrieval, stage
correction and indexing remain Lain relationships. Native adapters own only
storage, inspection, measurement, independent validation and transport.
[Environment](../environments/context.lain) documents capabilities and individual
operations; [trial driver](../tools/probe_context.clj) provides inputs and measures
outcomes, not retrieval selection. Full-cycle acceptance is still pending.

The shared model has a single temporal ingress in
[experiments/context.lain](../experiments/context.lain). Per-attempt runtime
request ports publish into it; completed-response compilation still belongs to
the main runtime. This avoids conflicting producers when later attempts send
requests. The focused complete task/index check passes.

The current full-history control serializes task/source, selected evidence and
diagnostic transcripts (including indexing/corrections) into `working-evidence`
under `:history`; indexed tasks receive an empty history and the broad paginated
overview. Both use the same fresh capability environment and live catalog access.
This is a strict uncompressed-history control, not an optimized chat-history
representation. Source remains outside prompts unless selected or supplied by
that control. The real pilot exposed both retrieval-contract failures and
full-history overflow; see the dated report before interpreting performance.

## Queryable context final boundary — November 17

The candidate is implemented and its controlled contracts pass, but the real pilot
fails the acceptance gate ([report](2026-11-17-queryable-context.md)). The final
[driver](../tools/probe_context.clj) persists catalog operations as they occur and
archives terminal host failures; [offline reconciliation](../tools/recover_context.clj)
reads retained evidence without restoring live references. [Reuse analysis](../tools/report_context.clj)
compares application identities, declaration and captured environment inside each
condition's session and checks a graph connection to that task's delivered output.
It excludes earlier applications that only influence later orchestration gates.

Core Lain/model/runtime/capability sources match across all experimental conditions.
Historical costs, failed attempts and superseded observations remain available.
The architecture makes no promise of bounded live-graph memory, suspended-state
resumption, or successful automatic recovery from arbitrary dynamic application
errors. No kernel or deployed service change was made.

## Context prompt repair — November 18

See [repair and verification](2026-11-18-context-prompt-repair.md). Prompt feedback,
history wording and operation examples were corrected. Focused checks passed
(16 tests / 67 assertions, plus 1 test / 4 assertions after stronger reuse wording).
The first Qwen diagnostic retrieved omitted source and delivered $533.30 with a
valid index but rebuilt arithmetic. The second exhausted retrieval; no callable
reuse is demonstrated. Full acceptance and performance benefit remain unproved.
Remaining work: explicit retrieval allowance in the model environment, reliable
retention of agent-selected evidence, query/index contract compliance, and late
application-error containment through public session surfaces. Then repeat the
matched sequence; LifelongAgentBench remains paused.

The [planner delegation pilot](2026-11-21-planner-delegation.md) uses two optional Lain assignment ports, separate model workers and lexical children, callable outputs and premise-supported invoice checks. The planner dispatches by publishing a job. Lain gates execution on source admission.

In the question-rooted prototype, a Datomic dependency record carries a typed relation, target event reference and stored English description. Both the recognition index and the composed evidence packet expose these records. [Implementation](../experiments/dependency-context/probe.clj)
