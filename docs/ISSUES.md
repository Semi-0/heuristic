# Remaining issues and limits

**[Compaction can run short of room](2027-01-02-nano.md#a-stopped-during-its-second-compaction).** Nano A requested 32,768 output tokens with only 1,182 available. A tool stream failed without a usage receipt. Whether the smaller grant caused the interruption is unresolved.

**[Nano effort and attribution](2027-01-02-nano.md#inference-and-accounting).** The client requested xhigh. The rendered template used high. Both the model and inference server changed, so the trial cannot isolate a model effect.

**[An empty stop can end a solve](2027-01-02-turn-recovery.md).** C and F lost their handoff. D lost a worker report. Retrying a tool without checking for an earlier effect can duplicate the operation.

**January 2 · [A completed stream can end a solve](2027-01-02-jvm-follow-up.md#why-f-stopped).** Both C and F stopped after a normal provider stop with no visible answer or tool call. ACP reported only a generic failure. A recovery test must show that it preserves the deadline, accounts for each request and avoids replaying effects.

**January 2 · [GPU contention during F](2027-01-02-jvm-follow-up.md#shared-model-server-during-f).** Separate sessions can share inference capacity. F's timed progress cannot establish performance under exclusive access. Account for usage from its own ledger.

**January 2 · [Ordering one output can affect another](2027-01-02-jvm-follow-up.md#independent-replay-of-es-unsubmitted-drafts).** An isolated model correctly predicted sorted CSV while the implementation sorted a shared index and changed streaming order. A combined-output check should compare each view with its standalone result and preserve record identity across both.

**January 2 · [A closed worker can leave an open charge](2027-01-02-jvm-follow-up.md#why-the-controller-stopped).** The two-hour deadline ended E's sandbox while a provider call was still generating. The two-minute settlement window expired. A future study should preserve the last unconfirmed stream and report physical shutdown independently from usage reconciliation. Check that the release path cannot grant an extra attempt.

**January 2 · [D's peak misses replay](2027-01-02-model-first.md#independent-cli-diagnostic).** A full final window and a distinct decoded record coexist. The reported peak covers only the window. Four CSV stream checks also failed after correcting the CLI. Arrival order varies even when no spill occurs.

**January 2 · [Verifier limits](2027-01-02-jvm-follow-up.md#preflight-evidence).** An excessive handle count is observable even when the program underreports it. A full record copied before close can evade handle accounting. Inspect the sources for copied payloads, buffered output and host-side policy before interpreting the result. A successful process exit alone missed a contradiction in the first extension probe.

**January 2 · [A CLI mismatch obscured D's algorithm](2027-01-02-model-first.md#where-the-submission-failed).** The required limit and statistics flags were absent from the parent's visible inputs after context reduction. Its own tests used the shorter option it had implemented. Investigate whether reading the versioned task contract again before submission prevents such mismatches. Treat the observed timeline as a hypothesis about causality.

**January 2 · [Model validity](2027-01-02-jvm-follow-up.md#a-common-problem-and-an-independent-check).** Assuming a peak bound can remove counterexamples without establishing actual residency. Instrument the record lifecycle and challenge the observer with a correct-output implementation that retains the input. Record unobserved copies and separate index growth from the live-record count.

**January 2, after C.** [The last response](2027-01-02-model-first.md#c-stopped-before-submission) contained neither a visible answer nor a tool call. Preserve a minimal failure receipt that distinguishes provider termination, parsing, client failure and submission. A background shell tool can acknowledge a job before its result arrives. Require the actual output and evidence of delivery. Keep a finite counterexample separate from a comparison against Go.

**January 2, after B.** The [receipt audit](2027-01-02-model-first.md#fixed-team-result-and-receipt-audit) must distinguish pre-dispatch slot refusals, complete charges for canceled calls and genuinely missing streams. Preserve the guard against lost charges. Track a child's completion and its delivered evidence separately. Test the missing-limit and missing-directory cases independently of byte equality. The temporary launcher's Python name collision was confined to setup. Exercise the real sandbox imports before allocating a timed assignment.

**January 2 pilot.** [Run A](2027-01-02-model-first.md#execution-record) exposed a read-only cache conflict for native content search. Test a writable per-attempt index with just the release dependencies mounted read-only before another series. Record actual child starts and evidence transfer. Child scratch separation within each shared project relies on instructions. Fixed order, first-request compilation and the extra finite choice interface in D limit causal comparisons.

**Open at the pause.** The [last SCC trial](2026-12-28-scc-pair.md) sent seven JSON starts with an empty list of checks. The [decoder](../experiments/world-search/observatory/dialogue.py#L238) rejects that list and falls back to parsing the object as Lain source. The planner received a syntax error that obscured the failed condition. The frozen behavior remains reproducible. Even accepting those requests would leave [goal ownership and selective recovery](2026-12-28-ddb-evidence.md#where-the-current-design-departs-from-the-goal) unresolved.

Character counts in the original fixture missed the [assistant-only template failure](2026-12-28-scc-pair.md). The [real tokenizer replay](2026-12-28-ddb-evidence.md) now passes. A mock counter alone leaves serving-template compatibility untested.

The [recovery check](2026-12-28-ddb-evidence.md) covers complete private shell commands mixed with output metadata. It cannot restore a missing reply or infer an intended edit from truncated generation. Confirmed recovery of a scripted command establishes neither live model behavior nor that the proposed patch would have passed.

The [scope control](2026-12-28-ddb-evidence.md) refreshes an explicit parent query and recomputes a supplied goal graph. A live answer is still an unverified note. Track its use in a decision, the actual dependencies and any later retraction. Recursive live delegation and automatic propagation of changed answers remain open.

The current [declared checks](2026-12-28-ddb-evidence.md) bind predictions to workers already selected by the planner. The [goal graph objective](DDB-GOAL.md#how-the-goal-graph-organizes-work) also requires the opposite direction. Changes to goals and their dependencies should determine which workers are needed next. The existing controls do not establish that property.

[Declared checks](2026-12-28-ddb-evidence.md) establish which predictions match a recorded exit. The current domain has one choice axis. A recovery in this domain cannot demonstrate a jump across independent levels. The model still owns check quality. An ordinary failure, a voluntary message and a declared contradiction have different meanings.

The [SCC search audit](2026-12-28-scc-pair.md) found an evidence gap. Direct supervision can assign and redirect workers without testing an explicit hypothesis. Question turns omit the search guide. The worker guide describes peer signals but leaves out which labels request immediate review. A passing patch alone cannot demonstrate that the planner used DDB.

The [archived SCC revision](/home/lain/reports/lain-deepswe-20261225/scc-actions-20261228/correction.log) now passes with its 254-character milestone. The [mock worker request](/home/lain/reports/lain-deepswe-20261225/scc-actions-20261228/planner.log) carries the JSON format. A generated object can still be malformed, incomplete or semantically wrong. Review the [live evidence](2026-12-28-scc-pair.md) separately from the controls.

The [10:54 DDB audit](2026-12-28-scc-pair.md) found an overlong milestone rejected by the brief validator and unstructured worker requests despite a JSON action contract. The planner received the rejection but lacked the reason for the field limit.

The [07:45 DDB audit](2026-12-28-scc-pair.md) ruled out lost command output in this attempt. A planner could ask a worker to continue and permanently stop that worker in one action. Merely storing an addressed note cannot ensure its recipient ever gets a turn.

The [full DDB timeout](2026-12-28-scc-pair.md) exposed a 2 KiB standard output preview and 512-byte follow-up reads. Repeating offset zero only returns another part of the preview. Most captured text remained outside the working context. Private diagnostic delivery was verified for all 15 invalid actions. A timely patch remains unproven.

The [03:29 DDB interruption](2026-12-28-scc-pair.md) stopped both control and accounting while two calls were streaming. Idle hardware and retired workspaces cannot recover missing usage receipts. Keep that ledger closed to further assignments. Worker error messages reached all 13 next contexts. Recovery after losing the final worker and rejecting a planner revision still has only controlled evidence.

The [SCC recovery checks](2026-12-28-scc-pair.md) demonstrate a private diagnostic, a subsequent planner invitation and a worker credit on a corrected plan. The corrected plan was scripted. Only the live journal can show whether the model makes use of the feedback.

The [December 28 SCC run](2026-12-28-scc-pair.md) showed that a focus signal shortens an active worker's deadline to five minutes even under the full solve profile. The only worker expired before a submission. A later plan revision failed validation and there were no other eligible workers. DDB consumed 24 of 512 calls. This behavior is separate from the removed default worker timeout.

The [adaptive SCC run](2026-12-27-scc-pair.md) reached two workers and stopped on the first observation after a policy revision. The documented milestone control was actually a two-argument edit. The private opening parser also rejected two valid sets of assignments because each contained a note over 1,024 bytes. These failures have offline reproductions. Neither client has an official grade from this run. Clean settlement cannot establish successful execution.

The [new SCC controls](2026-12-27-scc-pair.md) cover a third planner grant and a long native prompt. Variable output reservations can shrink only if there is enough room for a valid reply. A prompt that fills the entire model context still needs compaction. The native control reproduced a separate request validation failure during compaction. Earlier archived exception classes alone cannot establish that all eight rejections had this cause.

[Autolith stopped during SCC](2026-12-27-scc-pair.md) after submitting a 99,763-token prompt with the full 32,768-token output reservation. Together they exceeded the 131,072-token context by 1,459 tokens. The [native adapter](../experiments/world-search/observatory/deepswe/task_adapter.py#L183) passes the configured output ceiling to Autolith. The [meter](../experiments/world-search/observatory/meter.py#L241) checks each actual request before forwarding it. Eight earlier rejections recorded only the exception class. The [gateway](../experiments/world-search/observatory/inference.py#L62) begins archiving after counting succeeds, so their exact cause is unavailable. Neither client reached official grading.

The [fresh SCC run](2026-12-27-scc-pair.md) ended before DDB assigned a worker. The [opening controller](../experiments/world-search/observatory/deepswe/supervised.lain#L45) stops offering the architect after two rejections. Flash exhausted the first 6,144-token grant, then produced a tool request where an allocation program was required. The 32,768-token per-call ceiling and the solve deadline both had room. This run gives no evidence about live worker coordination or the effect of `plan:parallel`.

[The SCC startup interruption](2026-12-27-scc-pair.md) exposed a 4,096-character worker guide cap in both profiles. The [split boundary](../experiments/world-search/observatory/effect_port.py#L162) now accepts the full 4,263-character guide. [Regression tests](../experiments/world-search/observatory/deepswe/test_dialogue.py#L50) cover long text and invalid inputs. The fresh live opening also passed. Larger guides still consume prompt tokens and can reduce the evidence that fits in a turn.

[Composing two worker plans](2026-12-27-parallel-plans.md) passed rejection and rollover with controlled clocks. Reproducing the exact archive requires the recorded private fixture adjustment because the original driver recomputes remaining time. The checks do not establish which strategies a live planner will choose.

[A corrected row traversal](2026-12-27-isolated-cost.md) reduced the six-observation difference while preserving both input orders. Its contract covers settled result rows. General callbacks with open result ports still use the recursive builder. One controlled trajectory leaves live scheduling cost and variance unknown.

[A custom controller](2026-12-27-review-backlog.md) took 104.180 s longer over six observations. Its isolated Lain world extensions consumed 75.398 s, including 13–17 s per observation even on the three uses of a warm continuation. A new review can be eligible immediately and still arrive late.

[Queued feedback](2026-12-27-review-backlog.md) preserved one review opportunity. The 97.528 s delay was simulated. A busy planner still has to settle, an eligible slot and credit must exist, and the model may ignore the evidence. The offline whole-history check leaves compaction and real tokenizer behavior open.

[The deadline check](2026-12-27-deferred-review.md) holds an expiry through slot retirement. A grant acknowledges it. The model may still miss the issue, yield or time out, and provider settlement can be delayed. Controlled clock samples cannot establish a real-time deadline guarantee.

[A long review interval](2026-12-27-offer-cost.md) included productive work on another branch. Neither the full interval nor the sum of decision costs is a measure of avoidable wait. Earlier SCC records lack policy phase timings.

[The prepared supervisor](2026-12-27-offer-cost.md) opened 0.859 s more slowly. It took less time on all 14 fixed boards, with a fixed author response. One sequence per process leaves timing variance, live policy costs and the effect on delivered instructions and verified solutions unknown.

[Reopening a domain](2026-12-27-revisit.md) can retain many witnesses and split unseen work into many pieces. The installed cross-domain case consumed 40.337 s under a 45 s isolated worker deadline. A separate guarded order spent 10.055 s in the monitor alone. The tests used fixed declarations and an echo callback. Live strategy choice and net wall savings remain unmeasured.

[The planner's first live note proposal](2026-12-27-live-first-receipt.md) settled after an independent worker solved the task. This check cannot demonstrate delivery of a live correction or a useful live interrupt. The first command changed from exit 1 to exit 0. No causal speed estimate or DeepSWE grade.

[Advancing the first review](2026-12-27-first-receipt.md) can use a spare slot before all results arrive. The first ready worker's clock says nothing about whether a command succeeded. Check the planner's evidence links and subsequent actions. Replay cannot establish real time saved.

[A private queue](2026-12-27-private-wake.md) isolated a simulated CLI warning. Real thread resumption can still fail when another writer owns the session. The old shared queue remains stalled. Never register the same unit through both paths.

[Completion delivery remains uncertain](2026-12-27-paired-observer.md). Three recent wakes have no delivery records. The shared queue has an older active item awaiting review. An old shell check also assumes an optional invocation suffix in the log. The replay upgrade was tested on a copy.

[The interrupt control](2026-12-27-interrupt.md) deliberately delayed two replies and supplied the reviewer choice. It cannot predict planner behavior or the remaining cost of a withdrawn live generation. A fresh request can consume another grant and may never be issued if time, capacity or calls run out.

[One live planning comparison](2026-12-27-early-opening.md) has no reliability estimate. The planner used the wrong command form twice across two sessions. The newer session proves live delivery of the exit status to the planner, but the planner's hint missed the worker's only turn. Long in-flight generations can still postpone feedback.

[The planning allowance](2026-12-27-early-opening.md) can limit work on a malformed proposal. It could also leave too little time for a useful strategy. If Flash needs a correction, the second allowance depends on the remaining clock. The local test also adds private dispatch status, so differences in overall performance cannot be attributed to the budget alone.

[The recorded handoff](2026-12-27-dispatch-outcome.md) took 3 ms to record and 57.429 s to reach a review. The planner answer was supplied. The change leaves the live opening delay and the question of whether Flash will act on the status unresolved.

[The live paced opening](2026-12-27-live-pace.md) took 805.291 s to choose a single worker. Two reviews missed the failure status of the opening command. The worker recovered independently. This single fixed-operation repair cannot predict performance on a repository task or the effect of a different planner decision.

[The accounting window](2026-12-27-paired-settlement.md) has process and socket coverage. Slow or truncated provider streams can still prevent settlement. Historical holds remain unresolved. The process fixture cannot establish live Blazux behavior.

[The old SCC opening](2026-12-27-paced.md) exceeded 900 s. A smaller grant reached the transport boundary offline. Its live adequacy and the effect of spacing unchanged reviews on solution time remain unknown.

[The successful recovery](2026-12-27-refutation-review.md) used the final available grant for a planner review that retired after proof. Four earlier follow-ups yielded while worker inference continued. The only replacement worker spent 331.511 s in one call. A changed decision on a saved board establishes an avoided grant opportunity. It cannot determine the old trajectory, timing, reliability or effect of simultaneous planner inference on worker throughput. Pausing an immutable candidate is optional because many coding hypotheses can be repaired in the same workspace.

[The live planning check](2026-12-27-live-reviews.md) replayed an already correct opening. The command finished locally before the 150 s receipt delay. Delivery is turn-based. A later hint missed the last worker turn and could not influence that completion. The clock, model traces and assignment changes confirm delivery. They leave its effect on task performance open. Shared-viewer changes are staged locally. The earlier SCC settlement issue and the matched Autolith comparison remain open.

[Flash returned allocation fields](2026-12-27-structured.md) in a complete JSON object. No action was applied. A second review was requested but scripted, so live recovery and steering remain open. The new prompt has only offline evidence. The delayed command explains much of the local wall time. Neither that delay nor this single sample estimates performance against Autolith.

[The optional JSON format](2026-12-27-deliberation.md) has only offline evidence. The deployed parser's interaction with the thinking limit is unmeasured on a live request. JSON syntax alone cannot guarantee valid fields, an actionable choice or completion before the cap.

[A smaller thinking budget](2026-12-27-deliberation.md) let Flash reach visible output inside the review window. It continued with prose and examples until the total cap. Decoding a fragment would risk acting on an example. The independent worker still spent 4.192 s waiting after its reply settled. Provider cancellation remains unavailable for the deployed chat route.

[The planner-only question reached Flash](2026-12-27-questioned.md). The entire completion budget went to reasoning. Its withdrawn call continued through proof and left 259.743 s until account closure. The worker solved independently. An earlier timer or a cheaper order alone cannot absorb that delay.

[A private dispatch reached Flash](2026-12-27-dispatch-history.md), yet the planner answered with a worker-only command. The revised role prompt has offline coverage. Its effect on real decisions remains unknown. The independent worker's settled reply also spent 4.858 s awaiting delivery. The earlier analysis of scheduling overhead still applies.

[The first-command watch](2026-12-27-open-choice.md) adds an order before the first tool result. It took 12.277 s in the delayed fixture. A fast command could finish while that order is being processed. The timer requests a review, and resource availability and inference determine when the answer arrives. Withdrawal alone cannot kill an existing shell command. The new path has a controlled single-worker check. Live interventions and multiple simultaneous opening commands remain unmeasured.

[A timely fallback can discard a good plan](2026-12-27-planner-context.md). The live consultation finished after withdrawal. The replay accepted the same answer with separate backup and withdrawal deadlines. A longer reservation can hold a slot. Scheduling work also delayed processing the saved reply. Generality and live success under this policy remain unmeasured.

[The review context check](2026-12-27-planner-context.md) separates worker commands from planner instructions. A short review window can still expire during a long generation. A fresh request alone says nothing about whether an edit took effect.

[Reusing the supervisor](2026-12-27-offer-session.md) reduced measured scheduling time on one fixed repair. The replacement still spent 6.971 s in its supervisor. Earlier runs had different concurrent load. The profile uses bounded event history and reserved brief fields. It does not force every authored network to obey the default clock or guarantee instant interruption of running commands.

[Guarding replacement plans](2026-12-27-portfolio-guard.md) adds significant evaluator cost. The isolated child has a 100 CPU-second lifetime. A cold lexical continuation can require multiple past decisions to restore. The compact profile reserves the offer brief for task state. Explicit custom plans can choose different supervision. These local checks leave the official benchmark comparison open.

[Staged supervision](2026-12-27-portfolio-session.md) passed the client boundary on controlled inputs. A whole-plan revision can leave the supervised protocol and its 15-minute milestone limit. The saved answer exercised that case. The scheduler used 30.864 of 55.739 seconds on this offline path. The earlier live calls also demonstrate that withdrawal need not release a physical slot immediately.

[The revised local check](2026-12-27-supervised-flash.md) verified at 200.792 s. Waiting for outstanding requests extended wall time to 438.520 s. The planner’s late answer attempted a worker command. The timeout rule was supplied, so this check establishes neither autonomous fallback design nor timely planner direction. Treat the ability to reuse a slot as unproven until the original stream settles.

[The supervised Flash check](2026-12-27-supervised-transfer.md) spent 236.119 s on a 120 s review and 312.100 s on a 300 s worker step. The only candidate checked failed. Even after the last response, closure took another 178.585 s. A delivered cancellation cannot reclaim inference capacity immediately. The revised standby decision, separated instructions and protection against queued commands have controlled evidence only.

[Supervision](2026-12-27-supervision.md) needs its observation channel. The frozen campaign client does not supply it. Reviews can wait for capacity, shell effects can outlive a milestone and withdrawal cannot guarantee physical cancellation. The scripted check spent 35.614 s in scheduling. Live supervisory decisions and a speed improvement remain unverified.

In [one live handoff](2026-12-27-answer-handoff.md), the replacement worker finished while the displaced work was still pending. Proof withdrew the remaining turn, but provider usage continued for 119.131 s. Treat the slot as occupied until receipt. The exercise uses supplied candidate identities and a known first failure.

[SCC feedback](2026-12-27-policy-prefix.md) reached the worker on all nine rejected actions and triggered zero planner follow-ups. Seven immediate inspection commands spent a median 97.1% of their individual rejection-to-launch intervals with a provider slot occupied. Waiting for an additional model in series risks further delay. A parser rejection alone supplies no DDB refutation. Replaying a different plan over fixed observations cannot predict a worker’s response.

In the [pending-tool check](2026-12-27-feedback-effects.md), the 300 s review bound retired a complete but late Flash revision. Without a preauthorized alternative there was no eligible replacement. The opt-in window starts backups independently of that bound, subject to eligibility and available slots. It cannot interrupt running inference. Only scripted timing and a recorded Flash reply have exercised the window.

The [optional comparison](2026-12-27-review-choice.md) added 5.604 s to the scripted decision relative to fixed review. Reusing the selected child saved time against repeating the comparison in an isolated evaluator. A live planner has yet to redirect this worker in time. The 77.266 s between context and command in the live session dominates its response delay.

In [one concurrent Flash check](2026-12-27-concurrent-feedback.md), the planner contributed no revision and held a provider slot for 256.07 s after proof. The worker itself took 77.27 s from context to command. The experiment reused a successful same-task order and supplied the review trigger. The experiment does not show independent timing choice, cold-start performance or a net speed gain.

The [four saved plans](2026-12-27-plan-transfer.md) represent three distinct programs. The fallback depends on immutable candidates and recent events. Its extra two checks bring coverage level with a simple fixed order. Quiet-wake recovery cannot help while the planner is busy. Feedback to the planner, feedback to the next worker and time to action need separate measures.

[Delayed review](2026-12-27-review-delay.md) is opt-in. The 16 s scripted case spent 6.792 s evaluating the order after the timer. A timer alone cannot guarantee prompt dispatch. The separate library fits the source limit by omitting the specialized reserve helpers. The frozen mixed-opening replay check also needs the consultant roster correction.

The [five live planner reviews](2026-12-27-checkpoints.md#live-planner-check) spent 87.0% of combined wall time in inference. The expired review held its slot 83.58 s after withdrawal. The four successful plans used one replacement at a time. Scripted workers and a deliberately stranded control leave live worker behavior, concurrent exploration and matched speed open.

The [automatic review controls](2026-12-27-checkpoints.md) cover a silent worker and invalid actions. The clock starts on the first worker allocation. Long opening commands, fully occupied capacity and slow planner replies can still delay intervention. Private results require an authorized message to share their contents. The scheduler fix needs a safe backlog transition. A tested drain patch cannot reconstruct missing terminal usage.

The [December 27 SCC timeout](2026-12-27-scc-pair.md) left two unconfirmed calls in the provider ledger even though Blazux was idle and every task container and mount was gone. Autolith remains blocked. The completion wake stayed queued past its deadline. There is no official grade or speed comparison.

The [worker review hint](2026-12-27-worker-review.md) adds 918 bytes of policy source while active. Neither SCC worker requested a review. All 66 shell outputs and nine diagnostics stayed private, including the rejected edit. One live assignment cannot establish the effect of the hint.

The [paired view](2026-12-27-autolith-comparison.md) reads provisional terminal records. Only the independent audit checks the underlying verifier files. The [earlier author prompt](2026-12-26-responsive-entry.md) is stale. Use the current installed policy for a future freeze. Live performance, settlement and the effect of the new Lain policy remain unmeasured.

The [DeepSWE comparison with Autolith](DDB-GOAL.md) has no graded pair yet. The [client bindings](/home/lain/reports/lain-deepswe-20261225/responsive-entry/bindings.json) establish matching task inputs only. The [stopped SCC run](2026-12-26-open-blazux.md) measures feedback. The [historical request analysis](2026-12-27-request-timing.md) uses other tasks, different generation limits and an earlier DDB policy. Neither establishes the speed of the current DDB policy against Autolith.

The [planner time sample](2026-12-27-participant-clock.md) is the last settled request duration and can include an opening, a review or a retired call. An author choosing to reuse it as a forecast assumes similar work. The sample by itself cannot establish a useful estimate, a deadline or an improvement on real tasks.

The [archived review timing](2026-12-27-feedback-clocks.md) shows that rapid evidence delivery can still leave the planner busy after proof. Only one of ten archived reviews produced an accepted policy with an observed worker request. The workers were scripted. A handoff does not establish a causal benefit or improved resolution.

The [responsive assembly](2026-12-26-responsive-entry.md) offers the planner a way back after a direct start. A worker must signal review and address its evidence to the architect for the observed handoff to occur. The traces establish the mechanism with scripted replies. Flash may never request a review or submit a complete opening. Provider latency and real task outcomes remain unmeasured with this configuration.

[Five local Flash openings](2026-12-26-measured-opening.md) exhausted the normal 12,288-token allowance without usable source. The scheduled correction received a scripted yield that the opening protocol rejected. Live recovery, policy transfer and effectiveness on real issues remain open. The repeated local exercises used nearly four hours of summed owner time.

[Explicit planner choices](2026-12-26-review-decision.md) arrived in only 3/10 live calls. All three skipped another review. The other seven hit the reasoning cap. Providing timing history added prompt tokens and left dispatch unchanged. Five small scripted-worker pairs cannot establish transfer, reliable improvement or a speed advantage over Heuristic.

[Request withdrawal](2026-12-26-slot-release.md) passed two OpenSession controls using fixed streams. The original Blazux service does not expose a chat abort route. The simulated 200 ms delay and terminal charge cannot establish physical release latency on Flash.

In [all five concurrent Flash sessions](2026-12-26-live-review.md) a withdrawn consultation occupied a slot for 111.810 s on average after proof. No provider request was physically cancelled. The workers used fixed expressions, and the decision to invite Flash was scripted. Earlier proof alone gives little evidence about sustained throughput or a speed advantage over Heuristic.

[Concurrent recovery](2026-12-26-author-context.md#working-during-the-review) finished sooner under a fixed delay but spent an extra grant. A retired reply still cost 10.704 s after proof through cleanup. This control cannot estimate the cost of real upstream cancellation.

[Only one of ten author reviews](2026-12-26-author-context.md) returned a policy. Nine fixed fallbacks succeeded. The planner received the rejection promptly but the incumbent left candidate workers idle during 93–134 s of inference. The aggregate timing difference is dominated by case 3. This evidence does not establish a general speedup or a reliable revision rate.

The [third early-review session](2026-12-26-arrival-review.md#completion-evidence) reached the 45 s query limit during cold reconstruction. A separate preparation call reproduced the decision. Rebuilding the history and answering a new board together can still time out.

[Early review](2026-12-26-arrival-review.md) verified four repairs and expiry verified two. Only one pair had matched proofs. None of the early replacements contributed to a proof. Six early replies consumed 332.677 slot seconds without being acted on. The [updated ledger](2026-12-26-review-at-zero.md) now permits review at zero grants. The old expiry plan would have withdrawn the historical winner in case 3. Live selection, the cost of the extra decision and reliable provider interruption remain open.

In the [selective review control](2026-12-26-selective-review.md), an independent worker waited for a scripted release and the deadline worker spent its next grant leaving. The later Flash test removed the artificial hold. The timer counts evaluation now. Observation latency, ready work and a running decision can still delay review.

The [refutation audit](2026-12-26-refutation-feedback.md) found one later worker prompt with a peer's rejection across ten sessions. The operator can reconstruct its source. We have no live evidence of whether a message naming the submitting worker improves subsequent decisions.

A [late decision](2026-12-26-generation-feedback.md#late-decisions-in-lain) using raw `if` on a second cutoff stayed pending. Its dependency trace reached a contradiction at a conditional. `plan:when` worked for branch networks and `select` for available values. [Policy recovery](2026-12-26-policy-recovery.md) handled this case in a scripted solve. The cause remains open. Recovery requires an alternate that can reconstruct its state. An unguarded failure or invalid alternate can still terminate a session.

Only one of five [command continuation pairs](2026-12-26-command-continuations.md) completed. The original process lost its logging reader and left no traceback. The later [five-pair comparison](2026-12-26-generation-feedback.md) finished with a private console file. It did not intentionally disconnect the reader.

In the [live worker comparison](2026-12-26-worker-choices.md) every Flash worker received the file it edited. One repeated the correct edit before seeing the sibling's rejection. Its final turn used the whole allowance on reasoning. The cause of the repeated edit remains open.

[Prioritizing a queued submission](2026-12-26-verification-priority.md) saved one decision in a scripted pair. A signal attached to a different action may now reach the deferred decision one turn earlier. The control did not reproduce the long evaluator restore or test live worker choices.

[The handoff comparison](2026-12-26-reactive-plans.md) stopped with zero completed pairs. A missing operation in the waiting fixture is corrected and the scripted path passed. Live confirmation is outstanding. In the successful arm the solver held a submit action behind an empty 15.380 s scheduling decision. The provider returned the correct choice in both arms. Neither answer controlled an allocation. No speed or reliability estimate is available.

In the [early planner test](2026-12-26-planner-questions.md), a fixed prompt omitted evidence delivered during inference. The plan saw the new signal but continued to prefer the reporter even after it left. Three candidates were available at cutoff. The [replay check](../experiments/world-search/observatory/deepswe/check_questions.clj) found two ways to offer work from that history. Neither has a live result. The sample lost one solution and the 30 s delivery delay was imposed.

[Flash policy authors](2026-12-26-turn-limits.md) exhausted both 512 and 1,536 tokens on reasoning in all five pairs. An output cap can limit occupancy while leaving the planner with no actionable progress. Keep time to a usable observation, time to verification and time to physical settlement separate. The live test contained no withdrawal or planner revision.

[Returning planner](2026-12-26-planner-review.md) missed its first live opportunity. Only the original worker reached the internal check. Despite the 60 s review budget, Flash spent 584 s generating. The receipt was still missing at task timeout. Physical capacity returned later. The single supplied trigger, estimate and scripted worker cannot establish that Flash would independently create an effective review strategy.

[Early review](2026-12-26-partial-progress.md) uses five fixed menus, simulated test output, a 30 s delay and a supplied Lain schedule. Outcomes measure one Flash choice per worker. They cannot establish autonomous changes to the orchestration strategy. Separate choices verified before the full result arrived from later successes, and keep incorrect choices and deferrals in the denominator.

[Citation timing](2026-12-26-citations.md#paired-observations) includes 37.317 s on average before the writer finished. The author was explicitly given a handoff task. The supplied plan allocated both readers and preferred citations for one. The exercise provides no matched successes or evidence about voluntary use during repair, and it waited for both readers by design.

[Journal lookup](2026-12-26-journal-index.md) used fixture labels, an explicit read step and five variations of one diagnostic. All five controls abstained. The first indexed decision took 79.539 s on average including startup. A preference can bypass that lookup when the plan knows a label, with only scripted evidence so far. The eight-entry preview can omit older evidence. Workers can page the index. The safety checks do not establish that a label is true or useful.

The [journal probe](2026-12-26-delegation.md) supplied the reference and forced a one-observation context. There are no paired repair successes. Timers wake a continuation after scheduling latency. Ancestor limits across replacement policies and hard tool interruption remain open. Older journals retain their recorded traces without reconstructed private entries.

On the [stopped open pilot](2026-12-26-open-blazux.md#stopped-by-request), final settlement lagged meter close by 331.917 seconds. An expired delegation cannot immediately reuse a draining inference slot. No request reached the larger token cap and no patch was submitted. Reasoning allowance alone cannot establish progress.

At [five minutes after the SCC dispatch](2026-12-26-open-blazux.md#what-the-original-trace-could-supply), workers had 20 tool results and no shared output. A time bound without a durable partial handoff can leave the orchestrator unable to reuse findings. All four model slots were occupied at that cutoff.

During the [first hour on SCC](2026-12-26-open-blazux.md#first-hour-as-a-baseline-for-self-improvement) the architect had no later turn to assess its original assignments. Worker feedback arrived promptly. This separates delivery to a worker from team-level reconsideration, but does not establish that more reviews would improve the grade or speed.

The [open Blazux pilot](2026-12-26-open-blazux.md) shares 32,768 tokens between reasoning and visible output. A longer allowance can delay tool feedback. At the first checkpoint only the DDB opening had reached the model. The first live Autolith request and paired performance remain unverified.

[Historical SWE timing](2026-12-26-paired-clocks.md) depends heavily on SymPy. Omitting Sphinx removes the resolution difference. Neither the old three issues nor scripted repairs measure the new author's live performance. DeepSWE has zero graded pairs.

The [interrupted SCC replies](2026-12-26-response-feedback.md) included 419.831 seconds on incomplete responses that still fail validation. A clearer error or an opportunity to reallocate may help. Neither the likelihood of recovery nor a speedup has been measured live.

[Reusable search results](2026-12-26-expansion.md) depend on an unchanged root, test and full witness columns. Reuse lives within the author evaluation. Only explicit strategy source persists across cold starts. Two small competing rules saved one tell in the chosen branch but both searches cost time. The scripted fixture leaves useful live adoption and end-to-end speed open.

[Reporting during a command](2026-12-26-action-signals.md) can let other workers start sooner. The sender may be mistaken or the new work redundant. An issued request cannot absorb a later message. A bounded decision window and context selection can omit an earlier report. The six cases use fixed responses and a delayed local result. Real contention, voluntary use and effects on live resolution remain open.

[Overlapping opening work](2026-12-26-mixed-opening.md) saved a scripted turn with a delayed probe. If the next useful decision depends on that result, waiting can still be preferable. No live observation establishes when Flash chooses either path, whether a speculative command pays for itself, or whether the added option affects response length. The 12 cases exercise one local repair. They cannot establish generality or speed against Heuristic.

The [interrupted SCC timing](2026-12-26-startup.md) shows reservations covering 97.4% of wall. This includes provider waiting and cancellation settlement. It does not isolate time generating tokens or demonstrate two independent workers exploring hypotheses. A continuation can return while inference is running. The first-tier JVM cap added delay even on short scripts. Its effect on real tasks remains unmeasured.

[Private opening instructions](2026-12-26-assignments.md) arrive only with a completed result. A withdrawn command never delivers its note. Context selection can drop the record or repeat stale guidance. Scripted replies establish delivery and independent verification. Actual agent uptake, additional token cost and any speed advantage remain unmeasured.

[Direct work](2026-12-26-direct-work.md) still needs a complete author response. Failure to emit any usable text remains possible. Truncation receives a generic program diagnostic. [One selection receipt](2026-12-26-ordered-selection.md) eliminated the extra mailbox exchanges. Preparing four independent effects still took 0.745 seconds inside a 1.361-second interval from reply to launch. The empty selection cost a median 9 ms more to process in paired checks. As in the [original controls](2026-12-26-tool-release.md), the peers spent most of their time sleeping. Contention during simultaneous builds, strategy selection by Flash and the effect on live resolution remain unmeasured.

[Peer notes](2026-12-26-peer-notes.md) are unverified claims. A reader can repeat them. Delivery depends on a later grant and context selection. Pending inference cannot receive a new note mid-request. A model may disregard useful evidence or trust a stale claim. The scripted probe saving measures the communication path. Live usage and effects on resolution remain open.

[Earlier first grants](2026-12-26-turn-setup.md) did not consistently reduce full wall time. Compiled revision and recovery controls spent an extra 3.265 and 4.168 seconds processing later receipts. Each pair shared the machine and was sampled once. The cause, peak memory impact and effect with live inference remain unknown. The endpoint digest alone omits the meter and bridge. Pin them separately.

The [open default](2026-12-26-endpoint.md) supports single-worker and concurrent first assignments. These were scripted. A separate author turn, the available roster and a bounded response still constrain the solve. The original SCC attempt used foreground and its prior runner. New settings reject that frozen configuration. Signal links show visibility only and can be absent across a gap in the recorded history.

[Early reconstruction](2026-12-26-prefetch.md) can spend CPU on a callback that a revision or a final proof makes unnecessary. It cannot remove the cost of processing a new observation. The prompt-reply control showed no gain. The interrupted SCC trace had no prior wakes to reconstruct at any of its four replacements. Effects on live inference throughput and peak memory remain unmeasured.

[Changing the task graph](2026-12-26-evolving.md) saved one scripted request in one comparison. The first decision after rejection still took 22.655 seconds. A full record match is conservative and a wording change can reopen work. An unchanged description can also hide new external conditions. The author must retract reports in that case. Reports remain advisory. The change survives inside the plan, while a new author declaration still supplies its own seed.

[Reusing the callback](2026-12-26-wake-cost.md) requires an explicit resample. The first call can cost more, particularly for a short plan or a replacement evaluator. Replaying all 38 interrupted SCC decisions saved only 0.580 seconds overall. The scripted solves keep worker responses fixed and cannot tell us whether Flash will choose a useful experiment or beat Heuristic.

[Per-decision briefs](2026-12-26-brief.md) cost 1.803 seconds of wall time in one direct scripted comparison. Fixed replies cannot establish their value to a model. A brief is an author claim. It can be wrong or incomplete. It reaches newly granted workers only, and the hosted site has not been updated.

[Independent source limits](2026-12-26-author-source.md) removed the 2,206-unit bottleneck for the open author. Generation, context, evaluator time and retained action limits still apply. The dispatcher protects its local names. Other networks sharing a scope can still collide. The scripted search plan spent 12.521 seconds more in orchestration than direct assignment. Voluntary use by Flash and its effect on live solve time are unmeasured.

[Tracked reports](2026-12-26-tracked-goals.md) survive eviction after observation. A missing event cannot be recovered, and a new plan starts from a new seed. Wake extension alone took 44.337 seconds in one repair. The policy in this control chose which premise to revisit. The failed product check alone could not establish which reading was wrong.

[Worker durations](2026-12-26-time-view.md) include preparation and delivery. A slow reply may still be useful. Snapshots can age during evaluation and the clock adds context. The scripted helper comparisons varied the budget and injected a delay. They establish neither a live speed advantage nor a reason to require a helper. The interrupted SCC provider took 101.414 seconds to settle its final cancellation.

[Explicit replacement](2026-12-26-focus.md) can discard a reply that would have been useful. The measured transport still held the slot until the terminal receipt. The one-slot timing was effectively tied. Real cancellation delay and the quality of voluntary decisions remain open. The ordinary selector keeps current requests. The new selector can withdraw model requests and leaves outstanding tools alone.

[Policy timers](2026-12-26-author-timer.md) now cover [tool-only waits](2026-12-26-tool-clock.md). A synchronous check or policy evaluation can delay delivery. The tool fixture delayed available output and allowed immediate cleanup after withdrawal. Real processes can take longer to drain. The earlier inference control recorded a 5.91-second gap between proof and retirement. Extra grants also compete for shared resources. Spontaneous use and net benefit with Flash remain open.

[Evaluator preparation](2026-12-26-renewal.md) can waste work after the final grant. Immediate feedback still incurred 4.19 seconds of startup wait. The interrupted SCC journal spent 29.85 seconds on all orders combined, so evaluator startup explains little of the total. The current controls leave actual inference concurrency and resource contention unmeasured.

The [nested graph](2026-12-26-goal-refinement.md) preserves dependencies and independent requests in controls. One cold order took 10.638 seconds. The final change for deeper nesting has decision replay coverage. Its end-to-end timing and spontaneous use by Flash are still unknown.

[Batched reports](2026-12-26-goal-batches.md) saved time across five follow-up decisions in one fixture. The extra initial graph cost can outweigh savings for short plans, and loss of support along a chain can take several passes. The scripted comparison leaves live resolution and speed open.

The [first goal replay](2026-12-26-goal-trees.md) used archived Flash source with controlled worker assignment and report inputs. The [combined replay](2026-12-26-goal-refinement.md) now connects the parent and child. Reports drawn solely from the last eight events can still expire.

[Command and revision](2026-12-26-alongside.md) can save a request, but the worker must judge whether the activities are independent. A valid command may run when the policy is rejected. A rejected worker proposal now leaves a private diagnostic, subject to normal context selection. The test delayed a local receipt. It cannot establish real command latency, model behavior or a benchmark advantage. The [reasoning-only Flash result](2026-12-26-experiments.md#guided-author-choice) remains unresolved.

[A scan](2026-12-26-scan.md) can remember a previously observed event. It cannot recover an event evicted before any decision saw it. The connected evaluator accepts at most 32 history entries including the opening. The example preserved a decision past eight signals and a rebuild. The extra callback cost exceeded the saving from a skipped scripted turn. Unprompted use and the effect on real solve time remain open.

[One ranking function](2026-12-26-select.md) worked for three scripted paths, including a false label and a rejected duplicate. A top-level `branch` name collided with an installed binding. Local cells passed the same control and the guide now explains the scope. The eight-row window can forget a condition. A pending peer keeps its lease even if a later ranking omits it. The ranking interface alone cannot guarantee persistent memory, immediate cancellation or a speed advantage.

The [rule replay](2026-12-26-rule-view.md) has two different programs with identical retained definitions, grants and continuation state flags. Neither the presence of a definition nor the flag measures the use of an individual rule. The current view has source for scripted runs only. Live Flash adoption, generalization and speed against Heuristic remain unmeasured for this profile.

The [late binding checks](2026-12-26-late-binding.md) covered the pending team and nested handoff in the [original example](2026-12-26-study.md). [Rule reuse](2026-12-26-rule-reuse.md) avoids repeated finite searches when the author supplies an appropriate key. The author must include every assumption that can change the learned rule. Overly broad keys can select a stale strategy. The retained path still has a 16-action limit. Timing against a model-driven baseline remains open.

[Open plans](2026-12-26-open.md) keep only eight public observations. A signal consumes a turn and carries no proof. A binding collision changed the first nested grant. Explicit local cells passed four naming variants. The scripts show the mechanism can work. They say nothing about how often Flash would use it, choose correct signals or avoid excess calls.

[Continuation checkpoints](2026-12-26-restart.md) cost 1.453 seconds of extra wall time in one warm pair. They helped in two pairs with a replacement evaluator. The author cannot infer a general cutoff from those cases. The earlier prompt told the planner to revise and suggested a role outside this roster. The revised brief permits keeping the strategy, but a planning turn still requires a complete program. No live evidence establishes that Flash chose or improved a strategy on this interface.

[Reserve recovery](2026-12-26-reserve.md) addresses a rejected patch after a successful probe. A synthetic verifier identified a wrong answer that a patch application check would accept. A separate public objective is necessary to detect such errors while solving. Reconstruction cost 8.558 s inside a 14.617 s order after a cold evaluator replacement. The bounded timeline can forget a miss received after selection.

[Incremental selection](2026-12-26-incremental.md) assumes meaningful shared exit codes. A long observation stream can push an unresolved probe out of the eight-event window. Exit 0 can select a branch that subsequently fails verification. The first worker learns the race syntax from a requested source comment. A real author may omit it. The shared author hint about inviting the architect is conditional on roster membership in this profile. These limitations remain unmeasured with Flash.

[Flash reached the completion limit](2026-12-26-experiments.md#guided-author-choice) in one guided, planner-only turn, as it did in [SCC](2026-12-26-pilot.md#author-and-worker-clocks). The new test included an example and a cheaper direct option. Zero visible characters prevent any conclusion about preference. The full 415.202 s elapsed before the diagnostic stopped without a solver. A single call cannot isolate the effect of the prompt, task or inference settings.

[Two controlled decisions](2026-12-26-experiments.md) used shared exits and a repeated patch to rank routes. The score was scripted. The sample prompt explicitly teaches a comparison. Live adoption, causal improvement and retention across independent solves remain unverified. The observation window holds eight events. Older facts require an explicit continuation or retained source.

[The revised agenda](2026-12-26-agenda.md#matched-scheduling-cost) reduced mean order time to 26.586 s in the scripted control. About 49% of wall remains in orders, including 8.663 s for one evaluator replacement. Four accepted revisions supplied no recorded trial or retained strategy winner. Patch failure alone cannot teach the agent which orchestration choice caused a delay.

The [planner-first control](2026-12-26-agenda.md) supersedes the integration failure below. A rejected planning turn still costs one call. Two invalid author replies ended unverified in a scripted test. Live Flash may spend its budget on reasoning again. Reusable scheduling still took 44.474 s across all orders in the latest scripted control. An author report can guide eligibility but cannot establish a fact about the underlying task.

[Agenda integration](2026-12-26-adaptive.md#dependency-control) failed on the initial order despite passing isolated checks of the example task graph. The optional agenda package has no verified end-to-end result.

[SCC concurrency](2026-12-26-adaptive.md) reached two provider reservations with only one solver. The previous fallback continues to request one worker per order after a rejected proposal. The alternative uses cumulative failures and a token estimate. It needs a new worker order to widen. Isolated controls cover multiple goals, while the live adapter still labels every solver with the same candidate goal.

[SCC author failure](2026-12-26-pilot.md#author-and-worker-clocks). The first live author spent all 12,288 output tokens on reasoning with zero visible bytes. The incumbent solver continued. Measure the opportunity cost of an occupied slot and the rate of usable revisions before preferring concurrent authorship.

[SCC opening](2026-12-26-pilot.md#measured-opening) recovered after an invalid first action. The trace confirms direct diagnostic delivery and two shell observations. Concurrency alone cannot establish that an authored policy helped. Check adopted revisions, branch progress and independent grades at completion.

[Worker-first Git handoffs](2026-12-26-assembly.md#measured-clocks) took 15.905–16.045 s to dispatch the first worker on a small scripted repository. Interpreter and workspace startup account for most of that interval. Live model proposal quality and the effect on matched task times remain unknown.

[Worker-first controls](2026-12-26-foreground.md) cost 14.526 s outside overlapping reservations in one scripted comparison. Earlier proof still left a live charge. The initial isolated predicate failed before dispatch and was replaced with a supported roster check. The prefix assumes the current two-part effect loop. The arithmetic controls cannot estimate inference contention, live author success or task resolution.

[Timing and input checks](2026-12-26-pilot.md) passed offline. The shared clock includes disk setup. The current initial rule can spend two calls on rejected author proposals and end unverified. The live comparison and successful live strategy revision remain unmeasured.

[Offline tools](2026-12-25-toolchains.md) exposed two failures with forced local Go 1.25.5. Cached Go 1.25.7 passed both ytt checks. The PATH check found no rg and only two images with pytest. The five-workspace layout cost 39.142 s outside the passing commands across nine images versus 8.162 s with one workspace. The active CPU grants differed. The comparison still needs frozen launch settings and live task outcomes.

[Forced retirement](2026-12-25-promotion.md#forced-exit-and-trace-integrity) exposed a stale collector link after worker loss. The corrected owner reconnected the recorded child prefix. A partial record is preserved and flagged. The known-patch control proves one Go build and grade. Remaining toolchains, a live solver-produced patch and successful model-authored revision remain unverified.

[The first SCC handoff](2026-12-25-forks.md#grading-boundary) exceeded the 8 MiB command limit. A separate clean grade passed capture with a verifier-only 32 MiB limit. Oversized responses still interrupt grading. The five-workspace control also exposed a missing return of four units in its clean fixture. The corrected setup clock excludes collection and grading. Reuse has only been measured on SCC.

[Private disk images](2026-12-25-volume.md) keep repository growth off temporary memory. Seeding one Obsidian worktree took 45.052 s. Five serialized copies could dominate a short attempt. Sparse files do not guarantee backing space against unrelated loads. Resource accounting for the host filesystem processes and forced teardown needs more evidence.

[Parallel review](2026-12-25-concurrent.md) overlapped 1.762 s of scripted reservations. It still took 1.422 s longer to verify than immediate recovery alone. The author was scripted, validation happened at different cursors and one cold observation per policy gives no reliability estimate. A live speed benefit is unproven.

[One live author call](2026-12-25-transfer.md#live-result) held its slot for 313.925 s and produced an unevaluable rule. Correcting its call syntax still left an exact match that failed on new evidence. The revised prompt and fallback passed offline controls. Their effect on live latency and answers is unknown.

[The local storage driver](2026-12-25-storage.md#local-constraints) rejected writable-layer quotas and the user disk service denied a temporary file-backed mount. The bounded temporary layout charges all writes to RAM and hides the original /app. Keep it out of the matched pilot until project seeding, cache access and equivalent resources are verified. No task or generation ran.

[Both clients passed the synthetic handoff](2026-12-25-delivery.md) and 12 altered copies failed audit. The 17.435 s scripted wall gap includes a 14.515 s gap by the first tool report. The clients mark that event differently. The real task cost, aggregate disk enforcement, common tool coverage and live adaptation remain open. The import fix has offline regression coverage only.

[The first grant](2026-12-25-opening.md) still took 12.854 s cold, including 6.134 s for interpreter startup and 2.482 s for counted setup. A single opening per version cannot predict task speed or the aggregate memory cost of concurrent reservations. The [launch gates](2026-12-25-deepswe.md#proposed-controls-and-launch-gates) remain open. No campaign or retry was started.

The [new supervisor](2026-12-25-lifetime.md) recovered the two disposable crash cases. A clean delivery reached an incomplete synthetic test archive and the separate grade does not close the uninterrupted grading gate. Both real clients still need evidence under this owner. Enforce the task-wide 20,480 MiB storage limit on the local overlay2 and ext4 stack. The [cold path](2026-12-25-lifetime.md#cold-startup-timing) spent 6.126 s in interpreter startup and 3.332 s in the first allocation. The time before resizing the collector during split needs a finer breakdown.

The [scripted task deliveries](2026-12-25-adapter.md) exposed an unavailable operation in the isolated Lain rule and a native client startup failure. The corrected ACP client needs DAC_OVERRIDE to read the private mounted seed and reach the socket. Keep that exception confined to the client. DDB spent 17.054 s reaching its first grant and opened four worker containers to run one worker. The [new recovery checks](2026-12-25-lifetime.md) cover abrupt exit in a disposable control. A live author has yet to demonstrate successful transfer of the revised ranking rule.

The [live ranking turn](2026-12-25-provider.md#why-ddb-failed) returned a task answer instead of Lain. It exhausted one of two grants. The revised prompt fits, but authoring and transfer need live evidence. Confirm comparable task access, multi-log limits and aggregate disk ceilings before the pilot. The synthetic DDB check spent 25.254 s outside provider reservations.

[Long histories](2026-12-25-history.md) worked at 512 active rows with short labels. The 32,768-character assembled source limit can bind first. A 512-row turn after retention still took 5.126 s to dispatch. Dense dependencies can trigger many individual walks. The offline exercise measured one scripted rejection and withdrawal.

[Observed failure selection](2026-12-25-outcomes.md) recovered a new diagnostic in one scripted task. Some nonzero exits are expected. Test unnecessary revisions and their cost on longer histories. The two ranking comparisons alone took 6.020 s. The isolated policy vocabulary is narrower than the trusted runtime. An unsupported expression stopped the first fixture.

The [owner controls](2026-12-25-ownership.md) cover interruption with an intact driver. Model admission can close during a synchronous call, but that call can delay physical cleanup. The lost stream retained 12,367 tokens locally. A [subsequent supervised exercise](2026-12-25-recovery.md) preserved a separate outstanding request across an abrupt exit. The [supervisor](2026-12-25-supervision.md) then observed terminal usage directly from scripted streams after both OpenSession and ACP driver exits. Verify the deployed provider’s terminal usage under disconnect and timeout. [DDB shell reads](2026-12-25-streams.md) now bound host retention and preserve access to two output windows. [The ACP channel](2026-12-25-native-output.md) now limits messages and total traffic. Autolith retained the full merged log in this fixture. DDB could retrieve only the beginning and end of each stream. [Both later reads reached a hidden value](2026-12-25-retained.md) after DDB requested temporary storage. The shared DDB file ceiling and the native log capture limit have different scopes. Verify aggregate storage, behavior across many simultaneous results and supervisor failure.

The [feedback timing study](2026-12-25-latency.md) recorded about 16 s before the first request and another 22.4 s in handoff and verification. Only three orders were deferred. [A matched reuse control](2026-12-25-warm.md) reduced first dispatch to 4.57 s on average. Measure memory growth over many solves, support maintenance and time to first verified solution with independent samples. Keep one-shot synthetic timing separate from any resolution comparison.

The [meter controls](2026-12-25-deepswe.md#shared-inference-budget) used real prompt counts and simulated completions. The tokenizer needs the same assistant history conversion as the deployed chat endpoint. Recalibrate on server or template changes. Missing provider evidence freezes the attempt with an unresolved reservation. Confirm physical release before reusing capacity. The six-call test limit and 66,560-token total are fixture settings. The [combined fixture](2026-12-25-combined.md) covers scripted overlap on the success path. The [dialogue controls](2026-12-25-dialogue.md) handled queued arrivals and repeated tools. They used scripted messages, a fixed command allowlist and one short task. A settled receipt-only failure does not prove physical retirement under budget exhaustion, timeout or disconnect. Bound aggregate disk use and check the new ACP limits on longer interactions before exposing general commands. The first scripted request took about 16 seconds from a cold session. Real model latency remains unmeasured on this path.

The [ACP stop check](2026-12-25-deepswe.md#resource-and-cancellation-evidence) observed a child still writing after a cancelled prompt and session close. Owned disposable containers passed separate timeout and disconnect checks. Harbor task ownership and storage enforcement still need verification. The scripted workspace budget sums measured tool cgroup limits. Host and inference costs sit outside those limits. The original workspace driver receives all model replies before checking tool results.

The [native verifier controls](2026-12-25-deepswe.md#native-verifier-controls) recovered the expected binary outcomes. Four clean bases omitted scores for 276 individual new checks after collection, compilation or file-level failures. Preserve raw suite results when attributing errors. The controls used direct Docker, with no storage quota. The separate ARM64 build has no official timing or grader equivalence claim.

All [nine GX10 images](2026-12-25-deepswe.md#native-gx10-task-images) passed offline checks. The [official HTTPX image under QEMU](2026-12-25-deepswe.md#official-image-under-emulation) crashes in grep on this host. The ARM64 rebuild has 21 package differences. Check grader parity and timing before drawing comparisons. The [synthetic Harbor exchange](2026-12-25-deepswe.md#common-submission-control) carried the correct patch despite an artifact overlap warning. Enforce the same digest checks on real tasks. The two HTTPX assignments share one repository snapshot.

The [counted dispatch control](2026-12-25-context.md#counted-dispatch-through-opensession) uses real tokenization and scripted completions. A 112,000-character record took 1.080 s to archive. Counting can hold the bridge while unrelated replies arrive. Individual row estimates include template overhead, so fitting packets can be refused.

The [revision control](2026-12-25-context.md#isolated-view-revisions) used a scripted author, trusted targets and a small history. The [new feedback path](2026-12-25-feedback.md) lets Lain choose whether to revise and restore. That study supplied validation citations. Observed mode can derive them from visible tool outcomes. Coverage on two cursors can reward an overspecialized rule. An accepted rule can later fail or exceed the current row or source limits. The current turn then uses the default ranking. The trial and allocation callbacks share an isolated worker pool and can delay each other. Redacted traces still reveal counts, timing and dependency shape. Keep them private. Live authorship, sustained memory pressure, and lower time to verified completion remain open.

The [live allocation author](2026-12-25-flash-session.md#what-the-author-did) never supplied a valid revision. Five calls were still pending at verification, two ran out of tokens during reasoning and the remaining response omitted the allocation definitions. Separate the author's goal from solver instructions and identify truncation before asking for a correction. The [continuation runner](../experiments/world-search/search/runner.lain) passes controlled session checks. The Flash driver still owns its model and shell loop. No speed or live adaptation claim follows from the runner tests.

The [redacted replay](2026-12-25-flash-session.md#replay-the-submission-interval) tracks public passes since the latest edit. If a worker restores identical files later, the private digest audit can recognize the earlier pass. Use the private audit for matched timings.

[Submission delays](2026-12-25-flash-session.md#where-time-went-after-a-public-pass) continued after workers received explicit feedback. Treat preserved feedback and the resulting action as separate checks. Public success can precede edits and held-out failure. A faster handoff must preserve explicit submission and independent grading.

Flash still [trims chat by position](2026-12-25-flash-session.md#context-and-agent-turns). None of the [24 historical assignments](2026-12-25-flash-session.md#historical-context-pressure) exercised that path. Old diagnostics could disappear from a long prompt even though the search remembers a rejected package. [Test a shared Lain context policy](PLAN.md#context-selection-after-the-flash-comparison) on deliberately long and short histories after the campaign report. Inspect evidence delivered to each role, stale references and total cost including retrieval and policy trials.

The [Flash solve controls](2026-12-25-flash-session.md#offline-controls) cover one driver with scripted policies. Measure actual changes of grant after a live author's reply, time spent in callbacks, useful work lost to withdrawal and outstanding calls at submission. The shared API still needs evidence on another domain. The current provider pool is scoped to one sequential bridge solve. After full shutdown the campaign checks for an idle provider before the next task.

The [original concurrent controls](2026-12-25-allocation.md#cost-of-processing-results) exposed waits of 15.744 and 9.051 s after a worker completed. [Author-selected coverage](2026-12-25-allocation.md#waiting-when-active-workers-cover-every-ready-goal) shortened both waits in the matched follow-up. It can postpone a useful competitor until a wake. Processing two passes together took 18.579 s on one decision. More than 99% of callback time was inside child World extension and execution. Parsing, compilation, propagation and authored work are still combined. The 32-row window can leave an old claim unresolved. Multiple successful policies for one goal need an explicit preference rule. Live speed, choice quality and resolution remain unverified.

The [first strategy comparison](2026-12-25-allocation.md#where-the-callback-time-went) measured eligible authors. A [second control](2026-12-25-allocation.md#using-a-verified-repair-on-a-second-goal) used the winning rule on another goal with different authors. That example tracks one repair at a time. In the replacement case, policy callbacks took 21.489 of 48.920 s despite five declaration cache hits.

The [Flash submission timeline](2026-12-25-flash-slots.md#time-from-passing-checks-to-submission) shows that all 12 winning workers received submission instructions. Both eight-slot Almanac winners sent `ready` to the shell once before submitting correctly. The extra checks on unchanged files dominated the first delay. Their value on other tasks remains unknown. The [trace reconciliation](2026-12-25-flash-slots.md#issued-requests-and-consumed-replies) also found one recorded response that the solver never consumed. Client I/O failures and outstanding requests leave server work unmeasured. Use the issued counts for request volume and label token totals by the replies they include.

The [shared pool](2026-12-25-allocation.md#shared-provider-and-queued-feedback) retains unresolved requests across solves within one process. It cannot track independent clients or survive a process restart. The loopback server supports an independent release channel. Blazux has no verified equivalent. A lost request can therefore occupy capacity indefinitely. [Another author can finish](2026-12-25-allocation.md#worker-disconnection-during-search) if it already has a slot or one becomes available. An architect that disconnects before supplying a graph leaves no plan to execute. The queued feedback option skipped a callback in a scripted case. End-to-end performance with live authors remains unmeasured.

The [completed slot comparison](2026-12-25-flash-slots.md#original-and-continuation-results) covers three projects repeated twice. [Omitting Aplenty](2026-12-25-flash-slots.md#sensitivity-to-the-projects-included) reverses the timing result. The four-slot lead fell from 1.61× on two matches to 1.06× on three when Snailfish joined the matched set. The execution order reversed, one trial restarted after a thermal stop and cooling was added between second-pass trials. None of these effects can be isolated. The selected files passed much earlier than the handoff on one eight-slot run, while a different public pass failed independent grading. The tradeoff between prompt handoff and correctness remains open.

The archived [pass2 audit](2026-12-25-flash-slots.md#reconciliation-of-the-three-launches) prints a growing elapsed time for an unfinished journal when an interrupted terminal exists. Use the launcher and watchdog timestamps for that attempt. The completed archive independently passed its twelve-grade audit.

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
