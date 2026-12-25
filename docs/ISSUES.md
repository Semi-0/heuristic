# Remaining issues and limits

The [completed slot comparison](2026-12-25-flash-slots.md#final-results) covers three projects repeated twice. One trial was restarted after a thermal stop and cooling was added between second-pass trials. The selected files passed much earlier than the handoff on one eight-slot run, while a different public pass failed independent grading. The tradeoff between prompt handoff and correctness remains open.

The [Flash comparison](2026-12-25-flash-ddb.md#diagnostic-choices-and-feedback) showed that adaptive returned early on 22 failures but evaluated 16 more candidates and issued 77 more requests. On the second Snailfish assignment 667 s elapsed after the winning bytes passed public tests. On the first, public checks missed a faulty solution. Three tasks repeated twice with ten fixed predictions leave agent-authored strategy selection untested.

The [three-task Flash comparison](2026-12-25-swe-observatory.md#final-results-for-graph-mo4de0nm) has two shared successes. SymPy accounts for 70.7% of the time saved. The historical agent had no explicit reply cap, three of its replies exceeded the current cap and the new solver used concurrent agents. Four retired requests have no token counts. The agents ran parallel trials and Sphinx showed a selective backjump, but no live agent invoked the adaptive hypothesis selector. The result cannot attribute the measured gain to any one change.

[Planner callbacks](2026-12-25-swe-observatory.md#planner-library-scopes) still cost about ten seconds together in each warm case. The first reading took 6.60–7.01 seconds to trigger another measurement. This is one ordered pair of scripted passes. It cannot establish a live speedup or predict whether a model will make fewer calls. [The historical Django slowdown](2026-12-24-swe-observatory.md#where-the-historical-time-went) was dominated by time during model requests.

[Question selection](2026-12-25-swe-observatory.md#choosing-the-next-measurement) avoided one diagnostic in four scripted cases. Each next launch took 8.97–9.47 seconds from the first shared reading. For cheap probes, planning can cost more than an extra probe. Minimizing survivors assumes that at least one hypothesis explains the observation. It ignores tool latency unless the preference network accounts for it. The general selector needs a declared binding per offer. The binary selector needs a row of forecasts and two known answers. A live author's ability to supply useful predictions, repair alternatives and cost estimates remains unmeasured.

[Seven diagnosis controls](2026-12-25-swe-observatory.md#screening-competing-hypotheses) used a scripted author, preselected measurements and controlled publication order. A surviving explanation may still be wrong. [One such repair](/home/lain/reports/lain-swe-observatory/adaptive-diagnosis-2026-12-25/final.html#misleading-reading/learn-2) failed independent verification. Screening may spend more time than it saves on a small task. A published trace is limited to twelve initial candidates and eight visible inputs. Checking trace shape alone cannot detect a reversed result that still has the expected width. Private policy replay caught that alteration. Live hypothesis quality, cost and resolution remain unmeasured.

[A queued fallback](2026-12-25-swe-observatory.md#queuing-a-fallback-on-evidence) requires the operation in advance. Admission spends an actor, trial and one-use grant even when a rival wins. The time from trial publication to refutation includes scheduling. It may predict a rival's completion poorly. The local pairs held the competitor until cancellation, and one slow first dispatch increased the wall-time difference. Autonomous policy choice, net benefit over many tasks and the historical speed target remain open.

The [continued watch controls](2026-12-25-swe-observatory.md#continuing-an-earlier-watch) deliberately release one verdict during or after planning. Waiting for the rival can eliminate a trial but can also delay a necessary repair. A wake delivers at most eight selected observations. The cursor excludes previously published facts and cannot recover omitted rows. The author still has to filter unrelated rows and allow for expiry or settlement. These controls cover one held verifier per case. More general scheduling under load and the cost of the longer guide remain open.

[Concurrent learning](2026-12-25-swe-observatory.md#learning-from-competing-edits) saved wall time in two local pairs, but from the last refutation the combined trial started 0.45 s later on average. Two other cases started extra work that lost to an original proposal. Measure wasted work and cancellation costs under realistic load. The callback sees only its current briefing, which can include earlier facts or omit older ones. A strategy must scope its view to the appropriate sources and capacity. This example starts two fixed edits and has one preauthorized combined operation. Autonomous generation, live tool latency and general SWE speed remain unmeasured.

In the [recursive repair controls](2026-12-25-swe-observatory.md#timings-including-planning) only the five-plan path opens a second worker. The measured difference includes both fewer planning steps and worker recycling. Each path has just two comparable scripted cases. Live model latency, strategy authorship and success on SWE tasks remain unmeasured for this change. A valid citation can point to an unrelated observation. Replay detects a change from what the policy selected, while independent verification remains necessary to catch an incorrect policy. Each wrapper spends two of the [worker's 16 portable actions](../experiments/world-search/observatory/worker.clj).

In the [shared observation control](2026-12-25-swe-observatory.md), one reading fits two distinct faults. A prediction can be wrong even when both policies agree. The independent clean check caught that case. The example uses scripted source, one scalar per instrument and predetermined commands. A network that closes over child cells must receive further inputs in that child. Only portable source actions can be retained across requests. The cost of the new guide and actual strategy authoring with a live model remains unmeasured.

[One-author preparation](2026-12-24-swe-observatory.md#preparing-a-planner-for-one-author) can spend CPU and memory on a process the solver never uses. The one-second threshold comes from the existing team policy. Its tradeoff depends on actual model latency, frequency of tool plans and resource contention. Graph time from reservation to submission includes idle time. A process prepared in advance can still be starting when a plan arrives. These local checks have no provider measurements or official SWE grades.

The [single-author repair](2026-12-24-swe-observatory.md#one-solver-with-a-conditional-tool-graph) used an intentionally wrong edit and a prewritten correct alternative. In warm local pairs an immediate second reply made direct trials 3.33 s faster. A five-second wait made the saved network 1.49 s faster. The scripted driver does not price the extra generation needed to write Lain or test whether the model supplies a usable repair. The initial isolated plan took 2.67 s with the trusted session warm. The effect of overlapping a realistic regression with this work remains unknown. Evidence for faster verified SWE solutions and preserved resolution still requires separate authorization for matched measurements.

[Independent callback admission](2026-12-24-swe-observatory.md#running-saved-networks-while-model-slots-are-full) saved 5.63 s with a deliberately delayed reviewer and added 0.23 s with spare capacity. The effect requires a ready network, an available planner and relevant work to perform. These two pairs per condition cannot establish the incidence or net benefit in real tasks. The [local-cell fix](../experiments/world-search/observatory/capacity.lain) covers the new scheduling networks. When composing other libraries in a shared session, a local definition that coincides with a caller's binding may still interfere.

The [timed follow-up](2026-12-24-swe-observatory.md#choosing-who-repairs-a-failed-edit) uses two previous intervals. An immediate scripted reply took 569 ms to reach the scheduler in a cold control. The interval includes polling and contention. Later responses, worker availability and callback complexity can differ. The author chooses the margin. Its value has not been calibrated on real inference or other repairs.

[A second Lain wake](2026-12-24-swe-observatory.md#reacting-to-a-refutation-with-a-saved-network) saved a request but cost 0.54 s with an immediate scripted response. The example grants the correction in advance. It tests recovery when the agent knows an alternative. It does not measure how often a model can predict that alternative or the extra cost of authoring it. Only one checkpoint stays live per worker. Rebuilding longer histories adds work and shares the normal worker timeout. The historical SWE speed and resolution targets remain open.

[Compiled planners](2026-12-24-swe-observatory.md#starting-planners-with-read-only-compiler-classes) added 0.31 s before the first cold request on average. A solve without an isolated plan pays the opening cost and may get no benefit. The manager uses about 31 MiB of temporary storage per interpreter and abrupt process termination can leave files behind. The six scripted pairs cover one edit and effectively zero model latency. The [historical gap](2026-12-24-swe-observatory.md#where-the-historical-time-went) was dominated by excess model work.

[Linked scopes](2026-12-24-swe-observatory.md#linking-the-controller-in-separate-scopes) reduced cold start on one scripted edit. Warm policy time increased by 22 ms on average, and sandbox startup still accounted for 3.87 s of the 5.66 s warm planning interval. A linked session with a live port extension can fail direct `session/rerun` because its parent frame is missing during reconstruction. [Rerun the base and relink](../experiments/world-search/docs/execution.md#linking-lain-modules) for that case. No kernel changes. Existing single-source sessions keep their own lifecycle.

[Reusing declarations](2026-12-24-swe-observatory.md#reusing-proof-declarations-in-a-private-interpreter) saved about two seconds on repeated local searches. The first delegated search in a fresh interpreter still took 81.34 s. Sequential searches in the private interpreter can share internal compiler session and run IDs. Use scoped tickets and checkpoints for proof identity. No cross-process reuse or reuse of a sampled World has been tested. Short scripted replies cannot establish a change to model time, resolution rate or the historical comparison.

The [shorter instructions](2026-12-24-swe-observatory.md#selecting-instructions-in-lain) cost 310 ms more to verify the scripted Git edit on average. The two versions also use different Lain expressions for the same decision. We cannot assign that difference entirely to guide selection. A scripted reply cannot establish that a model understands the shorter syntax, chooses fewer calls, reasons faster or preserves the resolution rate. Both versions use a supplied correction. The test only decides when to use it.

The [trial exit rule](2026-12-24-swe-observatory.md#waiting-for-a-trial-exit) relies on a meaningful command status and a prepared alternative. A setup error can also exit 1. A callback sees at most eight selected observations, including the trigger when there is one. A timeout or settlement can have no matching result. Inspect the kind, source and status before choosing a repair. In the scripted task the correction command is supplied in advance. The independent clean-base and candidate checks remain essential. Time saved on a live model, the quality of agent-authored conditions and correctness on real issues are unknown.

The [prepared library](2026-12-24-swe-observatory.md#measuring-planner-startup) used about 707 ms of wall time inside the reservation. Its benefit depends on a long enough wait and a subsequent split or revision. It can consume CPU for a worker that is never used. The four warm pairs held a scripted reply for 6.5 seconds and observed no provider latency distribution. Immediate submissions still pay for an unreserved worker. The recorded phase times locate elapsed waits and evaluation. They cannot establish CPU consumption or a live SWE speedup.

The [one-shot continuation](2026-12-24-swe-observatory.md#resuming-an-agent-authored-lain-network) saved a scripted request but added 118 ms on average across four warm pairs. The first planning interval increased by 301 ms. It includes startup and admission, so the specific cause is still open. One pure declaration can be cached per isolated worker. A miss reconstructs the original declaration, and a busy agent queue can defer invocation. Reports expose selected event metadata only. Whether a live agent can predict the right follow-up and amortize planning remains unmeasured.

The [tool assignment controls](2026-12-24-swe-observatory.md#assigning-tool-jobs-in-lain) give the agent exact operations. They test when to spend a model request and whether the first result reaches the right consumer. They cannot establish whether a live model will discover a useful command or choose the right organization. A fast observation may be wrong. The adaptive example compares publication times on one problem and ignores solution quality in that comparison. Verification remains mandatory. A tool gets the submitting actor's frozen diff. A later prerequisite gates launch and cannot change that input. Deadline behavior and interruption of a live container remain untested here.

The [repair delay](2026-12-24-swe-observatory.md#deferring-repair-during-competing-verification) is an uncalibrated 1,500 ms from the first refutation. A busy OpenSession can process the next result later. One first-use decision took 3.869 seconds. When the rival stalls, a repair can be delayed. The local Git test deliberately releases a passing result after 650 ms. Saving a scripted call alone did not improve elapsed time. The observed warm improvement followed a separate change to check selection. There is no estimate of performance with real inference.

The [routing change](2026-12-24-swe-observatory.md#reducing-the-cost-of-a-routing-experiment) reduced the cost of the same three scripted plans. The warm solve still spent 4.730 seconds on the first split. A split's cost is available only after acceptance. The previous cost can be a poor estimate for a different plan or a different sandbox. The demonstration deliberately switches on a 31 ms lead and spends 1,084 ms doing so. It does not show that learning this rule paid for itself. The [historical gap](2026-12-24-swe-observatory.md#where-the-historical-time-went) was mostly additional time with models active.

[Observed routing](2026-12-24-swe-observatory.md#learning-a-route-from-observed-events) tests the facts selected for one briefing, at most eight. Publication times include owner processing. The agent chooses what to compare and the margin for changing policy. A small lead can cost much more to learn than it saves. A missing observation can mean the item fell outside the selected history. A cited pair cannot establish future latency, causal benefit or proof of a fix. The historical speed and resolution targets remain unmet.

[Alternative providers](2026-12-24-swe-observatory.md#starting-on-either-diagnosis) supersede the single-sibling limit in the earlier dependency controls. The three-job split permits at most two suppliers for one job. Both share the same predicate. The newest match can be incomplete or wrong. A losing supplier can still contribute independently and may consume capacity until withdrawn or until verification. One scripted five-second delay and a known useful second diagnosis do not predict the number of model requests or the resolution rate on unseen issues.

[Sharing and checking together](2026-12-24-swe-observatory.md#sharing-a-finding-while-checking-it) saved one scripted request. The warm end-to-end means differed by about a millisecond and the ordering reversed between pairs. A quicker delivery after publication can still put a peer's first request later relative to session start. Scripted replies cannot establish how often a model would combine operations or use the diagnosis correctly. The controlled workflow includes a fresh child interpreter on every issue. Its cost distribution differs from [historical Django](2026-12-24-swe-observatory.md#where-the-historical-time-went).

[Closing on a passing check](2026-12-24-swe-observatory.md#closing-the-goal-on-a-passing-check) addresses the unnecessary sibling processing in the earlier fixture below. In the new trace, the admitted pass took 0.115 seconds to reach the join. The passing result had already waited 1.132 seconds for admission. The first judgment also cost more in this cold trace. Selection still waits for prerequisite evidence and owner processing. A superseded check is outside the proof and its process can still need cleanup. Neither trace estimates provider latency or the effect on official resolution.

[Competing provisional checks](2026-12-24-swe-observatory.md#checking-competing-patches-before-the-regression-settles) can spend two checkouts on an unusable probe. One group at a time shares the same prerequisite. The owner processes completed replies serially. In one scripted Git trace 1.962 seconds elapsed between recording the passing patch observation and the supported join. This included processing its sibling's failed check. The test deliberately synchronized three checkouts and used a scripted reply. It proves overlap and selection under that ordering. Provider latency, checkout contention, official resolution and net speed at matched resources remain unmeasured.

[Incremental interaction repair](2026-12-24-observatory.md#checking-public-interactions-as-results-arrive) supersedes the [earlier wait for all local jobs](2026-12-24-observatory.md#repairing-an-interaction-in-an-open-session) for new standalone tasks with declared public checks. Each owner still checks and commits one result at a time. The first implementation request took 11.813 seconds in one scripted trace. Planning, compilation and receipt processing all contributed to elapsed time. The caller must list only lexically stable steps for reuse. A proof refutes a combination, so the first selected producer may be innocent. The default chooser prefers a different participant when the same combination recurs. New text with equivalent behavior can still repeat a failure. A terminal failure still stops the search. No SWE speed or resolution improvement has been established.

The [session observer](../experiments/world-search/docs/execution.md#attaching-to-a-running-team) runs in the owner's JVM. Its registration and release are synchronous and trusted. A blocking callback can delay dispatch or shutdown. Only the optional editor integration uses the editor service. Standalone replay reads recorded events.

[Three competing authors](2026-12-24-observatory.md#competing-for-the-same-output) share one contract in standalone searches. The first locally verified implementation displaces its siblings. A missed condition in that contract can still cause integrated verification to stop. A running remote request may consume tokens after the owner has withdrawn its ticket. A queued answer that turns out to be wrong can delay a repair. In the scripted example 10.570 seconds elapsed before the first implementation request. Authoring, validation, compilation and dispatch all contribute. The historical SWE comparison is unchanged.

[Filtering declarations for outer capture](2026-12-24-observatory.md#timing-the-outer-projection) cut capture time on one graph. The original observation below of 3.854 seconds concerned a different job graph. Other graph sizes, deep child views and provider workloads remain unmeasured.

[Completion notifications](2026-12-24-observatory.md#release-on-verified-dependencies) removed a standalone batch barrier. Verification still serializes on a single owner and isolated compiler. One scripted reply waited 272 ms after the worker finished. The first job launched 9.287 seconds after the journal clock started and scene capture still cost 3.854 seconds in total. The tests force a particular order. They do not measure a live speedup. The trusted controller still enforces limits, validates the graph and effects, handles invalid-source corrections and checks held-out results. Isolated agents can supply bounded scheduling data. They cannot inject arbitrary closures into the supervising process.

The [SWE verifier correction](2026-12-24-swe-observatory.md#closing-a-probe-and-releasing-its-world) stopped repeated policy replay from retaining closed worlds through an incidental contradiction. The kernel's contradiction handler still dispatches on the environment. Four stable replays do not establish bounded memory for other workloads. The initial combined Python check lost protocol framing during JVM diagnosis. Five separate processes passed, followed by six focused cases after the correction.

An [open search](2026-12-24-swe-observatory.md#ddb-in-an-open-session) can share its existing compiler owner with a local editor in the same JVM. A separate editor process cannot discover the private SWE subprocess by ID alone. The tests exercise the command handler, leaving browser discovery and cross-process transport unverified. Connected feedback retains prior version tokens for the run. The memory cost of long histories and the performance impact of preparing a fresh owner per solve remain unmeasured.

The [early dependency controls](2026-12-24-swe-observatory.md#starting-a-job-before-its-provider-finishes) release work on a named event kind. A matching finding can still be wrong or incomplete. Each job has one optional sibling trigger and any ordinary prerequisites allowed by the local graph limits. It may still wait if no event arrives and the source never yields. Existing parent deadlines can withdraw stalled helpers. Both warm comparisons used a scripted five-second delay and five model requests. The extra isolated planning cost was 1.689 and 2.287 seconds. No live result establishes a net benefit.

The [historical timeline](2026-12-24-swe-observatory.md#where-the-historical-time-went) attributes 88.3% of the Django wall-time difference to additional time with a model call active. Reducing policy initialization alone cannot close that gap. The mapper held up both the draft and the probe. The draft's longest wait for consumption overlapped work by the child team. The archived clocks do not isolate inference from server queues. Historical completions also exceeded the new cap. Only one issue has matched success.

[Reply timing](2026-12-24-swe-observatory.md#selecting-the-relevant-response-in-lain) separates finished work awaiting a poll from processing inside a batch. It cannot observe canceled replies without a consumed response. Local and remote completion queues still have separate clocks. A newly submitted scripted request often waited about 51 ms until the next poll. Compiling a previously unused paired stage still affected the first warm comparison.

The [opening lookup](2026-12-24-swe-observatory.md#opening-context-from-the-clean-git-tree) supplied no location for the archived Sphinx issue. The SymPy scan hit a limit. Python lexical matches can miss causes, include unrelated code or add prompt cost. Roles created after opening receive no new selection from this library. A scripted solver that uses the source immediately still took 137 ms longer to verify in the single warm pair. First dispatch took 5.744 seconds with a cold interpreter. No live result measures relevance, the token tradeoff or repeated latency.

The [scripted cancellation pair](2026-12-24-swe-observatory.md#what-selective-cancellation-changed) freed both workers early but still finished 63 ms behind fixed order. The first strategy comparison on the reused interpreter cost 1.674 seconds. The next cost 0.507 seconds. Strategy and order of execution vary together. Neither that difference nor local shutdown time predicts performance on a real model or repository.

[Check cancellation](2026-12-24-swe-observatory.md#stopping-checks-on-a-refuted-candidate) acts on the pending checks of an already refuted candidate. A checkout copy can finish before another cancellation point. An uncooperative operation can occupy its slot through cleanup. A result already consumed before the decision remains evidence. Discarding later results reduces the complete histories available for ranking experiments. The local controls exercise the stop signal, race handling and capacity accounting with simulated tools. Container start and removal times under live load remain unmeasured.

In the [warmed scripted pair](2026-12-24-swe-observatory.md#how-much-time-the-earlier-failure-saved), the adaptive arm started verification of the third edit 3.179 seconds later, almost consuming the 3.226 seconds saved on the next repair request. Its total policy and planner times were higher. Two checks of rejected work lacked a verdict at the join and local shutdown took a further 1.119 seconds. The source of the timing variation remains uncertain with one warmed pair.

[Adaptive verification](2026-12-24-swe-observatory.md#ordering-checks-after-the-failure-moves) observes the most recent supported failure across the solve. Concurrent unrelated work can make that signal irrelevant. A table for twelve checks requires 156 isolated evaluations. Complete historical cases can be scarce once early rejection works. Policies receive no credit for skipping an unmeasured check, and a good historical score can still transfer poorly. The comparison charges measured planning, while additional policy time and resource contention remain end-to-end costs. A fast join can also leave local workers draining.

[Private command reuse](2026-12-24-swe-observatory.md#reusing-a-private-diagnostic) saves text only when an agent chooses the reference. An exit of 1 can reflect setup trouble, an import error or an unrelated failure. Clean checks establish exit behavior, while regression quality still needs review. The one-request window bounds added context and can expire before an agent recognizes the value of an earlier test. Byte counts on archived data cannot establish uptake, latency, cost in tokens or an earlier verified join.

[Parallel verification](2026-12-24-swe-observatory.md#checking-a-patch-before-the-regression-is-established) only helps once a patch and a runnable probe exist. A failed or inconclusive base probe can waste a checkout. An already running command can drain after discard. The first implementation incurred a redundant dispatch on a held result. The revised policy avoided it when no work needed capacity. Earlier private experiments in the archived Django task contained useful assertions and a temporary edit, but the history cannot establish what a clean, independent check would have found then.

[Interpreter reuse](2026-12-24-swe-observatory.md#reusing-an-idle-interpreter) benefits later sequential issues only. The first search still pays for the JVM, trusted policy and isolated planner. A busy interpreter or a failed idle check forces a new launch. The local pair repeats one edit in a fixed order with scripted model delays. It cannot separate JVM warmup, filesystem caches and machine load. Idle acknowledgement checks local execution only. Provider-side cancellation and live performance remain unverified.

In the [fresh Git test](2026-12-24-swe-observatory.md#end-to-end-local-checks), opening the search took 8.121 seconds and planning took 5.055. This leaves an initialization cost even after reducing dispatch time. The 24 scripted controls share a bridge per export. Keep the fresh-process observation separate when assessing a first solution.

[Conditional scheduling](2026-12-24-swe-observatory.md#conditional-work-in-the-scheduler) lowers dispatch time in local decision replay. The evidence selector still scans vectors and assumes strictly increasing event IDs. Fewer Lain activations do not remove the cost of retaining, copying and transmitting long histories. Existing pure query clients with hand-written reducer lists need the [new declarations](../experiments/world-search/docs/combinators.md#conditional-work-in-a-pure-query). A faster policy replay cannot establish the effect on model latency or issue resolution.

The [helper deadline](../experiments/world-search/observatory/swe/README.md#setting-a-helper-deadline) starts at plan acceptance. It can expire before a queued helper has run. It releases one unfinished helper and its dependents. It cannot guarantee an immediate turn if other calls occupy the slots. Already running local actions may finish and an external provider can still charge for a cancelled call. The wait observations are solve-wide, so another parent's selection can supersede the latest value. The scripted revision tests a known wait against two windows. Neither score estimates the value of the missing response.

The [same-input policy replay](2026-12-24-swe-observatory.md#results-on-identical-decision-inputs) reduced total dispatch time in 22 scripted cases. It reuses the recorded observations, so it cannot tell whether a live actor will supply a probe earlier or whether waiting improves the verified join. The two-second window is an initial choice. Separate JVMs, ordering and load limit the timing comparison. The deliberately corrupted priority input was excluded from that comparison and tested separately.

The [mapper deadline](2026-12-24-swe-observatory.md#waiting-briefly-for-the-regression-agent) removed one unused request in the local Git test. The final cold trial took 1.867 seconds longer than the original. A pending call can return something other than a probe. A separate verified result or a pending check can still keep an actor from resuming. In the [historical Django graph](2026-12-24-swe-observatory.md#when-the-archived-probe-became-available), the regression agent had yet to start when the matching diff appeared. That display alone cannot establish that the earlier tree would have passed all checks.

[Starting the sandbox early](2026-12-24-swe-observatory.md#starting-the-planner-during-a-model-call) can spend CPU and memory on an unused process. The one-second trigger is a policy choice. A reservation records a launched process and cannot establish when it finished loading. The chart excludes the reservation interval from active time because part can be idle. The first planning request can still pay for unfinished startup. Replay checks journal consistency and requires the new allowance and availability fields. Older public projections remain readable.

[Delegation rules](2026-12-24-swe-observatory.md#waiting-for-useful-evidence) can suppress a speculative request. The agent chooses its own proxy for the value of waiting. It can miss useful work or wait on an unresponsive helper until the existing deadline. The rule covers the named helpers and one further level of observations. The new private replay expects parent identity on observations. Older public projections remain readable.

[Concurrent checks and edits](2026-12-24-swe-observatory.md#checking-and-editing-in-one-turn) save a model turn in a scripted case where both actions are known up front. A live agent may need the probe output to choose the edit. The scheduler defers the actor until the paired check returns, even if an edit has produced no diff. A slow check can delay new work by that actor. Three worker slots allow the base and two trials to start together, subject to other work. The [checkout test](../experiments/world-search/observatory/swe/test_checkout.py) uses real temporary directories with simulated command execution and patch export. Live uptake, contention, quality and elapsed savings remain unmeasured.

The [timed revision case](2026-12-24-swe-observatory.md#timed-revision-results) spent 1.566 seconds comparing two proposals. The earlier serial scoring took 0.686 seconds in a separate export. This overhead matters when the predicted gain is small. The [archived Django trace](2026-12-24-swe-observatory.md#where-the-time-went-before-integration) never had a failed patch check. The new ranking policy alone would have no trigger on that evidence.

[Planning alongside an action](../experiments/world-search/observatory/swe/README.md#planning-alongside-an-action) permits one outstanding planner per actor. A later result cannot change a request already in flight. A tool slot may be unavailable when the pair is admitted. Starting a plan can be wasted work if a check changes or a fast edit wins first. Some tests impose completion order with barriers. Overlap includes result collection and is aggregated across agents. It cannot be used as an estimate of time saved or as evidence that an unprompted live model will choose this action.

[Planner reuse](2026-12-24-swe-observatory.md#isolated-planner-reuse) only helps a proposal when a worker is idle in the same solve. First and overlapping proposals can still incur process startup. A new world has its own bindings and assumptions but shares the sandbox process's memory and cumulative 100-second CPU limit. An earlier expensive request can reduce the next request's headroom. There is no automatic retry after a broken exchange. Avoid changing mounted worker source during a solve or replay. The viewer shows use counts for returned evaluations only. Open and cancelled proposals still contribute to planning wall time.

The [scripted timing traces](2026-12-24-swe-observatory.md#scheduling-and-feedback-time) showed lower scheduling costs. Two isolated planner calls accounted for 10.214 of 16.216 seconds when each started a new JVM. Prepared queries reuse static topology and carry a larger starting network. Memory use and long histories need separate evidence. Timing lanes can overlap and include response consumption delays. These local traces do not measure live inference, comparative SWE speed or resolution.

[Check order learning](../experiments/world-search/observatory/swe/README.md#when-a-revision-pays-for-planning) assumes stable service times and full worker capacity. Contention, changing failure modes, short-circuited edits and a small or biased sample of complete cases can make its forecast inaccurate. The initial 5.5-second planning estimate is local. Aggregate observed check time can justify a proposal even when evidence is incomplete. A single complete case can change the order. The decision charges the entire planning interval even if it overlaps an edit and excludes the cost of generating and comparing proposals. The live speed and resolution gates remain open.

The [agent feedback controls](2026-12-24-swe-observatory.md#agent-feedback-and-context-replay) cover the selected evidence in a prepared request. They cannot establish that a live model used it. Inference already underway cannot receive a later finding until another turn. Accepted commands can be excerpted. Eight shared observations fit in a briefing. The current policy passes the growing reference list on each dispatch. This can add cumulative serialization and journal cost. Only first calls are automatically compared with provider message traces. The historical comparison and open speed gate are unchanged.

The [scheduling controls](2026-12-24-swe-observatory.md#team-size-and-priority-controls) establish behavior with simulated responses. Rankings are finite projections of child networks. The trusted Lain policy defines the available phases. Selection still scans the candidate list to preserve the first supported winner. A speculative request already in flight cannot receive a new observation until the agent’s next turn. No matched live speed or resolution improvement has been measured.

The [protocol 3 controls](2026-12-24-swe-observatory.md#strategy-inheritance-and-decision-replay) use scripted responses and modeled strategy costs. Retained source travels only to later splits of the same actor or new descendants. A completed policy transcript can be re-executed with recorded inputs. Live strategy quality, process recovery, cancellation with real subprocesses and matched performance remain open. The host still assembles the board and implements the action protocol, context limits and effect lifecycle.

The [response handling change](2026-12-24-swe-observatory.md#response-handling-after-the-pilot) lets a worker correct an unsupported tool response. A provider could repeat the same error until the worker deadline.

The [agent-authored pilot](2026-12-24-swe-observatory.md#final-review-of-graph-2rum4eoy) exposed a 4045 s delay consuming an already returned draft response during nested work. The driver stopped on an unexpected tool_calls response and the thermal watchdog interrupted another task. It did not write terminal.json. Historical single-agent and current per-agent deadlines differ. One matched solve cannot isolate the effect of DDB, and only the independent SWE grade establishes resolution. The private dashboard uses a final snapshot.

[Host preflight and live Django tools](2026-12-24-swe-observatory.md#live-three-issue-run) succeeded after the sandbox access change. The private Site is deployed. Its live feed needs a browser on the benchmark host with loopback access. The hosted snapshot alone can go stale. The fixed-role trial stopped before grading and cannot measure graph synthesis. The archived replay ratio measures batch verification only.

[Observatory](2026-12-24-observatory.md) could not open sockets in this environment. The file feed works locally. Real provider behavior and SSE over HTTP remain unverified. A worker process is reused with fresh immutable worlds and cumulative resource limits. Calls overlap within topological stages while isolated verification is serial. Cross-job source conflicts and failed held-out integration stop the run. The current trace projects a bounded upstream scene and one nested scope. Durable JSON Lines provide replay, while suspended snapshots remain in memory. Reported allocation and activation counts exclude the worker JVM.

[Guided search](2026-12-23-guided-search.md) currently selects among declared scalar candidates. The control exercises scripted replies. Provider compatibility, model quality, latency and search savings remain unmeasured. The adapter reads the prompt descriptor from the matching in-memory waiting task. A cursor can be replayed and a provider call is an external effect.

[Composable search](2026-12-23-composable-search.md) retains live situations and suspended join partners in memory. An earlier machine can replay a receipt on its own independent history. Persistent delivery and parallel scheduling remain open. The [comparison](../experiments/world-search/docs/benchmarks.md) counts logical checkpoints and continuation records at step boundaries. Peak live heap, scalability, arbitrary goal planning and real candidate quality remain unmeasured.

[World search profiling](2026-12-23-world-search-profile.md) traced repeated collection conversion to cell protocol checks. This cost remains in the ordinary propagator path. Reusable continuations still incur setup per solve, even on small consistent queries.

The [world experiment](2026-12-23-world-search.md) accepts fresh scalar additions, projects disposable scalars and searches fixed finite domains. A live alias still retains its immutable checkpoint. Lain used more time, cumulative allocation and activations than the reference across all six cases. Returned node counts do not bound live heap.

Dependency recognition can select unnecessary evidence. The question-rooted prototype uses one small catalog, a host scheduler, structured fixture tools and one trial per condition. General retrieval precision and concurrent production latency remain open. [Experiment and results](2026-11-26-dependency-context.md)

Updated 2026-11-14. Entries distinguish observed failures from unproved scope. Do not treat old failures as current defects without their recorded conditions. [Status](STATUS.md) · [Plan](PLAN.md).

| ID | Issue / evidence | Next check |
| --- | --- | --- |
| H-01 | **Historical operational failure:** original corrected-2 fresh sent no HTTP; the separately authorized fresh-only rerun completed 3/3 correct with full wait/transport diagnostics installed | Preserve the failed attempt separately; both arms now complete, but neither demonstrates cumulative callable reuse |
| H-02 | **Unproved:** less-guided cumulative benefit; corrected-2 supplied prior source but produced zero reusable callables despite 3 correct outputs | Matched retained/fresh trials; actual callable identity, all calls/tokens/costs, correct and justified-unknown outputs |
| H-03 | **Known validation limit:** necessary price inequalities can accept other wrong formulas | Wrong-but-inequality-passing negative case and stronger executable contract |
| H-04 | **Unproved:** arbitrary contradiction repair, general planning/transport recovery, continuous semantic validation and post-delivery correction | Separate failure contracts and isolated controls, then real repair trials |
| H-05 | **Scope limit:** selected source restoration creates fresh runtime identities; not suspended TTMS/graph resumption or arbitrary-depth restoration | Specify identity/state/dependency/effect contract; deeper bundles and version mismatch tests |
| H-06 | **Missing general capability:** semantic/hybrid retrieval and reusable-subroot extraction/fork semantics | Bounded retrieval corpus, relevance/compatibility checks and explicit interfaces |
| H-07 | **Incomplete provenance:** admission/request identities and support checks do not establish every input-to-output causal relationship | Trace a bounded result through source, assumptions, effects and delivered output without conflating identity with causality |
| H-08 | **Recorded scaling limits:** behavior provenance and replay metadata grow; earlier 1,000-event workloads did not finish in budget | Isolated resource-admitted profiling; separate payload, retained evidence, graph size and CPU; do not infer heap leak from latency |
| H-09 | **Lifecycle gap:** full durable effect replay, dormancy, reactivation and comprehensive stale-ingress handling are not accepted end to end | Explicit run/event identities, cancellation/replay negative tests and external-action boundaries |
| H-10 | **Historical architecture criterion:** a successful model-built full conversation/history network is not established by supplied arithmetic/print-shop wiring | Revisit original three-round acceptance separately |
| H-11 | **Recorded runtime/inspection limitations:** conditional update behavior, ambiguous whole-record projection, unknown-slot display, name collisions and display replacement have condition-specific reports | Reproduce through public compiler/session APIs against the chosen runtime; do not patch kernel to make a harness trial pass |
| H-12 | **Verification gap:** focused passing checks and backend CI are not a full green harness suite | Maintain test scopes/runtime pins; classify legacy baseline failures separately |

Sources: [older evidence/corrections](research-status-2026-11-08.md), [behavior measurements](historical-root-readme-2026-11-14.md), [editor backlog](../TODO.md), [semantic repair limits](2026-11-13-semantic-validation-repair.md), [pilot](2026-11-14-cumulative-history-pilot.md).

## Issues advanced by later evidence

- Same-child missing-output repair is demonstrated; it is no longer wholly unimplemented. Broader contradictory/wrong-output recovery remains separate.
- Known-but-wrong numerical candidates can now trigger bounded Lain-owned repair before delivery under specific semantic contracts. This is not general error repair.
- Source-based durable executable reuse is demonstrated across processes. Exact historical execution-state restoration remains open.
- Callable reuse is demonstrated in guided trials. The pending new benchmark does not negate that evidence or establish broader cumulative benefit.

## Completion notification follow-up

The missing completion-to-agent mechanism now has a deployed Lain scheduler and a successful enqueue/resume smoke. The smoke event has now arrived in a subsequent turn and caused receipt review and documentation updates. Already-idle/disconnected destinations and daemon restart recovery remain untested. A crash during notification can leave a durable ambiguous `sending` claim; reconcile it manually rather than auto-resending. This does not remove model availability, thermal interruption or long-horizon reliability limits.

The new shared-clock queue has controlled evidence for append, completion, deadline, acknowledgment and replay suppression. Its remaining gaps are durable adapters/receipts, task removal, stale callbacks and long-run growth. It remains undeployed; the older monitor still performs production notification. See [run record](../tools/scheduler/live_queue/README.md).

## Real queue IO and lifecycle follow-up — November 15

[The full IO run](../tools/scheduler/live_queue/FULL-RUN.md) passed using real receipt files and one Codex CLI notification. Extension replay, duplicate queue entry and a fresh owner with saved acknowledgment caused no duplicate send; closed-owner callbacks were rejected. The queued self-test event subsequently arrived in this conversation and both receipts were reviewed. The shared-clock version remains undeployed. That map-list version retains completed watchers; the disposable-session map-task implementation below supersedes the earlier proposal, but does not remove parent queue nodes.

## Disposable task scopes — November 15

The [new map-task adapter](../tools/scheduler/map_task/README.md) retires independently owned child sessions; four final child networks became unreachable in a controlled test. It does not reclaim parent queue/effect nodes, completed-task receipts or diagnostic weak-reference arrays. Long-lived tasks can still accumulate observations. Fresh per-task compilation adds admission cost, not yet profiled at scale. Only registered worker modules are supported, not arbitrary closures. Durable IO integration, cross-process recovery, concurrent cancellation stress, and injected cleanup/admission failure tests remain unverified. No deployment or full-suite claim.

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

Staging increases inference budget from three to nine calls per arm, confounding structure with extra compute. Prior one-call trials did not produce reusable callables. Planning parser is the existing EDN contract, not a general source repair mechanism. Scale remains conditional; no reuse claim yet. Evidence and executable Lain: [/home/lain/reports/heuristic-cumulative-20261114/staged-20261115](/home/lain/reports/heuristic-cumulative-20261114/staged-20261115/README.md).


## Staged pilot terminal review — November 15

Real-model stage drift: retained q3 returned explanatory prose; fresh q2 generalization returned bare ANSWER text despite phase/contract being present. No transport/truncation/resource failure. Generalization proposed a callable but implementation omitted it. Long benchmark final-answer instructions competing with phase format are a hypothesis. Generated acceptance nil/zero fields on failure represent missing final snapshots; inspect raw HTTP/admissions for partial evidence. See [reviewed evidence](/home/lain/reports/heuristic-cumulative-20261114/staged-20261115/RESULTS.md). Prior running checkpoints are superseded.


## Print-shop scale campaign — November 16

Scaling at a five-question horizon does not establish long-horizon memory. Fresh input rounds are remapped to port 1 in independent copies of the original five-port parent. Session initialization differs by arm; separate it from inference latency. Model/protocol failures remain outcomes; resource/infrastructure failures stop the campaign. Post-run mutation checks are not repeated in this scale run. [Frozen plan and evidence](/home/lain/reports/heuristic-printshop-scale-20261116/PLAN.md).


### Scale launch checkpoint — November 16

Control reuse is synthetic evidence only. Real scale reliability/reuse remains unmeasured until campaign results arrive. The fixed 48-hour limit can leave a partial campaign; retain that distinction instead of calling a deadline a model failure. [Evidence](/home/lain/reports/heuristic-printshop-scale-20261116/CHECKPOINT.md). Earlier prepared/control-running checkpoints are superseded.


## Print-shop scale terminal review — November 16

Terminal evaluator failure: invalid EDN token compiler-2.implicit-return/7d643dbc-4bf2-3341-8f5f-9a71193637f9 in final fresh evidence. Three HTTP400 responses exceeded 131072-token context limit (two in that session); 24 responses finished length. Retained reused successfully in many rounds but failed more matched question slots overall. No causal speed/accuracy benefit established; campaign remains partial. [Reviewed report](/home/lain/reports/heuristic-printshop-scale-20261116/RESULTS.md).


## Pi model extension — November 16

First Pi adapter supports text or the explicit system/user snapshot pair, not arbitrary multi-role arrays. It deliberately disables Pi automatic compaction/retries and uses bounded inspection only; it cannot by itself fix the earlier EDN serialization bug or guarantee lower costs. Real comparison pending. See [implementation and evidence](2026-11-16-pi-model-extension.md).


## Pi comparison terminal review — November 17

Pi generalization emits :decision ":construct" (string), rejected by the existing keyword-only enum. :status string is allowed and is not the cause. No transport, truncation, watchdog or evaluator-serialization failure in this pair. Pi answered no questions; lower token totals are not an efficiency win. One pair does not establish general backend reliability. [Full evidence](/home/lain/reports/heuristic-pi-20261116/RESULTS.md). Previous running checkpoints are superseded.

## Queryable context blocked verification — November 17

The sandbox denies access to the systemd user bus, so the mandatory watchdog
launcher failed before JVM startup. No tests or provider trials ran. Do not bypass
the guard or count the static review as acceptance. The new storage/inspection
foundation remains unverified and lacks the Lain context cycle and tokenizer
integration. See [checkpoint](2026-11-17-queryable-context.md) for exact limits
and outstanding acceptance gates.

The sandbox/watchdog access issue above is resolved. Storage/inspection controlled
checks pass 30 assertions. Full-policy integration currently stalls before model
requests; thread dumps show named-network comparison during propagation. The
obsolete controlled check was cancelled with exit 75 and preserved. Revised
reference-based wiring is under test; no real Qwen trial has started.

The full-policy integration stall above is resolved in controlled checks.
One-time stage snapshots and one shared temporal model ingress allow execution,
indexing and correction to complete. Real-Qwen acceptance remains unmeasured
until tokenizer calibration and the matched pilot finish.

Real indexed pilot failed: Qwen speculated about the reusable interface instead
of returning a retrieval request, then invoked a four-argument callable with
three arguments. Late dynamic application failure terminated the host after the
single correction. The kernel is unchanged; future work must address retrieval
contract clarity and late-failure containment through supported session surfaces.
Acceptance is not demonstrated by the passing controlled mechanism checks.

## Queryable context final findings — November 17

The [pilot](2026-11-17-queryable-context.md) is terminal and fails indexed acceptance.
Controlled storage/orchestration success does not establish real-model recovery.

1. Qwen never emitted a retrieval decision in the real runs. It guessed an
   interface in indexed q1 and invoked the four-argument callable with three
   arguments. Late application failure terminated the host; no kernel workaround
   or silent source restoration was introduced.
2. Real indexing frequently violated metadata names, lookup-reference or query
   projection contracts. Bounded correction did not always recover it.
3. The full-history control includes serialized indexing/failure/diagnostic
   transcripts and overflowed from q2. It is not an optimized history baseline;
   no indexed performance benefit follows from its budget failures. Common role
   wording also inaccurately says details are omitted for that control.
4. The failed indexed run's in-memory operation journal was not exported. Raw
   responses, HTTP/admission records and Datomic archives survived; offline
   reconciliation preserves the fatal observation and marks the journal incomplete.
   Subsequent driver code flushes every catalog journal append and archives fatal
   observations. It does not recover a live network or retroactively fill missing
   operation records.

Source/runtime/capability hashes match across conditions. All sent prompts met
the input budget. Final regression, archive reconciliation and reuse analysis
passed; the unresolved research issues above remain open. LifelongAgentBench's
previous adapter timeout remains a separate issue, with its data/failed controls
preserved and no expansion performed.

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

In the [planner delegation pilot](2026-11-21-planner-delegation.md), a planner that accurately describes both candidate rules can satisfy an explanation request without dispatching verification jobs. The available slot count bounds this experiment. TTMS branch tags record the branch assumed by a verification path. Source admission and call records supply the model-side evidence.

Described dependency links make relations inspectable, but rendering the entire link index on every recognition call repeats descriptions. Per-question incremental retrieval and full prompt token budgeting remain untested. [Protocol trial](2026-11-26-dependency-context.md#stored-descriptions-for-dependency-links)

The reuse fixture supplies complete provenance edges and visible index labels. Its six matched decisions per arm measure one shop workflow. Long-history reliability and unsupervised edge recognition remain open. [Reuse experiment](2026-11-26-reuse-context.md)
