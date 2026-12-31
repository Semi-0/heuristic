# Plan and acceptance gates

Keep the [choice controls](2026-12-31-implicit-hypotheses.md) for shared families, explicit ordering, malformed markers and equivalent support when extending the live driver.

For [incremental search](2026-12-31-ddb-general.md), require fresh replay for programs with observable changes to topology, effects or report counters. Broader reuse needs a dependency certificate for those reads.

Keep the [wired endpoint controls](2026-12-31-ddb-cell.md) when extending inference to more networks. Test domain growth against fresh solves and invalidate proofs of exhaustion before reusing prior results.

Use the [bare World and depth controls](2026-12-30-ddb-jumps.md) to evaluate the cost of each tell and wide early failures. Preserve the observed branch order, evidence, late binding and compound report fields.

Use the [single-tell controls](2026-12-30-ddb-requirements.md) to isolate costs of connected arithmetic. Preserve evidence and parent isolation. Include setup in the measured search.

Use the [fixed-kernel trace](2026-12-30-ddb-selection.md) to separate setup, child extension and classification. Retain the same evidence, no-goods and independent work. Check branch limits, unsupported wires and late closures before accepting a change.

Check the mapping between the [compiler application ID and structured relation key](2026-12-30-uuid-reuse.md#what-the-compiler-already-knows) before adding a new index. Verify frame and environment identity with late operators.

Use the [call-graph cost breakdown](2026-12-30-uuid-reuse.md) to test demand-driven graph maintenance. Verify late inspection, call graph completeness, stale support and search answers together.

Check [UUID reuse](2026-12-30-ttms-validation.md) across forks and peers before changing accessor addressing. Require the exact same ID for each derivation and a bound on retained data.

Use the [combined profile](2026-12-30-queue-profile.md) to test exact-field validation, application indexing and accessor ID reuse separately. Check dynamic returns, ambiguity and decision traces before adopting any of these proposals.

For further [lexical lookup](2026-12-30-nearest-cell.md) work, check whether indexing fallback candidates pays for its maintenance while preserving dynamic ambiguity, pending cells and shadowing.

Check [allocation hotspots](2026-12-30-search-memory.md) with one change per run and verify ordering, answers and learned conflicts.

Use the [opt-in intensity comparison](2026-12-30-intensity.md) as a local reference for future profiling. Compare complete decision traces and all six answer sets before attributing any change to search policy.

Compare future [World Search profiles](2026-12-30-lexical-removal.md) against the migrated kernel using identical witnesses, no-good checks and setup counts.

Use the [December 30 measurements](2026-12-30-world-search-costs.md) to check optimizations on both a conflict-free query and Pythagorean search. Preserve validated answers, proof soundness, search counts and the distinction between first success and exhaustion.

The [first-answer gate](2026-12-30-goal-cells.md#first-answer-and-branch-skipping) separates termination at a witness, early rejection of a subtree and pruning via a learned nogood.

The [wire gate](2026-12-30-goal-cells.md#local-strategies-and-bidirectional-constraints) checks that local order preserves answers and the strongest handler distinguishes agreement, contradiction and a fixed target alone.

The [shared-choice gate](2026-12-30-goal-cells.md#shared-input-choices) requires one decision per family, rejection of incompatible calls and early repair while another predicate is pending.

The branch-budget gate covers zero, exact exhaustion, partial answers, unsatisfiability, and nogood reuse at the last tell. Lazy-answer gates cover a forward slot consumer and a later implementation delivered through a partial object. [Executable controls](../experiments/world-search/tests/search_test.clj)

The goal-cell gate covers late implementations, a mixed finite-domain and closure search, an unreachable arithmetic goal and the identity of the compiled cell across publications. [Regression tests](../experiments/world-search/tests/search_test.clj)

The hypothetical-network fixture checks every combination against an arithmetic oracle, a versioned choice through withdrawal and restoration, an unreachable target, and an irrelevant decision. [Executable checks](../experiments/world-search/tests/search_test.clj)

**Paused on December 28 for [architecture review](2026-12-28-ddb-evidence.md#where-the-current-design-departs-from-the-goal).** The remaining gates document research questions. The user stopped the SCC campaign and deferred a redesign. Leave the decoder unchanged and start no further runs pending a new decision.

## Archived SCC plans and acceptance gates

The December 28 stop supersedes all earlier SCC launch and continuation instructions below, including the direction to continue autonomously until success.

After an [action history change](2026-12-28-ddb-evidence.md), check both a saved assistant action and a rejected draft with the serving tokenizer. Verify the exact final message list and count, sibling isolation and physical lease release.

For [action recovery](2026-12-28-ddb-evidence.md), check the actual private assistant history, newly confirmed drafts, executed commands and terminal grade. Track whether a discovery check led to a behavioral prediction and which independent work remained after any refutation.

The [open goal graph](DDB-GOAL.md#how-the-goal-graph-organizes-work) should determine how the team organizes its work. Test an agent-discovered shared prerequisite, a change in assignments, selective recovery and preserved independent evidence. Vary worker identities and available slots. Keep this architecture check distinct from a benchmark grade.

The [two controlled schedules](2026-12-28-ddb-evidence.md) exercised [local bindings and parent queries](DDB-GOAL.md#distributed-context-in-lain), shadowing, stale replies and selective recovery. Next trace how a live child uses an answer, whether it can continue independent work while waiting, and which descendants must reconsider a revised fact.

**December 28 priority**. [DDB research](DDB-GOAL.md) guides solver development. Verify actual Lain trials on named predictions, a changed decision after counterevidence, retention of a successful sibling, isolation of private observations and behavior on old, missing and inconclusive evidence. Compare decisions on identical observations. Keep the current SCC assignment frozen. The active benchmark scope is the first task only.

Report [SCC task success and planner search evidence](2026-12-28-scc-pair.md) separately. For a claim of planner backtracking, identify the hypothesis, its check, the recorded contradiction and the dependent choice that changed. Count worker reassignments and candidate export failures separately. The official grader remains the judge of task success.

For the [SCC DDB run with JSON actions](2026-12-28-scc-pair.md), compare request formats with actual grants and check error delivery, checkpoint and deadline status, official grade, final settlement and cleanup. Any successful result here and the earlier Autolith pass are separate trials. Stop at the first independently verified DDB success and keep the other tasks pending.

After [the conflicting planner action](2026-12-28-scc-pair.md), require a private rejection, no partial stop or note, a preserved worker deadline and a new planner grant in the archived replay. Continue the DDB-only SCC run with its original task and verifier. Retain every outcome.

The [07:02 DDB attempt](2026-12-28-scc-pair.md) tests whether larger private command results reach actual worker messages. Verify delivery by reference and content, the independent grade, usage, completion and cleanup. Only a verified SCC reward of 1 meets the DDB goal.

After the [03:29 thermal interruption](2026-12-28-scc-pair.md), the user asked to turn off watchdog cancellation. Preserve the interrupted ledger, verify the host and use a separate freeze and ledger for DDB on SCC task 1. Keep the completion observation, cgroup quotas and independent grader. Stop at a verified reward of 1. Leave Autolith and the other nine tasks alone.

Autolith passed the [first SCC task](2026-12-28-scc-pair.md). The user requested a DDB follow-up after the recovery fix. Continue on DDB SCC alone, preserve each result, verify any official reward independently and stop at success. The separate freeze precludes a matched speedup with the earlier Autolith result.

December 28. Continue [SCC pair 1](2026-12-28-scc-pair.md) autonomously under the user's latest instruction. Audit DDB fully before Autolith. An interruption or unresolved settlement stops the affected comparison. Resolve infrastructure faults before a fresh attempt. Preserve all outcomes separately. Check official grades and report both clients. Stop on success on the first benchmark task.

The [adaptive SCC pair](2026-12-27-scc-pair.md) stopped on DDB's scheduler exception. The run stays closed even though accounting reconciled. A new comparison requires fresh authorization, frozen inputs and a separate ledger. Only a clean DDB terminal permits Autolith to start. Keep one attempt per arm and accept the official grades.

The user requested a [fresh SCC pair](2026-12-27-scc-pair.md) after the earlier ungraded runs. Freeze the new profile and adaptive context handling through both assignments. Audit each terminal, grade, settlement and cleanup. Only the official grader determines a pass. Compare speed only if both pass. Leave the other nine tasks pending.

[Shared worker plans](2026-12-27-parallel-plans.md) passed both archived repairs and seven controls with exact archived clocks. The [SCC comparison](2026-12-27-scc-pair.md) is closed. DDB ended after two rejected opening programs. Autolith stopped after a context refusal and a native prompt error. Both meters reconciled to the campaign ledger. Neither client reached grading. A matched speed comparison requires two verified passing submissions and remains unavailable. No retries or additional assignments. Nine tasks remain pending.

[Reusing a Lain row traversal](2026-12-27-isolated-cost.md) reduced the custom path's controlled wall time by 33.5%. On an authorized live assignment measure decision latency, evaluator reuse, time from feedback to changed work and the full cost to proof or timeout. Preserve the same explicit resource limits on both clients.

[The custom milestone controller](2026-12-27-review-backlog.md) locates a cost in isolated world extension. Compare the same declaration and observations before and after any optimization, retaining lexical bindings, late-bound inputs, lease identity, questions, deadlines and private evidence. Account separately for process replacement, restoration, fresh evaluation and final transformation.

[A rejection during an older review](2026-12-27-review-backlog.md) reached the first eligible planner turn on a controlled clock. On a live task measure release, regrant, actual delivery, the chosen response and the worker's next action. Include any extra planning and effects on independent work.

[The single-slot check](2026-12-27-deferred-review.md) exercised an expiry across withdrawal, latency in releasing the slot and the next planner grant. On an authorized live assignment measure actual expiry, withdrawal, release, planner context and response separately. Record the cost of each redeployment and whether the independent work survived.

[Archived handoffs](2026-12-27-offer-cost.md) measured how much of each delivery interval was spent scheduling. On matched assignments report the intersection with inference, first deliveries, subsequent actions and retired replies. Separate per-recipient timing from total time on the task clock.

[Prepared Lain scheduling](2026-12-27-offer-cost.md) passed 14 full offer comparisons, 24 archived decision checks and ten mocked pair bindings. In a future authorized pair, measure policy opening, time to each context, actual worker response, proof and release. Include every timed-out or retired call in the accounting.

[Reopening completed domains](2026-12-27-revisit.md) passed fixed examples and one guarded order. On repeated workloads compare total time through the grant, retained memory and number of new assignments across the same edit histories. Count any evaluator timeouts. The matched DeepSWE comparison is still open.

[A live review shared the first worker grant](2026-12-27-live-first-receipt.md). Measure what fraction of reviews arrive before a useful next action, what replies change subsequent requests, and the cost of unused calls. In a future authorized pair include verification and release on both sides. A lower time to context does not establish a lower time to proof.

On the next authorized trial, compare [eligibility on the first tool receipt](2026-12-27-first-receipt.md) with actual grant time, planner context, action and delivery. Count incomplete evidence, retired replies, calls and wall through release. One successful command can arrive before another worker's failure.

Use [one private Lain completion worker](2026-12-27-private-wake.md) per authorized assignment. Confirm a fresh start and exact live unit before attaching the graph. Verify CLI submission, actual thread wake and assignment outcome separately. The next measurement still requires authorization for a fresh SCC pair.

[Before another SCC pair](2026-12-27-paired-observer.md), arrange reliable completion delivery and use the exact watchdog identity for both observer and follow-up. The previous authorization ended with unresolved accounting. A fresh comparison needs separate authorization.

[A controlled interrupt](2026-12-27-interrupt.md) preserved the sibling's grant, original deadline and tool evidence. On live runs record whether the planner sends a note, interrupts, redirects or keeps current work. Count actual delivery, discarded model time and settlement. The choice belongs to the planner.

[Both live reviews received the exit status](2026-12-27-early-opening.md). The worker corrected its own command before another turn. Separate signal acceptance, downstream receipt and use. The next benchmark milestone remains a fresh authorized SCC pair with independent grades and complete timing.

[A smaller initial grant](2026-12-27-early-opening.md) keeps the worker choice open. Compare time to the first command and through proof, failed proposals, actual review evidence, worker grants and completion overhead before interpreting the new measurement. The live check reuses the same local repair. A matched DeepSWE trial still needs a fresh pair.

[Direct-command feedback](2026-12-27-dispatch-outcome.md) passed replay. On the next authorized pair, measure time to first command, time from feedback to actual planner action, verification, release and official grades. Assess one pair before expanding.

[The first all-live run of the paced profile](2026-12-27-live-pace.md) passed after an invalid declaration and a failed command. Measure time to first useful work separately from opening deadline compliance. Preserve private content while testing whether the planner can see the outcome of a dispatch.

Use the [paired accounting stage](2026-12-27-paired-settlement.md) for a fresh comparison. Require real terminal receipts, provider health, a clean supply, verified retirement and an independent grade before interpreting the result. Solver timeout remains a timeout even when final accounting succeeds.

[DeepSWE readiness](2026-12-27-paced.md) covers both clients and an offline opening. The next measurement needs a fresh paired authorization, a live opening inside 900 s, verified client settlement, independent grading and full wall times. Assess the first pair before expanding.

[One failed hypothesis](2026-12-27-refutation-review.md) reached the planner, triggered a Flash-authored Lain replacement and led to independent proof. The previous policy would have granted the refuted worker another turn. Next evaluate time spent in long worker inference and review cadence. Preserve timely replanning after new evidence and the ability to choose the team. Measure work displaced by reviews, remaining grants for checks and actual time to proof on matched successes. A single fixed-candidate repair gives no population estimate.

[The live planner changed an assignment](2026-12-27-live-reviews.md) and its worker received one of two changes. Next establish whether feedback changes downstream work on an unresolved hypothesis. Keep the planner free to yield. Measure receipt, time to the next independent check, redundant work, accepted redirections and proof separately. A verified preselected patch does not fulfill the DeepSWE comparison.

[A JSON object alone did not steer the worker](2026-12-27-structured.md). The action forms now reach the end of the planner prompt in an optional Lain profile. A future live check should distinguish an admitted yield, an accepted signal with a matching effect, a valid replacement and an invalid reply. Record when a rejection reaches the planner, whether the next decision corrects it, and elapsed time to actual worker receipt or state change. Keep deadlines anchored to dispatch. The benchmark comparison still needs matched official grades and full accounting.

[JSON object mode](2026-12-27-deliberation.md) passed the offline grant and transport check. On a future live review verify the actual constrained request, finish reason, admitted decision, effect on the worker, proof and settlement. Receipt of a valid yield demonstrates a decision. A claim of steering also requires an applied intervention.

[The bounded Flash review](2026-12-27-deliberation.md) reached the harness before the worker returned, but ended with a cut action. Check answer syntax independently of policy choice, preserving signals, yield and complete arbitrary revisions. Keep measuring time to the first applied intervention, proof and settlement.

[The revised question expired](2026-12-27-questioned.md). Measure time from dispatch to an actionable review and from withdrawal to actual release. Require a real accepted intervention to claim live steering. Confirm the full charge or verified cancellation before counting a slot free. Keep the optional watch comparison separate from task performance.

[A live Flash review reached the running task](2026-12-27-dispatch-history.md). The worker submitted successfully, but the planner's action was invalid. Count a timely intervention only when a permitted response changes the plan or reaches the worker. Measure latency to the accepted effect and the cost of processing additional orders while receipts queue.

[Flash selected a team without a supplied opening](2026-12-27-open-choice.md). A separate offline check delivered a planner hint during a silent first command. Keep live supervision as an open gate. Measure the extra order cost on fast starts, time to actionable feedback, actual worker response and independent verification. Compare matched DeepSWE assignments with Autolith only when the pair is eligible.

[The overlap constructor](2026-12-27-planner-context.md) recovered a useful recorded revision in a controlled replay. The next live test should separate the agent's selection of the policy from use of a supplied opening. Compare time to actionable evidence, retained calls, fallback work, verification and full settlement. The paired DeepSWE goal remains open.

[One fresh review](2026-12-27-planner-context.md) tests whether the planner acts on a scoped rejection before the supplied deadline. Distinguish replies, admitted changes, actual worker grants and the independent proof.

[The reusable Lain supervisor](2026-12-27-offer-session.md) preserved nine controlled decisions and the same verified patch. Keep the planner and replacement latencies separate. Remaining evidence includes timely intervention by a fresh planner, reliable settlement and matched verified solutions under comparable budgets.

[A guarded full-plan revision](2026-12-27-portfolio-guard.md) exercises both the scheduler and the ordinary client. Count all evaluation, restoration and release time. Require fresh reviewer input, an unchanged deadline through a pause, a verifiable worker change after refutation, and no new grants after closure. Measure live reliability and matched resolution separately.

[A saved Flash revision](2026-12-27-portfolio-session.md) changed the team through a staged standard client. Keep review and milestone deadlines visible across whole-plan replacements, then measure fresh planner decisions, time to evidence, useful work after intervention, proof and settlement separately. A measured comparison still requires independently graded matched tasks.

[A supplied standby policy](2026-12-27-supervised-flash.md) dispatched a live worker before either earlier inference settled. That worker reached proof. A replay without the timeout edit issued no grant. Keep this as evidence for dispatch under delay. The remaining gates include agent-selected milestones and contingency plans in open work, timely live planner direction, lower post-proof cost, and matched independent DeepSWE grades.

[A missed review](2026-12-27-supervised-transfer.md) can now trigger an author-selected standby in replay. The remaining live gate is to observe a timely grant and a changed worker action after the trigger, with the old lease still accounted for. Measure proof, settlement and the effect on resolution separately. The matched DeepSWE comparison with Autolith is open.

[Supervision](2026-12-27-supervision.md) passed scripted control, expiry, retirement and prompt delivery. The live gate is a planner changing a worker action within a small milestone with evidence of a useful outcome. Include decision and release cost. A matched Autolith comparison remains open.

[A live answer](2026-12-27-answer-handoff.md) changed one worker grant on a controlled repair. Verify bounded planner and worker steps with dynamic pause, resume, redirection and stop. Require accurate accounting of late effects and compare proof and wall time on matched workloads before claiming an improvement.

For [planner-to-worker feedback](2026-12-27-policy-prefix.md), measure evidence delivery and whether the planner changes any subsequent action in time. Trace a worker observation through actual planner input, decision, adoption, delivery to a worker and the next verified result. Count abandoned calls through physical release. Compare with the same agents and budgets allowed to continue independently. A public event, a proposed grant or a command by itself is insufficient.

The [response window](2026-12-27-feedback-effects.md) exercises timely replacement and fallback with the same recorded Flash reply. For a live verification, distinguish the originating agent's policy from any supplied template. Check whether a model chooses its own fallback and changes a worker action before the branch finishes. Keep any simulated delay out of performance claims.

For [planner feedback](2026-12-27-review-choice.md), demonstrate a worker observation causing an accepted planner revision that changes a subsequent action before the branch finishes. Trace the causal links, check that independent work continues and count the time through verification and slot release. Distinguish the effect of acting under prior authorization from a correction made in flight.

The [concurrent live handoff](2026-12-27-concurrent-feedback.md) demonstrates worker progress while a real reviewer runs. Preserve that option and measure whether an agent can authorize independent work before the failure on a fresh task. Compare immediate, deferred and omitted review under comparable live worker settings. Include opening cost, useful revisions and time from proof to physical slot release.

For [idle recovery](2026-12-27-plan-transfer.md), distinguish a plan written by the model from a wrapper supplied by the experiment. Require evidence of choice, actual activation and a distinct verified repair before crediting recovery. Track the first failed check, public refutation, planner context, adopted change, next worker context and useful action. Count work during a review and the wall time to verification and release.

The [optional delay](2026-12-27-review-delay.md) established that preauthorized work can skip a review or verify during one. Live adoption remains open. Count the cost of the opening plan, grants used on wrong alternatives, omitted reviews, time to proof and time to release. Compare on matched successes without requiring any particular team width.

The [checkpoint policy](2026-12-27-checkpoints.md#live-planner-check) delivered five refutations to Flash. Four authored revisions ran and verified with scripted workers. For the next evaluation, distinguish time to context from time to action. Measure whether independent work continues during review, what survives a late response and how much time elapses until settlement. Preserve the author's choice of team size and strategy. A speed claim still needs matched verified successes. Keep the SCC comparison frozen and the operational fixes separate.

The [December 27 SCC pair](2026-12-27-scc-pair.md) stopped at DDB timeout. Keep Autolith blocked while two provider reservations remain unresolved. Preserve the timeout and verify settlement and wake delivery before relying on a handoff. No retry or additional pair. Use the private worker rejection in the trace to check whether the orchestrator can receive actionable progress without a voluntary review request.

For the [worker review option](2026-12-27-worker-review.md), measure the time between first useful evidence, an optional worker note, planner receipt and action. Count calls and the longer prompt. Direct success remains valid. Preserve the same budgets for Autolith.

The [current DeepSWE configuration](2026-12-27-autolith-comparison.md) preserves the ten paired assignments. For an authorized comparison, use a fresh catalog, one explicit invocation per arm, and a completion notification. Compare the observer's terminal summaries to independent verifier audits. Retain all incomplete outcomes in the denominator.

## Current research target

Use the [DDB research goal](DDB-GOAL.md) for future comparisons. Measure **DDB against Autolith on the ten selected DeepSWE tasks**. Match or improve resolution and reduce total elapsed time through independent verification on shared successes. Report the two-hour checkpoint and full three-hour budget, with separate submission and cleanup times. Keep the existing Heuristic data on SWE-bench as historical evidence only. Preserve the interrupted SCC journals separately.

The [paired scorer](../experiments/world-search/observatory/deepswe/pilot_metrics.py) implements the two-arm comparison. The first pair uses the fresh responsive policy and a separate supply ledger.

## Evidence and remaining work

The [planner clock](2026-12-27-participant-clock.md) can change a Lain consultation proposal. A future real comparison should distinguish the time available at the decision from the forecast, subsequent measured cost, actual worker starts, proof and settlement. Keep the forecast and use of review under the author's control.

Use the [planner feedback clocks](2026-12-27-feedback-clocks.md) to compare a future task with the stopped SCC journal. Require separate evidence of delivery, a returned decision, an accepted revision and an actual request under its grant before reporting a completed handoff. Count skipped or retired reviews and the time until resources settle. Evaluate whether the change helped against a comparable alternative.

The [responsive assembly](2026-12-26-responsive-entry.md) passed the endpoint checks below for direct work, evidence delivery and recovery with scripted replies. All ten original DeepSWE task pairs bind to the existing clients. The remaining question is whether Flash chooses to share useful evidence and act on it soon enough on a real task. Record the opening, all waits and failures, time to verification and final settlement. The stopped SCC pilot stays separate.

Use five real Flash trials for substantial local harness changes. Define which decision the result will inform before starting. Routine fixes need focused checks for the affected behavior. Do not expand each observation into another five-trial study. This supersedes the earlier guidance for short changes in the [stopped SCC report](2026-12-26-open-blazux.md).

The [local opening study](2026-12-26-measured-opening.md) ended with five reasoning cutoffs and no worker grant. Close this diagnostic series. Before returning to DeepSWE, verify that the intended live entry point reaches useful work, can return partial results to the orchestrator and can recover from a failed opening. Preserve the [SCC baseline](2026-12-26-open-blazux.md). Measure time to first useful work, DDB feedback, full verified outcomes and settlement on comparable real tasks through the existing endpoint. Keep unsuccessful attempts in the denominator.

[Five paired Flash decisions](2026-12-26-review-decision.md) left the allocation unchanged. Offer measured costs at an existing decision point, keep immediate work available to the authored Lain plan and measure the incremental time until an independent grant. Retain the fixed plan as a baseline. Require observed changes in allocation and matched end-to-end benefit before crediting learning.

[Two scripted HTTP controls](2026-12-26-slot-release.md) verified the withdrawal and reassignment path. The live gate remains open. On a provider with request-specific chat abort support, measure five matched attempts, including usage, actual capacity available after withdrawal, time to the next independent grant and the effect on full wall time. Compare all accepted proofs and keep the no-review baseline.

The [five live comparisons](2026-12-26-live-review.md) show how soon work can finish while a consultation is outstanding. Next test how soon the provider can make a withdrawn slot usable. Require a terminal receipt, correct charging, no post-proof effects, an independent grant that uses released capacity, and comparable proof and full wall times. Keep Lain free to skip review, run it alongside work or wait. Test eventual value with live workers whose alternatives have real cost.

The [controlled overlap comparison](2026-12-26-author-context.md#working-during-the-review) proves that a second backjump and verification can finish during review on the normal endpoint. Next measure the decision on live requests. Capture when an outstanding review becomes obsolete, whether it can still revise useful work and what settlement costs. Keep a no-review baseline to measure the cost of the consultation itself.

[Ten live planner reviews](2026-12-26-author-context.md) produced one accepted Lain revision and nine reasoning cutoffs. The next comparison should vary when to release independent work during a review while keeping the consultation, case, evidence and resource limits matched. Track when the first useful work starts, when a revision can still change a grant, time to verification and the cost of draining late replies. Preserve the plan's ability to decline review or choose another strategy.

[Five real Flash pairs](2026-12-26-arrival-review.md) tested the fixed review trigger with no reply gate. The original worker solved all four early successes. [Two scripted plans](2026-12-26-review-at-zero.md) can now review, retire or keep outstanding work after spending the final grant. The next live check should distinguish a plan written by Flash from a fixed policy. Record the evidence available before each choice, time through final provider settlement and which worker supplied the proof. Count every attempt and compare timing on matched successes.

[Early job review](2026-12-26-selective-review.md) now passes a pair with scripted workers. For a live comparison retain the planner's choice of trigger, allow independent candidates to finish first, record each actual opportunity to switch and account for the interval from sampling to delivery. Compare resolution on all cases and full times on matched successes.

The [delivery controls](2026-12-26-refutation-feedback.md) show that a replacement worker can receive a scoped rejection and that a duplicate warning has a retrievable premise. For a live attribution test, count only decisions made after the relevant message reached the worker. Compare next actions and time to proof on matched states, and retain every outcome for resolution.

The [generation feedback comparison](2026-12-26-generation-feedback.md) verified all ten repairs. Its largest win preceded any grant increase. [Recovery](2026-12-26-policy-recovery.md) now passes scripted tests for failed decisions, preserved evidence and work in flight. Separate latency before the next request from latency to a valid action. Use the same pre-decision state when isolating a change. Check whether a real planner chooses an alternate or another way to shorten the loop under equal budgets, then measure full matched assignments against historical Heuristic.

Flash used [optional verification after a command](2026-12-26-command-continuations.md) twice. Keep the interrupted sample separate. The remaining question is whether workers can use evidence about time spent and prior turns that ended without an action to adjust their next decision. Track both time before the first useful edit and time from edit to proof.

[Five live worker pairs](2026-12-26-worker-choices.md) showed earlier checking on all four matched successes but faster end-to-end resolution on only two. Keep the local ordering result separate from the Heuristic target. Next test whether a worker can recognize unchanged progress and retrieve the supporting observation before repeating the same work. A harness must still allow deliberate retries after the situation changes.

[Checking a queued submission](2026-12-26-verification-priority.md) passed in a controlled pair. A live timing claim still needs matched verified repairs with comparable grants and model settings, including planning, settlement and waiting. Preserve the interrupted comparison separately.

[Working during review](2026-12-26-reactive-plans.md) reached a verified repair, but the paired comparison stopped on a missing planner operation. Require a delayed answer and a delayed report through both complete policies before another live comparison. Next measure how to process a returned action without waiting for a deferred allocation that makes no grants. Check paired time to proof and release, plan ownership, no duplicate calls, correct retirement and unchanged independent work after a backjump. Preserve failures and distinguish using a report from using its contents.

[Planner questions](2026-12-26-planner-questions.md) showed a live choice, a backjump and parallel recovery without another model call. Early review verified 4/5 against 5/5 after all examples. The next test should determine whether an author can use late evidence or a spent inference budget to keep independent work moving. Compare final resolution, first proof, all-in wall, extra work, cancellation and repeated hypotheses at matched budgets. Keep all misses. A proposal on recorded evidence cannot establish a recovered solution.

[Per-grant output limits](2026-12-26-turn-limits.md) reached the provider on all ten requests. Both tested values yielded empty replies. Next require the first useful, retrievable observation within a short dispatch, then a planner decision based on that observation while independent work continues. Allow Flash to choose its own milestone and strategy. Compare verified outcomes including unsuccessful calls, allocation and cleanup.

[Returning to the original planner](2026-12-26-planner-review.md) stopped before the first pair completed. Before another comparison, connect the agent's review budget to a provider-enforced bound, verify that obsolete work drains and retain proof and cleanup times independently. Then measure agent-selected triggers, assignment changes and complete wall time against a matched policy. Keep the same solve endpoint.

[Partial feedback](2026-12-26-partial-progress.md) separates acting on the first observation from waiting for the result. Next let an agent select when to request a review or keep working. Require a real opportunity cost for an extra review. Track retained independent progress, changes to assignments and the cost of a wrong early choice through a verified repair.

[Agent-selected citations](2026-12-26-citations.md) passed for a dedicated writer with two readers. Next test an optional citation attached to an existing action during ordinary work, with a timed handoff and independent work in flight. Measure the whole interval to verification, including writing and release, and check whether a mistaken or withdrawn premise causes only the dependent work to be redone.

[Evidence after compaction](2026-12-26-journal-index.md) passed for a reader choosing among supplied descriptions. Next measure independent workers writing and finding their own records across nested assignments. Include missing, misleading and repeated labels. Compare the cost of discovery with a direct preference, count abstentions and timeouts, and require the answer to agree with the original supported observation.

The [known-reference test](2026-12-26-delegation.md) passed. Next measure how often a model can locate a useful earlier observation, verify it and choose a new split without a supplied ID. Include private and withdrawn evidence. Check inherited deadlines, simultaneous results, outstanding effects and release before any speed claim.

Keep the [interrupted SCC trajectory](2026-12-26-open-blazux.md#stopped-by-request) as the prior behavior. For short harness improvements compare five matched real Flash trials per version, including failures, wall time, release costs and evidence of progress. Record the spread and do not infer general reliability from five samples.

For the next orchestration design, [bound each delegated subgoal](2026-12-26-open-blazux.md#proposed-time-bounds-for-delegated-work). Require an author estimate and a time limit across grants, with partial evidence available at expiry. Keep recovery, splitting and revision choices in Lain. Do not change the active comparison.

Use the [unchanged SCC baseline](2026-12-26-open-blazux.md#first-hour-as-a-baseline-for-self-improvement) to evaluate optional, time-aware review in Lain. Check evidence visibility at decision time, compare keeping and changing the policy, preserve independent work, debit actual review costs and compare verified outcomes on matched tasks. A useful review may leave the plan unchanged.

Follow the [open Blazux pilot](2026-12-26-open-blazux.md) one arm at a time. Verify each client’s actual output setting, timing, terminal, grade, handoff and cleanup. Keep all ten tasks in the comparison. Report the observed allocation and strategy choices without requiring any particular one.

Use the [paired timing audit](2026-12-26-paired-clocks.md) for future comparisons. Report resolution on the full planned set, separate the submission and verification cutoffs, and show how each repository affects the matched result. Keep both HTTPX tasks together in that check.

Evaluate [response feedback](2026-12-26-response-feedback.md) at two levels. Given a fixed receipt history, require correct grants, evidence visibility, cancellation and verification. For live models, allow different valid action sequences and strategy choices. Assess resolution and wall time across matched assignments with the same resources. Report sample size and uncertainty. One trace cannot predict a fresh completion.

Keep [revising a finite search](2026-12-26-expansion.md) optional. For future evaluations count equivalent solutions, new assignments, avoided failures and actual time including both strategies, verification and dispatch. A direct solution, an unchanged strategy or an idle slot can be the best outcome. Adoption frequency alone says little about utility.

For [reports attached to actions](2026-12-26-action-signals.md), distinguish when the sender learned a fact, when a decision saw its label, which requests received the message and whether useful work followed. Preserve optional handoff, single-worker execution and independent verification. Measure unnecessary speculation, time to evidence, cost and resolution in any future authorized comparison.

Judge [agent-chosen orchestration](2026-12-26-mixed-opening.md) by resolution, correctness and time to proof including planning, overhead and settlement. Keep one-worker solutions, plain commands, freely authored plans and concurrent work equally eligible. Record actual choice, adoption, delivery and use separately. Require no particular revision, subgoal count, occupancy or experiment. In any future authorized comparison, preserve the endpoint and budgets and include every assignment in resolution.

Keep the [normal JVM settings](2026-12-26-startup.md). Prioritize time to useful evidence during long model requests. Separate reservation time, concurrent branches, time to feedback and time spent returning results to Lain. Check identical work on fixed scripts and measure voluntary decisions separately in any authorized live comparison. Keep interrupted assignments ungraded and include settlement in wall.

Keep [instructions on direct work](2026-12-26-assignments.md) optional. Preserve plain commands, freely authored Lain, arbitrary ordered teams, private feedback and independent verification. Check addressing, delivery, context inclusion and observed use separately. In a future authorized evaluation measure time and resolution across all tasks, including runs where the agent never revises a plan or uses a note.

For [single-receipt dispatch](2026-12-26-ordered-selection.md), preserve arbitrary ordered subsets, exact commands, full validation and the empty selection that passes the original proposal to the isolated evaluator. Compare warm dispatch separately from full runs. Account for the time before first grant and the remaining per-worker cost of preparing independent tickets. Treat gains in direct dispatch as local evidence until verified on matched live tasks.

Preserve the [physical overlap check](2026-12-26-tool-release.md) when changing dispatch. Compare time to the author's reply, receipt processing, launch, feedback and release. A lower command count alone cannot show less overhead. For any change to how the author names workers, check exact destinations, ordering, private delivery, rejection of a partial request and independent cancellation. Keep physical limits until confirmed removal.

Keep [direct commands and authored plans](2026-12-26-direct-work.md) available at the same entry point. Test an arbitrary subset, all-or-nothing decoding, private results, rejected and accepted team changes, and proof before other results arrive. For live evaluation measure the agent's choices without requiring any particular strategy. Count time to first tool, outstanding tools, concurrent inference, feedback delay, full time to verification and final wall separately.

Preserve [optional addressed signals](2026-12-26-peer-notes.md) alongside plain labels and direct work. Check sender, permitted readers, exact inclusion, public redaction and proof independence separately. In future authorized comparisons, distinguish an available message, a delivered message and actual reuse. Include sending, archive costs, repeated context and any downstream mistakes in time and resolution.

Keep [concurrent context preparation](2026-12-26-turn-setup.md) optional pending repeatable evidence for full time to verification, including revision and recovery. Require unchanged grants on time-independent inputs, independent cancellation and cleanup, separate setup and wait measurements, and no lost evidence. Account for memory and processor contention. The first grant alone cannot establish a win.

Keep the [open plan as the default](2026-12-26-endpoint.md) for new DeepSWE assignments. Verify the default and explicit package agree, allow one worker or the full roster at the first grant, check every released request and reject stale configurations before provisioning. In any future authorized comparison, freeze both arms together and measure how the agent chooses to use the available resources. Include the author turn, time to first worker, verification and retirement. Distinguish exposure to a signal from acting on it.

Keep [continuation reconstruction](2026-12-26-prefetch.md) optional in Lain. Check cold replay, exact input matching, abandoned reservations and demand arriving during preparation. Compare startup wait, reconstruction wait, total decision time, first proof and full wall separately. For any future authorized live study include wasted reservations, peak memory and inference contention. Hold the model, available slots, task and resource budgets constant.

For [graph changes inside one plan](2026-12-26-evolving.md), test exact task identity, support after reordering, withdrawal on a changed premise, delayed evidence, duplicate failure pruning, replay and worker feedback. Continue to accept simple plans without a graph. A future authorized comparison should measure the choices agents make with equal model and resource settings, including the cost of rebuilding the evaluator after a backjump.

Keep the [open author](../experiments/world-search/observatory/deepswe/open_prompt.txt) free to solve directly, use DDB or invent a policy. Measure first proof and resolution with all author and dispatch costs included. Check the same decisions with fresh and reused evaluators. [Repeated callbacks](2026-12-26-wake-cost.md) saved time in scripted pairs. A matched live comparison with historical Heuristic remains open. Count strategy changes as observations only.

Keep [worker briefs](2026-12-26-brief.md) optional across all plans. Check grants, callback lifetime, evidence and packet contents independently. In a future authorized live comparison, measure whether recipients of a brief avoid duplicate work or reach verification sooner after accounting for context and scheduling cost.

Keep the [direct and exploratory plans](2026-12-26-author-source.md) interchangeable at the solve port. Require independent source limits, matching grants after reconstruction and a working direct path with no strategy trials. Measure whether time saved in later work exceeds setup, search and callback costs. Evaluate voluntary strategy choices on matched tasks with equal budgets and count time through verification. A change of strategy or a larger team earns no credit on its own.

Preserve [ordered goal recovery](2026-12-26-tracked-goals.md) through evaluator changes, window eviction and same-batch withdrawal and restoration. For performance work compare the same author and observations, including the cost of rebuilding the continuation. Verify every grant, report, failed check, duplicate and proof before comparing speed.

Keep the [fixed-team and timing controls](2026-12-26-time-view.md) passing together. For a future authorized live comparison, hold model, task and resource budgets constant. Record the author's actual choices, time to verification, final release and cost. A direct solution without an experiment or revision is valid. Count a strategic improvement only when independent evidence supports it.

For [worker replacement](2026-12-26-focus.md), keep old calls charged and preserve independent requests. Test refusal of stale receipts and reuse of the same role after retirement. For any future live comparison, separate the time to decide, the physical wait for capacity and the time to dispatch again. Measure voluntary use, cost, verified wall and overall resolution at equal capacity.

Keep the [tool-wait controls](2026-12-26-tool-clock.md) for early delivery, unchanged policy, a peer finishing first and a worker replacing a timer with zero grants. Measure overlap using real tool durations, time to release, calls and full wall under equal budgets when live testing is authorized. Count voluntary use separately. Choosing to wait is a valid outcome.

For [timed reconsideration](2026-12-26-author-timer.md), preserve early replies, decisions to keep waiting and independent leases through recovery. A live evaluation must distinguish voluntary use from scripted activation and report calls, proof time and physical retirement under the same inference budget. Measure the effect on resolution as well as matched successes.

For [evaluator preparation](2026-12-26-renewal.md), retain both immediate and delayed controls. Check the complete solve clock, identical grants and proof, unused reservations, and resource pressure under load. A gain on order nine alone cannot establish faster problem solving.

For [worker refinements](2026-12-26-goal-refinement.md), distinguish historical author source, controlled worker assignment and autonomous use of the new API. Measure unnecessary repeated work, time to the next useful observation, cold evaluator costs and total time to verification under the same resource limits.

For [batched report processing](2026-12-26-goal-batches.md), keep construction and follow-up costs separate. Check short plans and cascading withdrawals in addition to ordinary progress. Require matched grants, evidence and proof before attributing a timing change to processing the same work.

For [optional subgoals](2026-12-26-goal-trees.md), preserve direct work and author choice under the same interface. Count declared tasks separately from requests, useful concurrent work and verified outputs. Test spontaneous strategy selection and end-to-end time under matched budgets before crediting a speedup.

For [combined actions](2026-12-26-alongside.md), measure the actual time to useful evidence or a winning candidate. Distinguish tool execution, pending receipt, withdrawal, physical cleanup and policy evaluation. Require evidence that a worker chose the action itself before claiming autonomous overlap. Measure all initial planning costs, including completions that never produced a plan. Keep simpler actions available at the same endpoint.

Keep [memory](2026-12-26-scan.md), revision, experiments and parallel dispatch optional. Measure whether an author uses each capability without directed prompts, and whether avoiding a turn pays for extra planning, context, callback and reconstruction time. Test bursts larger than the visible window and recovery at the history bound before claiming durable coverage. Accept a direct verified solve on the same terms.

For [dynamic team selection](2026-12-26-select.md), keep the direct option and optional tools available under the same budget. Measure actual grants, completed work, idle time, cancellations, feedback latency, planning and verification. Credit a speed or resolution improvement only on matched independent tasks. A held callback checks overlap and cancellation. It contributes no independent solution.

Keep the [open profile](2026-12-26-open.md) free of mandatory tactics. Test the direct path alongside agent-defined dispatch, learning and revision. For claims about autonomous reuse, require independent evidence of invocation and benefit beyond the [scripted replay](2026-12-26-rule-view.md). Count verified outcomes and total cost even when an agent opts out of every experiment.

When evaluating [learned rule reuse](2026-12-26-rule-reuse.md), preserve identical arrivals, work budgets and evaluator replacements. Check matched grants, stale assumptions, replay and full cost through completion. Keep a direct strategy available. The scheduling comparison is insufficient to establish voluntary use or faster verified solutions with a model.

Preserve [late dispatch and recovery](2026-12-26-late-binding.md) on both live and reconstructed continuations. Account separately for time to compute a team, react to new evidence and rebuild after a lost evaluator. Any reuse across boards must invalidate the affected decisions when their supporting facts change.

For [optional search inside plans](2026-12-26-study.md), preserve direct completion as a valid outcome. Record what the model actually chooses, the alternatives it considered, the evidence for changes and the full cost of any trials. Compare matched verified solutions and overall resolution against historical Heuristic. Fewer assignments on a synthetic problem alone cannot establish a wall-time improvement.

The [open profile](2026-12-26-open.md) lets a worker use a custom protocol or proceed directly. Preserve this freedom in evaluation. Record the strategy actually chosen, successful and rejected changes, when independent work finishes and total time to verification. Evaluate generality with a second domain and use matched settings before claiming a speed improvement. A direct success is a valid outcome.

Measure [policy choice and cost](2026-12-26-restart.md) separately. Preserve the actual prompt and first complete program. Record what the model supplied, including a direct plan or an unchanged policy. Distinguish a built-in fallback, a model revision and a model-authored experiment that changes a later decision. Check that revised and unrevised runs have equal evidence and resource limits. A checkpoint needs evidence on both warm and replacement evaluators before any default change. Count planning, discarded trials and rebuilding through verified handoff.

[Selective recovery](2026-12-26-reserve.md) passed with scripted probes and a product verifier. Check long gaps between a peer miss and a refutation. Measure the cost of restoring a retained continuation after replacement. Live acceptance still needs an agent-authored policy, useful feedback before independent grading, and complete matched costs and resolution.

The [one-declaration profile](2026-12-26-incremental.md) passed offline routing, reuse, fallback, cancellation and fresh patch verification. The live gate still needs a complete Flash declaration and observed worker choice. Verify that a real worker initiates a useful revision after feedback, receives its result and can reuse or replace the rule. Record the full cost of every failed decision. A scripted change says nothing about whether Flash would request it.

[Retaining a measured choice](2026-12-26-experiments.md) passed with scripted programs. The [guided Flash turn](2026-12-26-experiments.md#guided-author-choice) ended before a choice. First establish delivery of an agent-selected team and executable policy within budget. Then measure optional comparison, evidence-driven selection and subsequent reuse. Separate guided use from spontaneous discovery. Attribute planning, failed turns and verified outcomes to each alternative before claiming faster solutions.

[Matched grant costs](2026-12-26-agenda.md#matched-scheduling-cost) improved with unchanged observable decisions in the scripted case. Test the separate [strategy learning gate](2026-12-26-agenda.md#what-the-agent-learned) with agent-authored alternatives, attributable outcomes, retention and a later use of the winner. Compare verified wall and resolution against historical Heuristic with explicit costs and budgets.

[Agent-only worker selection](2026-12-26-agenda.md) passed positive and negative offline checks. The first SCC run is interrupted and its Autolith arm was never started. A future live test must verify an actual Flash-authored decision before solver grants, evidence delivery, revision, useful concurrency, cost and independent grade. Preserve time spent planning and failed proposals. The earlier comparison with historical Heuristic remains a separate acceptance gate.

[Dependency control](2026-12-26-adaptive.md#dependency-control) needs the installed initial rule tested against the real first order, followed by verified joint evidence, backjump, duplicate pruning and promotion. Keep the active pilot frozen.

[The opt-in allocation controls](2026-12-26-adaptive.md) showed that a rejected proposal can widen the next decision and a later replacement can narrow it again. Keep the frozen foreground pilot intact. For a future comparison, freeze the selected policy before launch, check real worker overlap, useful distinct evidence, verified promotion and idle slots. Compare matched submissions, grades and total time at equal budgets. A board with a single shared candidate cannot test agent-authored subgoal discovery.

[First live author result](2026-12-26-pilot.md#author-and-worker-clocks) confirms progress through a rejected allocation. A stronger test requires live adoption, independent grading and measured worker overlap. Keep the paired protocol frozen. A later policy experiment can test when spending a slot on authorship helps.

[GX10 pilot checkpoint](2026-12-26-pilot.md#scc-pilot-on-gx10) confirms concurrent author and worker requests. Reconcile the first independent outcome and resource release before the matched Autolith arm. Compare submission by two and three hours, grade and wall including release. Keep all ten assignments in each denominator.

[Two supervised Git controls](2026-12-26-assembly.md) verified both orders of worker and author completion. The next measurement needs one fixed portfolio for the paired pilot. Preserve the observed task order, count failed attempts and include the full cost through independent verification and release. Live strategy revisions, resolution and speed versus historical Heuristic remain open.

The [worker-first opening](2026-12-26-foreground.md) passed scripted admission, cancellation, revision and selective repair. Measure it on live problems separately from the frozen architect-first pilot. Compare proof and physical release times and retain all failures. The live strategy and historical Heuristic objectives remain open.

The [GX10 pilot configuration](2026-12-26-pilot.md) passed 20 offline bindings. The next measurement is the live paired comparison in the recorded order under the fixed limits. Record author time, rejected revisions, useful parallel work, submission cutoffs and full wall through verification and release. No run is scheduled.

Both layouts passed [offline project checks](2026-12-25-toolchains.md) on nine images. Both clients and the grading boundary agreed on ten task texts. Bind the chosen DDB policy, common tool observations and shared limits to the timed pilot entry point. Include provisioning and cleanup in each wall clock. Keep all ten tasks per arm and separate evidence of live strategy revision. Zero paired attempts so far.

The [SCC positive control](2026-12-25-promotion.md) passed promotion, offline Go compilation and the original grade. Forced disk recovery passed with a stale abort edge, corrected in recorded and simulated process tests. Check remaining toolchains and client visibility, then pin common inference, resource and timing settings before comparing solvers. Verify live strategy revision separately. No paired results yet.

[SCC setup and negative grading](2026-12-25-forks.md) passed after two interruptions. Before the paired pilot, check offline builds and forced cleanup under the chosen storage plan, validate a nonempty committed handoff to the original verifier, and pin the same inference and resource budgets for both clients. Account for preparation and admission on both arms. Keep any claim about live strategy revision contingent on a successful live test.

[Disk controls](2026-12-25-volume.md) passed for a synthetic patch. Include provisioning, all per-worker copies, cleanup and first verified submission in comparisons. Confirm that commonly used tools can still complete offline builds on the prepared images, check forced retirement, freeze common limits and measure live author success. The ten-pair comparison remains unrun.

[Offline concurrent review](2026-12-25-concurrent.md) passed admission, late retirement, fresh validation and supervised synthetic delivery. Include the cheaper solver-only recovery control when measuring whether review repays its cost. Live author transfer remains unverified. Keep the [paired pilot controls](2026-12-25-deepswe.md#proposed-controls-and-launch-gates) explicit.

The [live ranking proposal](2026-12-25-transfer.md) failed. A local projection recovered the lost evidence offline. Test whether a cheap on-demand projection can serve the current solver while a reusable rule is evaluated independently. Compare the number of grants, exact delivered evidence and elapsed time with synchronous authorship. Require a live proposal to pass a new case and persist across withdrawal before claiming transfer. No campaign or automatic retry is scheduled.

The [six Flash assignments](2026-12-25-flash-session.md#final-result) finished and were audited. Keep the comparison frozen. No further campaigns or automatic retries. Use the [new Lain continuation constructor](../experiments/world-search/docs/execution.md#constructing-a-runner-in-lain) for the next offline work.

## Context selection after the Flash comparison

The [counted controls](2026-12-25-context.md#counted-dispatch-through-opensession) connect role-specific instructions, post-order author feedback and evidence selection to the solve transport. [Scripted sibling trials](2026-12-25-context.md#isolated-view-revisions) now check retention on fresh input and show redacted references and costs. [The feedback monitor](2026-12-25-feedback.md) requested a revision, rolled it back on a later miss and allowed a concurrent peer reply through. Its scripted solve took 9.369 s longer than the fixed control. The [tool feedback control](2026-12-25-outcomes.md) derived targets in Lain and retained a ranking on fresh evidence. The [long-history control](2026-12-25-history.md) exercised 512 visible observations and withdrawal. Next test dense dependencies, intentional nonzero exits, frequent shared updates and stale projections. Keep the archived Flash driver frozen.

Can agents learn what to carry into the next turn while solving faster and preserving verified results? Start offline. Neither the [historical Flash prompts](2026-12-25-flash-session.md#historical-context-pressure) nor the [new six](2026-12-25-flash-session.md#what-the-author-did) reached the existing trim rule. Exercise both short prompts and deliberately long histories. Also replay the author receiving a solver-only submission instruction, an empty reply after token exhaustion, and an invalid revision. Preserve a clear diagnostic and the last working rule.

1. Compose a reusable turn policy in Lain over OpenSession. Adapt [Heuristic memory](../src/lain_harness/context_store.clj), its [context policy](../lib/context-policy.lain), [feedback views](../experiments/world-search/observatory/feedback.lain) and the [SWE briefing](../experiments/world-search/observatory/swe/briefing.lain). The host supplies storage, access control, token measurements, model calls and tools. Keep this independent of the editor and project driver. No kernel changes.
2. Keep the journal and DDB support graph intact. Pin the goal, constraints, remaining budget and active verdicts. Select role-visible claims and late-bound references by dependency and relevance, with paged access to originals. Count the formatted request including its generation reserve. Handle oversized pinned inputs explicitly. Preserve a cheap path for small requests.
3. Fork sibling [Situations](../experiments/world-search/world/situation.lain) at one journal cursor. Test current trimming against an agent-authored [selection strategy](../experiments/world-search/observatory/strategies.lain) under matched budgets. Let the agent revise the rule after a missed refutation, test it on a fresh continuation and retain or roll back the rule based on verified outcomes. Count all trial and retrieval costs.
4. Require the exact outgoing prompt to show what reached each role. Test long tool output, a lost early refutation, evidence retraction, a late peer success, isolation and replay. Include [a public pass followed by independent failure](2026-12-25-flash-session.md#where-time-went-after-a-public-pass). Preserve the distinction between public evidence, submission and final verification. A derived summary cannot authorize a verdict. Verify surviving independent work, preserved citations, no repeat of the failed hypothesis, and no extra model turn on the short control. Exercise a second domain through the same interface.
5. Replay selected IDs, policy revisions, parent Situations, retrievals and invalidations in Observatory with private text withheld. Measure correctness, support coverage, redundant work, total calls and tokens, feedback delay and wall time to verification including the cost of improving the policy. Scripted controls establish behavior. Live speed and resolution need separate evidence.

## Next proposed benchmark

Use the [ten frozen DeepSWE pairs](2026-12-25-deepswe.md#ten-pairs) for a fresh DDB versus Autolith comparison. The [GX10 verifier](2026-12-25-deepswe.md#native-verifier-controls) separated all ten known reference and base inputs. Label the native ARM64 pilot separately. Use native x86-64 for official images. The [parallel fixture](2026-12-25-deepswe.md#parallel-workspace-controls) verified tool limits and patch selection. The [inference fixture](2026-12-25-deepswe.md#shared-inference-budget) verified matched scripted settings, delayed releases and budget-sensitive grants. The [combined offline fixture](2026-12-25-combined.md) verified the continuation runner, overlapping model and tool work, late retirement, matched patch transfer and grading. [Iterative controls](2026-12-25-dialogue.md) verified private and shared shell evidence, an allocation change from a worker, and replay with deferred orders. [Three deferred orders](2026-12-25-latency.md#full-scripted-delivery) returned in 0.638 to 0.730 s on the revised path. The [shared owner controls](2026-12-25-ownership.md) verified deadline, disconnect and budget behavior on the scripted ports. The [supervised recovery exercise](2026-12-25-recovery.md) verified that a replacement can work while the original request is outstanding and recover a slot after independent confirmation. [Both clients](2026-12-25-supervision.md) now preserve their model streams across solver exit under a surviving supervisor. The [local provider check](2026-12-25-provider.md) reconciled five actual calls and revealed a failed DDB revision. The [new task adapter](2026-12-25-adapter.md) connects real workspaces to the shared solve interface and separates collection from grading. [The task supervisor](2026-12-25-lifetime.md) recovered two simulated solver losses in real containers and enforced separate deadlines in process tests. [Uninterrupted synthetic delivery](2026-12-25-delivery.md) passed for both actual clients with scripted replies and separate grading. The [memory-backed control](2026-12-25-storage.md) verified ceiling and release accounting. Establish a disk-backed 20,480 MiB aggregate tool limit while preserving the original project, caches and available RAM. Check tool coverage on both sides. The [first grant replay](2026-12-25-opening.md) separated interpreter startup, opening and allocation. Keep all these costs in the full task clock and measure aggregate resources under overlapping openings. Freeze equivalent budgets and compare cold startup and full solve costs. Confirm the revised author can produce and transfer a valid rule before claiming live adaptation. [Bounded shell reads](2026-12-25-streams.md) passed on the DDB path. [Bounded ACP and native log reads](2026-12-25-native-output.md) passed for a page near the beginning. [Deeper retrieval](2026-12-25-retained.md) passed for a fresh hidden value at equal inference ceilings. [Isolated interpreter reuse](2026-12-25-warm.md) passed for two solve orders. Measure the first grant and continuation costs under longer histories, check memory across more leases, bound aggregate disk use and freeze both policies and common resource limits before a live pilot. The [launch gates](2026-12-25-deepswe.md#proposed-controls-and-launch-gates) remain unmet. No campaign or retry is scheduled.

## Shared solve interface and allocation

Can agents improve time to first verified solution by revising how they distribute work, while maintaining or improving resolution? The [Flash runner](../experiments/world-search/observatory/flash/pilot_projects.py) now uses the [solve session](../experiments/world-search/observatory/solve_session.py) for the authorized comparison. [Historical comparisons](2026-12-25-flash-slots.md#final-results) remain separate.

1. Reuse OpenSession, World and Situation to expose one solve interface. The benchmark supplies the task, permitted effects, public verification contract, resource limits and trace sink. It independently grades the frozen result. Pass the strategy as a Lain network. Keep all search and allocation decisions in Lain, the host limited to primitives and effect boundaries, and the kernel unchanged.
2. Prove interchangeability offline. With the same task, driver, verifier and budgets, switch from a fixed pair to predefined expansion to agent-authored allocation by changing only the Lain strategy. Require no host edits or strategy-specific branches in the benchmark. Exercise the same interface in a second domain.
3. Demonstrate a scripted agent revising its Lain policy from evidence, leaving slots idle, withdrawing work and reassigning capacity only after confirmed release. Test delayed exits, stale replies, an independent success, explicit submission and final verification. Check budget accounting and deterministic Observatory replay of which rule authorized each grant.
4. Reduce callback and feedback delays using measured timelines. Hold observations fixed as continuation history varies. Preserve late-bound compound values in Lain, retained strategies and supporting evidence. Compare decisions, checks, backjumps and solve wall time before and after the change.
5. Only after separate authorization, compare the same six Flash assignments with the fixed pair, predefined slot policies and historical Heuristic and Autolith. Match model settings and state the time, turn and slot budgets. Report every grade, resolution within two hours and time ratios on shared successes. Include planning, exploration, orchestration, verification, synchronization and cleanup. Separate first public pass, submission and independent grading. Report model calls, idle time and feedback delays. No automatic retries.

The [shared provider controls](2026-12-25-allocation.md#shared-provider-and-queued-feedback) cover closed solves, simultaneous reservations, confirmation, wakeups and a full scripted HTTP team through verification. [Disconnect controls](2026-12-25-allocation.md#worker-disconnection-during-search) cover a surviving peer, delayed reassignment, a missing sole author and cancellation after verification. [Recovery across two domains](2026-12-25-allocation.md#choosing-a-repair-author-after-a-joint-failure) verified reassignment and retention. [An earlier verified choice](2026-12-25-allocation.md#using-a-verified-repair-on-a-second-goal) changed the next allocation. DDB skipped a duplicate joint check. [Concurrent repairs](2026-12-25-allocation.md#two-simultaneous-repairs-in-either-arrival-order) preserved both claims in either arrival order and retained a different rule for each goal. [Waiting for covered goals](2026-12-25-allocation.md#waiting-when-active-workers-cover-every-ready-goal) reduced the longest reply delay to under half a second in each ordering while preserving the learned rules. The [remaining callback costs](2026-12-25-allocation.md#limits-of-the-timing-comparison) are part of the next milestone.

The [two-pass Flash comparison](2026-12-25-flash-slots.md#final-results) is complete. The [three launch receipts](2026-12-25-flash-slots.md#reconciliation-of-the-three-launches) account for every graded assignment, the thermal stop and the failed startup. Keep [identical sets of successes](2026-12-25-flash-slots.md#holding-the-baseline-matches-fixed) when comparing time ratios across ceilings and report resolution separately. Future offline controls should distinguish [time to explicit submission](2026-12-25-flash-slots.md#time-from-passing-checks-to-submission) from cancellation and rechecking after submission. Test a worker sending the submission word to the shell, a changed candidate and a public pass that fails independent checks. Keep the two-worker baseline and preserve good alternatives until verification. New campaigns need separate authorization.

The [six paired Flash assignments](2026-12-25-flash-ddb.md#final-results) verified evidence-dependent selection. Adaptive missed both the speed and delivery targets against parallel. The comparison with historical solo agents is descriptive. Keep generalization and agent-authored hypothesis selection open.

The [three-issue SWE comparison](2026-12-25-swe-observatory.md#final-results-for-graph-mo4de0nm) met the observed resolution and matched-time targets on this sample. Keep the general speed and adaptive-selection claims open. Separate the benefit of the selector from tool concurrency and prompt changes using matched resources, generation limits and repeated observations. Require traces of live choices that change with evidence. The research goal is active. No further benchmark is authorized.

The [scoped planner](2026-12-25-swe-observatory.md#planner-library-scopes) passed the local comparison for identical decisions, source histories, proof hashes and verified patches at lower elapsed time. Keep measuring first request, feedback, planning, total time and resolution separately. The speed objective still requires matching model settings, resource limits and official outcomes against Heuristic. New SWE runs require separate authorization.

[The measurement policy](2026-12-25-swe-observatory.md#choosing-the-next-measurement) chose the best split from four hypotheses, asked different follow-up questions under different evidence, used two of three grants and passed independent checks for all four scripted repairs. Keep the forecast uncertainty and replay checks when changing the policy. Compare selective and concurrent investigation on equal budgets, including the cost of each callback, time to first verified repair and any unresolved cases. Verify discovery by agents without supplying the answer or available diagnoses in advance. New benchmarks require separate authorization.

[Screening controls](2026-12-25-swe-observatory.md#screening-competing-hypotheses) passed the local gates for an unchanged strategy, early action, carrying an ambiguous result, adapting to agent capacity, rejecting all choices and recovering from a failed repair with the regression intact. Before adopting this policy as a default, test whether an author can discover useful measurements and alternatives without being given the plan. Then compare time to verified solution on matched successes and overall resolution against historical Heuristic with comparable resources, including startup, planning, tool work, verification and waiting. New benchmarks require separate authorization.

[Conditional tool controls](2026-12-25-swe-observatory.md#queuing-a-fallback-on-evidence) require the same verified patch and evidence on the immediate and callback paths, release on the second failure or deadline, and no extra launch when a competing solution wins. Preserve late-bound inputs, replay older controllers and inspect the signal-to-launch delay separately from total time. Before choosing a default, compare fixed, measured and immediate waits across varying check durations and chances of success. Keep any new benchmark behind separate authorization.

For [continued watches](2026-12-25-swe-observatory.md#continuing-an-earlier-watch), require both orders of delayed evidence, a verified winner without an extra trial, rejection of foreign roles and spent grants, cold reconstruction and prefix agreement. Compare waiting with immediate speculation under matched delays and resources before choosing a default. Keep the end-to-end live authoring, speed and resolution gates open. Benchmark execution still requires separate authorization.

The [parallel feedback controls](2026-12-25-swe-observatory.md#learning-from-competing-edits) require identical edits, checks, resources and winning patch for the two-failure comparison. Verify a single revision with multiple ordered citations, an early win with no retry, a repair before a delayed rival returns and a rival win during repair. Require the previous proof checkpoint, distinct tickets and cancellation of obsolete checks. Track both the earliest and latest refutation to launch, concurrent resource cost and elapsed time to the supported join. Live authoring and the matched Heuristic comparison require separate benchmark authorization.

For [learning across repairs](2026-12-25-swe-observatory.md#learning-across-repairs-and-author-replies), require both paths to reuse the regression, preserve unrelated options, avoid refuted edits and produce the same verified patch on identical input. Check inherited source after a fresh split, exhausted grants and budgets, and forged citations during replay. Separate worker recycling from planning frequency before attributing savings. Keep the matched SWE speed and resolution gates open until separately authorized comparisons include live authoring and all overhead.

The [shared observation controls](2026-12-25-swe-observatory.md) require different choices from one network when evidence changes, a consistent tie rule, independent verification and selective recovery without repeating the diagnostic. A cold reconstruction must honor a changed budget and reject unrelated refutations. Before claiming a speedup, measure actual authoring, planning, verification and synchronization on matched authorized tasks with equal model settings and explicit budgets. Track resolution across the full set.

For [one-author preparation](2026-12-24-swe-observatory.md#preparing-a-planner-for-one-author), keep the same reply times, grants, checks and actor limits with startup on demand or during inference. Include a short reply, a partially prepared worker, a fully prepared worker and direct trials that leave the worker unused. Require the exact request link, earlier-source replay, unchanged author capacity and independent late bindings in sibling worlds. Count actual startup and idle costs when deciding whether this improves time to a verified solution in any separately authorized provider comparison.

The [one-author control](2026-12-24-swe-observatory.md#one-solver-with-a-conditional-tool-graph) requires one model slot, an independent clean check, two overlapping experiments, a selective repair on the same checkpoint and cancellation of the rival after verification. Require a second turn on missing evidence, rejection of spent grants and no child launches for a mixed group. Keep both direct trials and a plan that requests another reply as controls. On separately authorized matched tasks measure the actual cost of authoring a handler, its applicability, extra calls avoided and end-to-end resolution. Count failures and cold starts. The scripted delay comparison leaves the Heuristic target open.

Exercise the capacity rule both in a linked controller and in a caller's shared lexical environment. Keep the queue live until the slot count arrives. Check for collisions with caller bindings, and compare the public view with replay at every prefix. Before drawing a performance conclusion, measure the frequency of full queues, applicable saved networks and waits for unrelated work on authorized real tasks.

For [independent callback admission](2026-12-24-swe-observatory.md#running-saved-networks-while-model-slots-are-full), fill both model slots and require two successive callbacks before either answer. Check an independently verified repair, no extra requests, identical proof and patch, and an actual fallback that waits for capacity. Measure both full and spare queues and include first use of each scheduler path. Replay decisions with the recorded resource limits. A live speed claim still requires a separately authorized matched evaluation on historical successes and a full resolution comparison.

For [timed follow-ups](2026-12-24-swe-observatory.md#choosing-who-repairs-a-failed-edit), require different choices from identical source when only reply latency changes. Check ties and unavailable capacity, fresh replay, publication and clock provenance, identical rejected and winning patches, and continued work by another agent. Compare the entire time through verification with both fixed policies under the same budgets. A change in latency between replies can invalidate the forecast. Test that case separately. The historical speed and resolution gate still requires an authorized matched evaluation.

For [successive wakes](2026-12-24-swe-observatory.md#reacting-to-a-refutation-with-a-saved-network), require a verified repair with a sibling still working, one accepted probe across the backjump, a fresh repair ticket, no repeated grant or failed patch, and identical replay in a fresh worker. Compare the entire path with direct repair under both immediate and delayed responses. Check multi-stage authoring costs and how often agents can prepare a useful correction in advance when live evaluation is authorized.

For [compiler reuse](2026-12-24-swe-observatory.md#starting-planners-with-read-only-compiler-classes), charge compilation to the first timed opening. Compare cold and warm edits with identical decisions available, verify the patch and support, replay using fresh source workers, check cancellation and isolation, and inspect live timing through each journal prefix. The gate against historical Heuristic still requires separate authorization for new runs and a matched comparison including model time.

For [controller linking](2026-12-24-swe-observatory.md#linking-the-controller-in-separate-scopes), preserve pins for all supported editions, late slot binding, lexical shadowing, TTMS support, failed-branch recovery, concurrent progress and replay of previous decisions. Measure cold and warm time to the same verified edit with the same actions, grants, checks and limits. Compare first request, planning, admission and verification separately. Keep child startup in the total. Before claiming a real speedup, measure matched official successes and resolution under the authorized benchmark protocol.

For [proof reuse](2026-12-24-swe-observatory.md#reusing-proof-declarations-in-a-private-interpreter), compare rebuilding with starting an untouched program in the same interpreter. Keep issue, source, grant labels, replies by role, limits, patch and checks fixed. Require fresh proof checkpoints, no inherited evidence or refutations, stale receipt rejection, independent simultaneous owners and the same replay decisions. Report cold startup and first use of a new strategy separately. Retain the full elapsed time for every issue in any future authorized comparison with Heuristic.

For [guide selection](2026-12-24-swe-observatory.md#selecting-instructions-in-lain), require identical verification and grant accounting, the same response to missing and early evidence, preserved late binding, and reconstruction of the sections actually delivered. Compare time to the supported join, including first use, planning, tool work, dispatch and verification. The local controls reduced system tokens and added 310 ms per warm solve on average. A speed claim still requires a separately authorized matched evaluation that includes inference, full prompt history, generation and official grades.

For [exit conditions](2026-12-24-swe-observatory.md#waiting-for-a-trial-exit), match the initial tree, both investigations, their order, available command labels, fix, checks and limits. Compare first report and first matching exit. Require the second path to avoid a call when the first report is irrelevant, verify while another tool is active when the match comes first, and request reasoning if all trials finish without a match. Check sibling delivery and reject changes to the status or its source. Compare full time to verification separately from the feedback interval. Provider performance remains an open gate.

For [planner startup](2026-12-24-swe-observatory.md#measuring-planner-startup), keep identical reply delays, source, grant labels, arrival order, retained strategy, limits, patch and checks across each pair. Require correct behavior with immediate submission, reservation, callback reuse and no subsequent plan. Preserve fresh bindings and legacy replay. Compare through the verified join and report early preparation separately to avoid counting the same interval twice. Four local pairs advanced this gate. Measuring resolution and speed against historical Heuristic still requires separately authorized SWE runs.

For [saved Lain networks](2026-12-24-swe-observatory.md#resuming-an-agent-authored-lain-network), keep the initial jobs, commands, correction, budgets, verification and order of evidence fixed across each pair. Require one fewer parent request, correct attribution in both orders, identical results on fresh reconstruction and no reuse of spent grants. Separately require action while another investigation remains outstanding. The speed gate remains open. Count initial planning through verified join, including any wait for a dispatch slot. A faster response after the reports arrive cannot establish faster completion. New SWE runs still need separate authorization.

For [direct tool jobs](2026-12-24-swe-observatory.md#assigning-tool-jobs-in-lain), keep the two commands, source tree, verification, patch, budget and first result fixed. Require both inspections to start before publication, a fix to begin on that first result, and a verified join before releasing the slow sibling. Reverse publication order in the strategy experiment and check that the next job changes executor. Reject an ungranted or repeated label, a changed seed, a changed launch or a changed report. Verify recovery from a bad tool patch without repeating accepted work. Track setup, planning, delivery and the complete wall clock. The historical comparison still needs separate authorization for any new benchmark.

For [competing patch verification](2026-12-24-swe-observatory.md#deferring-repair-during-competing-verification), match failed and successful diffs, check identities, support and budgets. Require concurrent checks, no duplicate author call when the rival passes promptly, both failures in the next briefing if it fails, and resumption after a stall. Preserve independent work and earlier alarms. Measure time through the verified join and actual calls separately. Keep the scheduling change and the provisional check selector separately measurable. The local controls passed. A comparison with historical Heuristic still requires separate benchmark authorization.

Keep the [routing comparison](2026-12-24-swe-observatory.md#reducing-the-cost-of-a-routing-experiment) reproducible for both arrival orders. Match requests by role, job dependencies, retained actions, cited observations, patch and proof. Measure submission through admission and the full time through verification. Separate bridge startup from subsequent solves. Test late binding, a strict margin below, at and above the observed lead, and replay with changed costs. For a future authorized speed comparison, measure whether spending a split on learning saves more downstream time than it costs, with the same model settings and resources. Preserve resolution across the full sample.

For [learning from observed events](2026-12-24-swe-observatory.md#learning-a-route-from-observed-events), keep the same Lain source under both arrival orders. Require a rewrite only beyond the configured margin. Missing evidence and ties must preserve the prior. Replaying a retained policy with fresh observations must permit reversal. Keep the editor optional. Any speed claim still needs end-to-end measurements including the cost of collecting evidence and revising the plan, matched successes and overall resolution. No new benchmark without separate authorization.

Preserve the [alternative provider checks](2026-12-24-swe-observatory.md#starting-on-either-diagnosis). Both suppliers must be active before either reply is released. The paired plan must verify before the delayed mapper responds. Match requests, proof, patch and resources. Also exercise late binding, double withdrawal, consumed edges, both reports, changed evidence and live versus replay prefixes. The observed benefit depends on the injected delay. A future authorized comparison must include the cost of obtaining alternative diagnoses and account for mistaken early evidence.

Preserve the [shared finding tests](2026-12-24-swe-observatory.md#sharing-a-finding-while-checking-it). A peer must receive the diagnosis before the original check completes. A declined pair must publish nothing. Changing a recorded cause, partner or finding must fail replay. Run OpenSession without editor sources and check attachment separately. Keep publication time, absolute time of first peer request and first verified join distinct. The next comparison needs equivalent planning and model settings, resource counts and resolution data. New benchmark runs require separate authorization.

Keep the [completion tests](2026-12-24-swe-observatory.md#closing-the-goal-on-a-passing-check) for both orders of arrival. With a complete witness, only judgment and proof submission should remain after the final check. With a queued or running guard, keep the goal open. Check the original and current controller journals, absence of transient contradictions, explicit closure of unused checks and the separate clocks for result arrival, admission and verification. Compare full wall time and resolution on matched tasks only after separate authorization.

For [competing patch checks](2026-12-24-swe-observatory.md#checking-competing-patches-before-the-regression-settles), keep the test where a later candidate wins while the first check remains blocked. Require separate clean checkouts, strict spare capacity, shared prerequisite identity, admission before every verdict, stable previous failure information and rejection of reordered launches. Track time from the first passing patch observation to the supported join. Measure startup and the cost of processing other completed verdicts independently. The final speed and resolution gates require separately authorized matched SWE data.

The [incremental checks](2026-12-24-observatory.md#checking-public-interactions-as-results-arrive) passed the two-way progress, withdrawal, nested join and fresh input controls. Keep the tests where a repair depends on independent progress and a stale worker outlives its input. Require matching computational replay of the current and previous contracts. Measure the delay before first dispatch and from queued reply to accepted evidence separately. The comparable SWE timing and resolution gates remain open.

For [integration checks](2026-12-24-observatory.md#repairing-an-interaction-in-an-open-session), preserve independent verified jobs and checks, replay saved downstream implementations before requesting repairs, and skip refuted combinations only when every relevant version still matches. Keep held-out results outside the feedback loop. Require the same decisions in a headless replay and successful view removal and reconnection on a running team. Keep full-cost matched SWE timing and resolution as separate open gates until another benchmark is explicitly authorized.

For [shared goal contracts](2026-12-24-observatory.md#competing-for-the-same-output), require a separate supported verdict per author, rejection of mismatched ports and dependency sets, no publication from superseded tickets, and exactly the winning source in the dependent request. Check that unavailable and exhausted authors leave siblings eligible. Record backjumps separately from repair dispatches. Replay the observed queue independently of wall-clock delays. Preserve equivalence of the [filtered scene](2026-12-24-observatory.md#timing-the-outer-projection) to the original frozen observation. Further work includes recovery after a failed integrated check, controlling the cost of competing calls, and measuring first-worker preparation with comparable resources.

Preserve [release on verified dependencies](2026-12-24-observatory.md#release-on-verified-dependencies). Require a sibling's correction, a dependent repair and all mandatory checks to progress while an earlier request is outstanding. Check both priority and available capacity. Require identical scheduling, revisions and checks on replay, including the previous journal format. Retain the [whole-goal race](../experiments/world-search/examples/compete.lain) where partial success cannot cancel an outstanding solution. Account for time before the first worker, waiting after a reply, verification, scene capture and shutdown when testing any authorized performance claim.

Keep the [closed probe check](2026-12-24-swe-observatory.md#closing-a-probe-and-releasing-its-world) with the live session tests. A late reply must lose permission to publish while an independent repair remains eligible. Check for incidental contradictions during ordinary judgments and measure retention across released worlds separately from growth within an active owner.

For [open DDB sessions](2026-12-24-swe-observatory.md#ddb-in-an-open-session), retain the headless checks for independent ports, late readers, genuinely separate worker ownership, receipt races and fresh reruns. Keep an editor attach, detach and reattach check against the same run. Measure retained memory and receipt latency over long histories before relying on the session for extended searches. A separately authorized comparison must charge compiler preparation and feedback along with all planning, verification and synchronization.

[Evidence dependencies](2026-12-24-swe-observatory.md#starting-a-job-before-its-provider-finishes) let an editor or a verifier start from an observation while another branch continues. Require the exact observation in its first request, completion of all hard prerequisites and the same independent verification. Include time to compile the condition and count remaining model requests. The two warm scripted pairs saved time with five seconds of overlap available. For shorter tasks, measure whether the wait avoided covers the additional planning and whether using partial context increases repairs. A live SWE comparison still needs separate authorization.

Use the [archived timelines](2026-12-24-swe-observatory.md#where-the-historical-time-went) to prioritize earlier candidate and regression submission. Track elapsed time, completions, overlapping model and tool intervals, time waiting for results to be consumed, and time from evidence to verified join. Minimize unnecessary turns on the critical path. A faster rule lookup addresses only a local cost. Require stable answers with late-bound rules in disjoint situations, no activation of unrelated handlers, and rejection of incompatible observations. Retain the matched-success and overall resolution gates. No new benchmark is authorized.

For [opening source context](2026-12-24-swe-observatory.md#opening-context-from-the-clean-git-tree), require first-request delivery in each role's own preference order, no dirty or external files, fallback inspection on lookup failure, private replay and the same independently verified patch. Count costs through verification. [Varying control order](2026-12-24-swe-observatory.md#measuring-delivery-and-first-use) showed a first-use penalty and two smaller elapsed times after warm-up. Measure the added prompt cost and whether a live agent uses the excerpts before attributing a speedup. The comparison with historical Heuristic still requires separate benchmark authorization.

The [historical journal audit](2026-12-24-swe-observatory.md#does-this-address-the-historical-slowdown) found no failed patch check in the three archived searches. Prioritize how quickly a solver can produce a candidate and a discriminating check. Separate the first agent edit, frozen candidate, clean regression, first verdict, supported join and shutdown. Attribute planning and dispatch before each milestone. For [strategy comparisons](2026-12-24-swe-observatory.md#what-selective-cancellation-changed), account for which policy first prepares a shared query. Preserve the official matched-success and resolution gates.

For [stopping refuted work](2026-12-24-swe-observatory.md#stopping-checks-on-a-refuted-candidate), require proof before interruption, keep independent work running, ignore late replies, and account for the occupied slot until release. Test a stoppable check and a slow one that finishes after repair begins. Include the release delay and worker shutdown separately from time to verification. A simulated stop alone cannot establish real container teardown latency.

The [warmed order comparison](2026-12-24-swe-observatory.md#how-much-time-the-earlier-failure-saved) met the feedback and coverage gates. The time to a verified result increased. Measure planning and policy costs before the repeated failure and the cost of running rejected work through shutdown. Keep the two clocks visible and require an end-to-end gain before claiming a speed improvement.

For [adaptive check ordering](2026-12-24-swe-observatory.md#ordering-checks-after-the-failure-moves), preserve the prior failure for in-flight work, select a new row for a fresh alternative, compare only complete cases with their original inputs and reject an invalid projection. Test both a recurring failure and a change of failure mode. Keep final coverage mandatory. Before relying on the result for live performance, measure net benefit after planner and comparison time, including cases with no repetition, slow cancellations, competing revisions and sparse complete evidence. No new benchmark is authorized.

For [command references](2026-12-24-swe-observatory.md#reusing-a-private-diagnostic), preserve single-request, same-agent delivery under compaction. Check rejection without a paired edit, rejection on clean base, fresh verification on a frozen patch and replay with changed commands. On any separately authorized comparison, measure how often a suggestion leads to a submitted probe, how often it reproduces, and time from private failure to accepted probe. Count the extra request and checkout when the solver investigates before submitting. Retain the full official resolution and matched wall-time gates.

For [conditional checks](2026-12-24-swe-observatory.md#checking-a-patch-before-the-regression-is-established), keep the ordinary tool limit, prevent provisional results from changing proof or learning, and verify both result orders and rejection without a second execution. Preserve the same edit across the mapper and solo controls. For an authorized comparison, measure time to the first submitted discriminating command separately from the time to check it. Track private diagnostic attempts, verification work discarded and model requests through the join. Keep the existing official resolution and matched wall-time gates.

Preserve [the paired Git control](2026-12-24-swe-observatory.md#reusing-an-idle-interpreter) and [session isolation tests](../experiments/world-search/observatory/swe/test_sessions.py). Require fresh proofs, planner pools and separate verified edits, plus no effect replay on channel failure. For any separately authorized comparison, distinguish first issue and later issues, include all initialization and waiting through the verified join and report the full set of resolutions alongside matched times. Do not extrapolate the scripted time difference to Heuristic.

For further work on initialization, preserve the [cold Git test](2026-12-24-swe-observatory.md#end-to-end-local-checks), including first use of the Lain policy, the isolated planner, the original base and the verified diff. Report all setup before verification. Require distinct solve state, proof branches, receipts and child worlds even if immutable code is shared.

Preserve [conditional selection](2026-12-24-swe-observatory.md#conditional-work-in-the-scheduler) across both problems. Keep duplicate rows and original order, skip absent rules, and ensure unrelated observations do not increase the number of Lain activations. Check accepted plans, watches, refutations and joins before comparing total dispatch time on identical inputs. The end-to-end criterion remains time to a verified solution and resolution rate on separately authorized matched issues.

Keep the [bounded delegation case](2026-12-24-swe-observatory.md#recovery-with-both-model-slots-occupied) as a regression test. With both slots busy, require one selective withdrawal, no dependent model request, an independent guard on base and winner, a revised strategy in a new situation, and deterministic replay. A simultaneous verified solution must take priority. For a future authorized speed comparison, include time spent waiting and replanning, cancelled work and changes in resolution on the same issues with equal budgets.

Preserve [decision equivalence](2026-12-24-swe-observatory.md#results-on-identical-decision-inputs) when changing how a placement rule is evaluated. Keep the priority tampering test independent of the timing inputs. Evaluate speed on the full verified interval, including time spent waiting for evidence. A smaller dispatch total is only one part of that interval.

Preserve [promotion of a mapper's early candidate](../experiments/world-search/observatory/swe/test_promotion.py) with zero additional calls before its first verdict in the scripted case. A [stalled probe](../experiments/world-search/observatory/swe/test_explore.py) must let the author take over, a solo actor must continue immediately and independent work must remain eligible. The [archived probe](2026-12-24-swe-observatory.md#when-the-archived-probe-became-available) started long after a matching diff appeared. Track the first accepted regression and first frozen patch separately. Include the delay to dispatch, all verification work and the full time through supported join. Fewer calls alone cannot establish a speedup.

For [sandbox startup](2026-12-24-swe-observatory.md#starting-the-planner-during-a-model-call), compare identical plans with and without the reservation. Include all elapsed work from the start of the journal. Keep the zero-allowance and solo paths free of reservations. Track unused processes and preserve the original use count, authoring isolation, cleanup and proof. The main opportunity remains reducing unnecessary serial model calls before verification. An authorized live comparison must still show a net advantage in time to first verified solution with equal or better resolution.

For [evidence-driven delegation](2026-12-24-swe-observatory.md#waiting-for-useful-evidence), preserve immediate continuation by default, isolation between groups, release on settlement and priority for the triggering fact. Evaluate lost exploration time and strategy evaluation cost together with avoided requests. Require an independently observed wall-time advantage on matched successes and at least historical resolution under comparable budgets. Further SWE runs require separate authorization.

Preserve [one-turn verification proposals](2026-12-24-swe-observatory.md#checking-and-editing-in-one-turn) under partial capacity, including correct recovery after an invalid check. Measure first-patch latency separately from the first check on a patch. An initial edit can be speculative. Track wasted model turns when a fast result overtakes another hypothesis and when an expensive check holds an actor with useful independent work. Compare full wall time, budget use and verified outcomes with historical Heuristic only after separate authorization.

The [historical Django journal](2026-12-24-swe-observatory.md#where-the-time-went-before-integration) puts the main opportunity before integration. Prioritize time to a first checkable edit, model turns before that edit, useful feedback while exploration is in flight and cancellation after verification. Separate overlap from savings. Keep the end-to-end gate on matched official successes and overall resolution. No new benchmark without separate authorization.

[Concurrent planning](2026-12-24-swe-observatory.md#concurrent-planning) covers independent progress, stale proposals, cancellation and both arrival orders. Preserve these controls and [parallel verdict estimation](../experiments/world-search/docs/combinators.md#estimating-time-to-a-verdict). Check whether forecast savings survive changing failure modes, occupied workers and the cost of asking for a proposal. Compare with direct action under the same budgets, including all elapsed time through verification. Keep every proof requirement mandatory. Live measurements still need separate authorization.

[Isolated planning](2026-12-24-swe-observatory.md#isolated-planner-reuse) must preserve independent worlds, explicit inheritance, cancellation and fresh replay. Include cold and reused process costs in first-solution accounting. Measure whether learned choices repay their planning costs and whether agents can proceed with independent work while a proposed revision is pending. Preserve the [prepared dispatch](2026-12-24-swe-observatory.md#scheduling-and-feedback-time) controls. The matched Heuristic gate still requires separately authorized benchmark evidence.

[Reordering checks](2026-12-24-swe-observatory.md#learning-from-verifier-results) saved one launch in each of two controlled domains. The next acceptance gate is elapsed time saved after counting proposal generation, isolation, policy evaluation, overlap and work already in flight. Preserve every verification obligation. Test transfer to changing failure modes and concurrent proposals. A benchmark still requires separate authorization.

[Evidence selection](2026-12-24-swe-observatory.md#agent-feedback-and-context-replay) now has tests for a busy shared history and actor-specific feedback. Preserve the link from each request to earlier evidence. Verify feedback against actual transport records, measure its cost and check whether it reduces repeated work on matched tasks when benchmarking is authorized. The speed and resolution gates remain open.

[Single and parallel teams](2026-12-24-swe-observatory.md#team-size-and-priority-controls) now share the same proof contract. Require future strategies to preserve dependency eligibility and check coverage while adapting to observed costs. Account for model work avoided, remaining synchronization, isolated plan evaluation and first-verified time separately. Any new benchmark still requires explicit authorization.

The [protocol 3 controls](2026-12-24-swe-observatory.md#strategy-inheritance-and-decision-replay) cover concurrent trials, selective recovery, strategy inheritance and replay of completed decisions. Continue moving orchestration choices into Lain. Measure strategy selection against observed work in multiple domains, including the cost of isolated planning. Check recovery after process interruption and cancellation with real effects separately. The acceptance gate requires faster matched time to first verified solution than historical Heuristic and at least its overall resolution rate. Include planning, verification, orchestration, overlap and failed work in the accounting. No additional benchmark is authorized.

The [offline response checks](2026-12-24-swe-observatory.md#response-handling-after-the-pilot) cover the unsupported finish observed on SymPy. Provider recovery, scheduling and end-to-end speed still need evidence.

[Agent-authored SWE](2026-12-24-swe-observatory.md#final-review-of-graph-2rum4eoy) demonstrated one verified nested solution. The speed and full coverage gates failed. The only shared success took 9.16× the historical time and two graph attempts were ungraded. A future comparison needs reliable response handling, independent scheduling of ready siblings, bounded planning and safe resource headroom. No repeat is scheduled.

The [SWE DDB control](2026-12-24-swe-observatory.md#ddb-solve-path) covers selective recovery. The [fixed-role pilot](2026-12-24-swe-observatory.md#cancellation) was cancelled. Require agent-authored Lain graphs, isolated plan evaluation, verified subgoals, trace playback and dependency-driven dispatch on the three matched SWE issues. Require valid official grades and compare wall time on jointly resolved issues.

[SWE pilot](2026-12-24-swe-observatory.md) replay passed on three issues. Its archived patch-validation times are separate from the live measurements.

The [observatory control](2026-12-24-observatory.md) passed isolated source revisions, executable job decomposition, concurrent submission, verified joins, selective repair, semantic capture, a standalone browser replay and deterministic re-execution. The next live gate requires an available Flash endpoint and loopback HTTP. Check real model replies and SSE reconnect, then compare solo and team runs against identical held-out cases with matched budgets. Measure solution rate, time to first verified answer and tokens. The local controlled timings establish implementation cost only.

The [model-guided choice control](2026-12-23-guided-search.md) passed for a bounded scalar menu, verified retry and preservation of independent work. Live quality and cost require a separate comparison against deterministic ordering with the same verifier.

[Composable search](2026-12-23-composable-search.md) completed M0–M7. The [experiment guide](../experiments/world-search/README.md) covers situation joins, continuation laws, DDB soundness, scripted goal repair and candidate evaluation, and executable examples. The [resource comparison](../experiments/world-search/docs/benchmarks.md) establishes the measured overhead. Physical parallelism, live agent runs and durable checkpoints remain deferred.

The [profiling follow-up](2026-12-23-world-search-profile.md) is complete. The opaque collection optimization was cancelled to keep collection processing in the propagator network.

The [world and search gates](2026-12-23-world-search.md) closed through M6. The checks covered branch isolation, disposable support, history replay, dormant recovery, exhaustive additive search and a paired resource comparison. The measured costs preclude a speedup claim. Editor migration and planning are outside this experiment.

The isolated question-rooted comparison checks executable pricing, bracket repair, three linked arithmetic turns, receipt routing and a historical quote after a TTMS revision. The report retains both the original attempts and the receipt-assisted comparison. [Experiment and results](2026-11-26-dependency-context.md)

Updated 2026-11-14. The [original proposal](lain-agent-harness-proposal.md) defines the research scope; this page translates its phases into current evidence and remaining gates. [Status](STATUS.md) records outcomes, [issues](ISSUES.md) records limitations. The ordering below is a working plan, not authorization to exceed module boundaries.

## Original five phases

| Phase | Demonstrated subset | Remaining acceptance |
| --- | --- | --- |
| 1. Persistent invocation representation | Live lexical history; selected executable definitions rebuilt in another process | Define durable identity/state/effect contract; distinguish reconstruction from exact suspended-state resumption |
| 2. Network discovery | Real Datalog metadata/dependency discovery | Semantic/hybrid retrieval, retrieval quality and larger catalogs |
| 3. Reusable subroots | Actual callable reference, instantiation and composition | General extraction, compatibility checks, stable version and fork semantics |
| 4. Dependency-aware reuse | Changed-policy selection, exact supports, withdrawal/restoration and isolated updates | Broader automatic assumption checks and stale/incompatible result rejection |
| 5. Reactive cumulative execution | Small reactive compositions update without extra inference | Long sequences, bounded resource growth and demonstrated cumulative benefit |

## Immediate sequence

1. **Complete the corrected retained-versus-fresh pilot.** Preserve earlier artifacts; use identical generation settings, Lain-built user messages and one attempt per arm when resource admission/provider availability allow. Require completed provider responses, raw HTTP status/body, admitted source, delivered answers and actual callable application evidence. Separate transport/setup failure from generated-code failure. The requested corrected-2 run is terminal: retained 3/3 correct with no reusable callable; fresh has no provider result. Review is complete. The separately authorized fresh-only rerun subsequently completed 3/3 correct with no reusable callable; see its terminal review below. Do not silently start another trial.
2. **Assess reuse independently of correctness.** A correct answer does not prove reuse. Check retained callable identity and applications, lack of redeclaration, unknown handling and earlier item-value isolation. Account for every provider call and all compilation/restoration work. This pilot is not an information-parity D-007 head-to-head comparison.
3. **Strengthen semantic validation.** Design a wrong computation that passes the current inequalities. Test a stronger executable contract, rejection before delivery, bounded real correction and repair exhaustion without supplying a solved formula.
4. **Repeat across fresh trials and broader tasks.** Freeze contexts/settings and report all attempts. Establish failure rates and matched retained/fresh cost comparisons before claiming improvement from cumulative memory.
5. **Expand persistence and scale separately.** Test larger/deeper source bundles, version mismatch, missing dependencies, replay and input revisions. Measure graph/observation growth, admission time, memory and retrieval costs. Define explicit acceptance before broadening to durable effects or suspended state.

## Full-harness acceptance still needed

- Repeatable end-to-end sessions with distinguishable transport, compilation, readiness, semantic and resource failures.
- Reliable discovery and applicable reuse across independent invocations, with exact source/provenance boundaries.
- Lifecycle rules for dormancy, reactivation, cancellation, stale external results and effect replay.
- Resource-bounded operation on longer workloads; passing focused controls plus representative real trials.
- Original environment-only conversation construction criterion: the model itself builds history/messaging connections, three acknowledged rounds, final recall, recorded earlier messages/replies in later requests, stable worker/child and replay safety. Infrastructure supplied by later experiments does not retroactively satisfy this criterion.

No duration or percentage-to-completion is assigned: these are research/engineering gates with unequal effort and uncertain outcomes.

Completion monitoring is now deployed for the current pilot; use its event to review terminal evidence and update these pages. The smoke event has now triggered a follow-up review after the implementation turn ended. Separately test an already idle/disconnected destination or daemon restart if those lifecycle guarantees are needed. Do not infer experiment success from a notification or automatically restart resource-stopped work.

The shared-clock/live-queue refinement has passed its first controlled compiled run. Review [its source and limits](../tools/scheduler/live_queue/README.md) before replacing the older monitor. Next gates are real adapter integration, task removal and late-callback behavior, durable receipt/queue recovery and bounded retention; do not treat the previous stop-per-job draft as accepted.

## Real queue IO and lifecycle follow-up — November 15

[The full IO run](../tools/scheduler/live_queue/FULL-RUN.md) passed using real receipt files and one Codex CLI notification. Extension replay, duplicate queue entry and a fresh owner with saved acknowledgment caused no duplicate send; closed-owner callbacks were rejected. The queued self-test event subsequently arrived in this conversation and both receipts were reviewed. The shared-clock version remains undeployed. That map-list version retains completed watchers; the disposable-session map-task implementation below supersedes the earlier proposal, but does not remove parent queue nodes.

## Disposable task scopes — November 15

The [map-task lifecycle test](../tools/scheduler/map_task/README.md) now passes, including collection probes for retired child owners/networks. Before deployment: connect the durable real IO boundary, test failure/ambiguous-send behavior and recovery, define parent queue compaction and completed-identity retention, and measure long-lived tasks and many sequential task admissions. General captured-closure transport and arbitrary shared-subgraph deletion are outside this implementation. The currently deployed older monitor is unchanged.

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
peak. Evidence: `$HOME/reports/heuristic-scheduler-20261115/disk-tasks-2/`.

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
with config `$HOME/.local/state/lain-scheduler/config.json`. It monitors only;
no experiment-launch capability. The previous pilot is finished and not requeued.
Deployment health/result and backup unit are under
`$HOME/reports/heuristic-scheduler-20261115/deployment/`. Read its result.json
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
immutable JSON event files under `$HOME/.local/state/lain-scheduler/queue/log/`.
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

Evidence: `$HOME/reports/heuristic-scheduler-20261115/ingress-final/`,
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
`$HOME/reports/heuristic-cumulative-20261114/fresh-rerun-20261115/`.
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
`$HOME/reports/heuristic-cumulative-20261114/fresh-rerun-20261115/RESULTS.md`.
The scheduler delivered the terminal event and receipts were reviewed. No additional
attempt, restart, kernel change, commit or push. Next scientific question is whether
a task/context elicits a reusable abstraction; no new experiment is authorized here.


## Staged cumulative pilot — November 15

User authorized a staged pilot and, if successful, 150 questions. Gate scaling on correct answers, complete/admitted implementations, and actual retained callable reuse across the numeric questions. Frozen scale-selection.json chooses the first 150 of the existing 160 rule-family entries; preserve IDs and report pilot overlap separately. Evidence and executable Lain: $HOME/reports/heuristic-cumulative-20261114/staged-20261115 (`$HOME/reports/heuristic-cumulative-20261114/staged-20261115/README.md`).

Checkpoint 2026-11-15T08:50:17.768984+00:00: controlled retained/fresh checks passed (nine stages each; shared versus separate callable identities verified). Real-Qwen two-arm pilot launched as `lain-test-5b43220bebde45628f6a4dad4867c960.service`; acceptance and scale gate pending.


## Staged pilot terminal review — November 15

The staged cumulative pilot did not pass the gate. Keep the frozen 150-item selection pending; do not scale based on successful HTTP calls or planning claims. Potential next isolated experiments: disambiguate final answer versus current phase output, and check implementation against its own chosen interface. These have not been run. See reviewed evidence (`$HOME/reports/heuristic-cumulative-20261114/staged-20261115/RESULTS.md`). Prior running checkpoints are superseded.


## Print-shop scale campaign — November 16

User authorized scaling the successful print-shop condition. Freeze 30 matched five-question episodes (150 questions per arm), alternate arm order, preserve all failed episode tails in denominator. After controlled wiring compatibility, run the campaign without a new real-model success gate. A 48-hour wall bound, disk floor and watchdog may leave a documented partial campaign; no automatic restart. Frozen plan and evidence (`$HOME/reports/heuristic-printshop-scale-20261116/PLAN.md`).


### Scale launch checkpoint — November 16

Controlled compatibility gate passed; authorized scale campaign now launched without another small real-model gate. Review all outcomes and incomplete denominators at terminal/deadline; do not restart interrupted work automatically. Evidence (`$HOME/reports/heuristic-printshop-scale-20261116/CHECKPOINT.md`). Earlier prepared/control-running checkpoints are superseded.


## Print-shop scale terminal review — November 16

Scale campaign terminal and incomplete: retain all evaluated failures, 18 unreached retained episode tails, unstarted questions and one executed/unscored fresh session. Future work would need readable diagnostic serialization and bounded repair context before any separately authorized continuation. Do not treat 150 per arm as completed. Reviewed report (`$HOME/reports/heuristic-printshop-scale-20261116/RESULTS.md`).


## Pi model extension — November 16

Evaluate one five-question retained episode per backend on print-shop. Count actual callable identities/applications, answer correctness, repairs, tool usage and extra provider budget. Do not infer reliability from this one pair or expand automatically. See [implementation and evidence](2026-11-16-pi-model-extension.md).


## Pi comparison terminal review — November 17

Small Pi/direct comparison terminal, not pending. Do not scale based on integration success alone. A potential next comparison is bounded planning-validation feedback or shared typed plan submission under Lain; neither was implemented or run during review. Full evidence (`$HOME/reports/heuristic-pi-20261116/RESULTS.md`). Previous running checkpoints are superseded.

## Queryable context acceptance gate — November 17

Follow the [checkpoint and remaining work](2026-11-17-queryable-context.md). First
run `bash tools/run_context_checks.sh` where the watchdog launcher is accessible.
Then implement and verify the Lain policy, 12,000-token input limit with matching
chat-template counting, four retrieval rounds and one correction per stage. Run
the five-task matched print-shop comparison only after controlled gates pass.
Keep LifelongAgentBench expansion paused; preserve earlier failed controls.

Queryable-context host access was restored on continuation. Storage/inspection
checks passed 4 tests / 30 assertions; controlled full-policy checks are in progress.
Keep real comparison gated on complete policy and tokenizer verification.

Queryable-context controlled gates and matching-tokenizer calibration now pass.
Run shared Qwen preparation once, replay its complete responses into independent
indexed/full-history sessions, then execute the two isolated ablations. Preserve
all failures and count preparation/index/repair costs. Do not expand LifelongAgentBench
or claim a performance benefit from this single pilot.

## Queryable context review gate — November 17

The requested candidate and bounded pilot are implemented and reviewed in the
[final report](2026-11-17-queryable-context.md). Storage/session controls, tokenizer
verification, shared source replay, both primary conditions, two ablations and
cost/reuse reconciliation are complete. Indexed acceptance is **not** satisfied;
three later indexed tasks were unreached after the first continuation's host error.

Before another separately reviewed pilot: clarify that retrieval results become
the next working evidence, improve verified individual-operation query/metadata
examples, investigate late-failure containment through public session surfaces,
and review the full-history transcript representation. Preserve the original
failed pilot and its costs. Do not silently rerun it or insert a solved retrieval
network. Keep LifelongAgentBench expansion and its compatibility revisit paused
until the context mechanism passes review and acceptance. Performance benefit
would still require repeated matched sequences after a successful feasibility run.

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

For [planner delegation](2026-11-21-planner-delegation.md), score ambiguity recognition, assignment publication, concurrent execution, and evidence-dependent selection individually.

The described-link prototype checks whether stored premise references survive a later revision and whether the selected evidence packet contains the linked originals. A subsequent budgeted retrieval trial can measure which descriptions need to enter each question's context. [Experiment](2026-11-26-dependency-context.md#stored-descriptions-for-dependency-links)

Assess generalization on longer histories with naturally recorded dependency edges and cases where neither stored tariff applies. [Reuse experiment](2026-11-26-reuse-context.md)
