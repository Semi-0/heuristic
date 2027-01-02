# Heuristic — a Lain agent harness

[The Mistral Nano follow-up](docs/2027-01-02-nano.md) tests three January assignments with the same Autolith client.

[When an agent stops before submission](docs/2027-01-02-turn-recovery.md) compares the January SCC streams with controlled failures in three clients.

**January 2 · [Modeling scc in Lain](docs/2027-01-02-model-first.md#execution-record).** The [completed Go trial](docs/2027-01-02-model-first.md#final-january-results) compares direct work, fixed delegation, solo modeling and model-guided delegation. In the [JVM follow-up](docs/2027-01-02-jvm-follow-up.md#final-jvm-results), a Lain model exposed a transient overflow. Both workers stopped before submitting an application.

**DDB work paused for architecture review on December 28.** The [last SCC run](docs/2026-12-28-scc-pair.md) stopped before any worker received a grant. Autolith passed task 1 in an earlier run. The [architecture review](docs/2026-12-28-ddb-evidence.md#where-the-current-design-departs-from-the-goal) explains what remains open.

[DDB search over declared checks](docs/2026-12-28-ddb-evidence.md) connects worker predictions, actual command results and Lain's next choice. The report separates the controlled checks from the [SCC benchmark](docs/2026-12-28-scc-pair.md).

[SCC pair 1](docs/2026-12-28-scc-pair.md) · [Current results and open work](docs/STATUS.md) · [Research objective](docs/DDB-GOAL.md) · [Archived parallel plan checks](docs/2026-12-27-parallel-plans.md)

[A custom Lain plan processed six observations in 33.5% less time](docs/2026-12-27-isolated-cost.md). The offline comparison preserved the same grants, deadlines and settlements. Both data and the mapping function can arrive late.

[Reviewing a refutation while the planner is busy](docs/2026-12-27-review-backlog.md). In a controlled replay the new Lain policy delivered a fresh grant at the first free observation and the context builder selected the public rejection.

[A deadline can outlast an occupied slot](docs/2026-12-27-deferred-review.md). The Lain supervisor now remembers an unreviewed expiry until the planner can take a turn.

[Preparing Lain scheduling operations](docs/2026-12-27-offer-cost.md) reduced elapsed time by 56.6% on 14 fixed inputs. The offline replays show how much of each recorded allocation went to the offer policy.

[A Lain continuation can restore earlier answers](docs/2026-12-27-revisit.md) after a domain is removed and reopened. The private replay shows a guarded worker decision based on those answers.

[The first live receipt test](docs/2026-12-27-live-first-receipt.md) measured 9.826 s from command result to planner context on a local repair. The planner and worker shared the next grant.

[An optional Lain review policy](docs/2026-12-27-first-receipt.md) gives a spare slot to the planner when a direct command returns.

[Isolated completion monitoring](docs/2026-12-27-private-wake.md) reuses the Lain scheduler for one previously started job.

[Paired DeepSWE observation](docs/2026-12-27-paired-observer.md) now distinguishes a posted planner note from its arrival in a worker request on a staged copy.

[Interrupting a worker](docs/2026-12-27-interrupt.md) follows a private planner message from a controlled review to the next worker request.

[Planning latency](docs/2026-12-27-early-opening.md) measures time to the first command separately from time to verification.

[Direct-command feedback](docs/2026-12-27-dispatch-outcome.md) traces what the planner and worker each learned from one failed operation.

[A live Flash session from planning through verification](docs/2026-12-27-live-pace.md)

[DeepSWE accounting after the deadline](docs/2026-12-27-paired-settlement.md)

[DeepSWE paired readiness and timing evidence](docs/2026-12-27-paced.md)

[Flash recovered from a refuted candidate](docs/2026-12-27-refutation-review.md) by writing a replacement Lain plan. The new worker received the rejection and verified a different patch.

[Flash redirected a worker mid-task](docs/2026-12-27-live-reviews.md). The replay separates a change received by the worker from a later hint that stayed on the board.

[A timed Flash review](docs/2026-12-27-structured.md) reached a running task. The worker verified its repair independently after the planner returned an invalid action.

[December 27 · Lain budgets for a live Flash review](docs/2026-12-27-deliberation.md) traces the planner's truncated answer and the worker's independently verified repair.

[December 27 · Flash review deadline](docs/2026-12-27-questioned.md) tracks the worker's verified patch and why the planner held a slot for another four minutes.

[December 27 · A Flash planner and worker in flight together](docs/2026-12-27-dispatch-history.md) traces a rejected planner command and the worker's independently verified patch.

[December 27 · Opening choice and early feedback](docs/2026-12-27-open-choice.md) shows a local Flash planning decision and an offline Lain review during a silent command.

[December 27 · A live Flash planner review](docs/2026-12-27-planner-context.md) tests what the planner receives and how its response affects the goal graph.

[December 27 · Planner feedback after a backjump](docs/2026-12-27-offer-session.md) compares the time to inform both the planner and its replacement worker, with a private goal graph.

[December 27 · Supervision after a planner revision](docs/2026-12-27-portfolio-guard.md) follows one recorded Flash decision through worker replacement and evaluator turnover in a separate offline build.

[December 27 · Supervision through the standard client](docs/2026-12-27-portfolio-session.md) shows an offline replay of a Flash revision that changes workers after a failed check. The staged integration leaves the frozen DeepSWE run intact.

[Live standby dispatch](docs/2026-12-27-supervised-flash.md) follows an automatic reassignment through a verified local repair and the remaining time until all model slots were free.

[Supervision under load](docs/2026-12-27-supervised-transfer.md) traces a missed Flash review and shows how a Lain plan can dispatch standby work on timeout.

[Worker supervision](docs/2026-12-27-supervision.md) shows how the Lain planner reviews small milestones, pauses, resumes, redirects and stops workers.

[Short planner answers](docs/2026-12-27-answer-handoff.md) follows a live intervention from a DDB rejection through the next worker command, verification and slot release.

[Worker feedback and planner response](docs/2026-12-27-policy-prefix.md) measures what reached the workers and how much time passed before the next command in the stopped SCC assignment.

[What changes after a review](docs/2026-12-27-feedback-effects.md) follows a planner response from a failed check through worker action and backup scheduling.

[Planner and worker feedback](docs/2026-12-27-review-choice.md) follows a failure into both contexts and measures the cost of requesting review in Lain.

[Concurrent Flash feedback](docs/2026-12-27-concurrent-feedback.md) tracks DDB evidence into a live planner and worker, then follows the verified repair through provider release.

[Planner feedback and recovery](docs/2026-12-27-plan-transfer.md) follows a refuted candidate through a planner decision and compares four saved plans on different repairs.

[DeepSWE SCC pair](docs/2026-12-28-scc-pair.md) · [Private graph](https://100.83.165.122:8451/#deepswe)

[GX10 status](docs/2026-12-27-autolith-host.md) records the verified host configuration.

[Optional worker review](docs/2026-12-27-worker-review.md) lets a worker send partial evidence to the planner. The [current candidate](/home/lain/reports/lain-deepswe-20261225/worker-review-option/catalog.json) has passed offline binding checks.

[DeepSWE comparison](docs/2026-12-27-autolith-comparison.md) shows DDB and Autolith side by side at the two-hour checkpoint and full budget. The recorded SCC task remains interrupted.

[DDB research goal](docs/DDB-GOAL.md) tracks time to independent verification and resolution against Autolith on DeepSWE. The [earlier Heuristic comparison](docs/2026-12-27-request-timing.md) uses archived SWE-bench tasks.

[Planner timing in Lain](docs/2026-12-27-participant-clock.md) lets a plan compare its own estimate with the remaining budget before inviting another review.

[Planner feedback timing](docs/2026-12-27-feedback-clocks.md) follows evidence from a worker or a backjump into a review, through a policy decision and on to a worker request.

[Direct starts with optional planner review](docs/2026-12-26-responsive-entry.md) let a worker request a new decision with partial evidence. The opt-in Lain policy passed three scripted cases through the existing DeepSWE endpoint. Live effectiveness remains open.

[Local Flash opening study](docs/2026-12-26-measured-opening.md) records five unsuccessful planning attempts and the scope of the completed local diagnostics. No official SWE score was collected.

[Five paired Flash planner decisions](docs/2026-12-26-review-decision.md) measured the time spent asking whether to consult again. All ten local repairs verified with scripted workers. A synchronous question delayed every repair compared with the earlier fixed plan.

[Model slot withdrawal](docs/2026-12-26-slot-release.md) passed a scripted single-slot reassignment and withdrawal at proof. Live provider confirmation is pending.

[Working during a Flash review](docs/2026-12-26-live-review.md) verified five local repairs in 35.1 s on average, with 147.1 s full wall. The comparison includes waiting and no-review controls with scripted workers.

[Concurrent recovery](docs/2026-12-26-author-context.md#working-during-the-review) exercised a second backjump while the original planner was still reviewing. The controlled replay tracks proof and final release independently.

[Planner context](docs/2026-12-26-author-context.md) verified five local repairs in each arm. Flash replaced the running Lain plan once. Nine other consultations exhausted the output budget before acting.

[After the last grant](docs/2026-12-26-review-at-zero.md), a Lain plan can keep or withdraw running calls. Two scripted controls verified the same repair through different workers.

[Reassignment after a rejected patch](docs/2026-12-26-arrival-review.md) verified 4/5 repairs with early review and 2/5 at expiry. The one matched success was faster at expiry. All cases used a fixed plan and a seeded failure.

[Selective review in Lain](docs/2026-12-26-selective-review.md) lets the planner reconsider one assignment on fresh evidence while independent workers keep their deadlines.

[Follow a rejected patch](docs/2026-12-26-refutation-feedback.md) from failed check through backjump to the worker prompt that received the result.

[An alternate Lain plan](docs/2026-12-26-policy-recovery.md) recovered from a failed decision in three scripted controls. The local replay shows how a learned refutation and work in flight survive the switch.

[Generation feedback](docs/2026-12-26-generation-feedback.md) changed four real Flash grants. Both policies verified five of five small repairs. The responsive rule won two pairs and had a lower mean wall time. The largest win came without a change in allowance.

Flash used [optional command continuations](docs/2026-12-26-command-continuations.md) for two verified repairs. The only complete pair was slower overall. The report separates inference time, time to check and the interrupted session.

[Five pairs with a live Flash worker](docs/2026-12-26-worker-choices.md) verified 5/5 with submission priority and 4/5 with scheduling first. All four matched patches reached their checks sooner after receipt. Overall wall time improved in two of four.

[The queued submission check](docs/2026-12-26-verification-priority.md) verified the same patch with one fewer scheduling decision in a scripted pair. The [live comparison](docs/2026-12-26-reactive-plans.md) remains interrupted.

[Reactive plans](docs/2026-12-26-reactive-plans.md) can hand off work while a planner is busy. One live consultation overlapped a verified repair. The comparison arm stopped on a policy error. No pair completed.

[Planner questions](docs/2026-12-26-planner-questions.md) let a running Lain strategy ask Flash for a short decision. In five controlled pairs, early review saved 45.3 s on four matched successes but verified one fewer repair. The report separates live choices from scripted workers and offline replay.

[Per-grant generation limits](docs/2026-12-26-turn-limits.md) let Lain choose how many tokens each worker can use. All ten local Flash requests honored the choice. Neither tested allowance yielded a complete rule.

[Planner review](docs/2026-12-26-planner-review.md) lets a Lain plan offer its author a bounded return while other tools run. The local diagnostic separates the effect of this extra decision from the cost of waiting.

[Early and full reviews](docs/2026-12-26-partial-progress.md) compare Flash decisions with incomplete and complete evidence. The report separates control timings from SWE results.

[Agent-selected evidence](docs/2026-12-26-citations.md) lets a teammate cite prior observations in a handoff. Five local Flash pairs tested which evidence survived context compaction.

[Recursive journal lookup](docs/2026-12-26-journal-index.md) lets another worker find earlier shared evidence after compaction. The report includes a local replay and five paired Flash diagnostics.

[Recursive agent journals](docs/2026-12-26-delegation.md) link the goal, its workers and delegated work to private history and reader-scoped observations.

[Open DeepSWE on Blazux](docs/2026-12-26-open-blazux.md) links the private graph and the first verified live request.

[Historical SWE timing](docs/2026-12-26-paired-clocks.md) separates submission from grading and shows the effect of each repository.

A Lain plan can [observe a worker response failure](docs/2026-12-26-response-feedback.md) and choose whether to continue with the same worker. Detailed diagnostic text stays private.

An author can solve directly, define a team or [experiment with search strategies](docs/2026-12-26-expansion.md). A finite problem can grow without repeating all earlier work. The choice to compare or revise belongs to the Lain program.

A DDB worker can [report a discovery while continuing its own work](docs/2026-12-26-action-signals.md). The Lain plan decides when to involve a peer. The replay shows a failed guess leaving another branch's pending command intact.

The DDB agent [chooses how to start](docs/2026-12-26-mixed-opening.md). It can work directly, author a Lain strategy or do both in the same reply. The private replay follows independent tool and model activity through verification and cancellation.

Heuristic explores executable agent memory: a model builds Lain networks that later tasks can inspect, reuse, compose and reconstruct from saved source.

**November 21 experiment.** A Flash planner commissioned two implementation workers through Lain. The live network reused their pricing functions to check new invoices. The planner covered one of the two advertised discount rules. See the [experiment and memory design](docs/2026-11-21-planner-delegation.md) for the controlled and real results.

## Start here

| Document | Purpose |
| --- | --- |
| [Current status and evidence](docs/STATUS.md) | What is implemented, what was demonstrated, and current experiments |
| [Startup and continuation timing](docs/2026-12-26-startup.md) | Compare paired JVM settings and inspect the interrupted SCC timeline |
| [Optional instructions for workers](docs/2026-12-26-assignments.md) | See which workers received guidance and how a wrong hypothesis was rejected |
| [Selecting several workers in one receipt](docs/2026-12-26-ordered-selection.md) | Compare dispatch costs and trace the first command back to the author |
| [Overlapping commands](docs/2026-12-26-tool-release.md) | Trace real tool execution, three withdrawals and physical release in the private replay |
| [First commands or Lain](docs/2026-12-26-direct-work.md) | Follow the author's choice of workspaces, tool results and a later change of team |
| [Open Lain plans by default](docs/2026-12-26-endpoint.md) | Verify the DeepSWE entry point and replay the agent's choice of team size, revisions and signals |
| [Sharing a discovery](docs/2026-12-26-peer-notes.md) | Follow an optional note into a teammate's context and check when it avoided a duplicate probe |
| [Turn context and the first grant](docs/2026-12-26-turn-setup.md) | Compare startup, verification and full wall across eight paired offline repairs |
| [Overlapping evaluation with worker replies](docs/2026-12-26-prefetch.md) | Compare time to proof when a replacement evaluator rebuilds earlier decisions during inference |
| [Changing a goal graph during repair](docs/2026-12-26-evolving.md) | Follow the author dropping a step while preserving an independent report |
| [Faster repeat decisions](docs/2026-12-26-wake-cost.md) | Compare five pairs of scripted solves and trace the first callback setup from a later grant |
| [Sharing a plan's observations](docs/2026-12-26-brief.md) | Follow an optional worker brief from a Lain decision through dispatch and replay |
| [Choosing how much to search](docs/2026-12-26-author-source.md) | Compare a direct Lain plan with a plan that tests and retains a different search order through the same endpoint |
| [Current design](docs/DESIGN.md) | Orchestration boundaries, environment/context construction and source entry points |
| [Plan and acceptance gates](docs/PLAN.md) | Original phases, next experiments and criteria for completion |
| [Remaining issues](docs/ISSUES.md) | Known limitations, failure modes and unresolved research questions |
| [Documentation index](docs/README.md) | Dated experiments, original proposal and historical reports |
| [Composable search tutorial](experiments/world-search/README.md) | Run immutable search, goal repair and candidate evaluation in Lain |
| [Counted turns](docs/2026-12-25-context.md#counted-dispatch-through-opensession) | Check role-specific feedback, support withdrawal and measured prompt costs through OpenSession |
| [Context revisions](docs/2026-12-25-context.md#isolated-view-revisions) | Replay a scripted Lain ranking trial, its fresh validation and the loss of shared support |
| [Recovering dependent subgoals](docs/2026-12-26-tracked-goals.md) | Follow an input withdrawal, retained independent work and fresh confirmation after earlier reports leave the event window. |
| [Choosing when to invite help](docs/2026-12-26-time-view.md) | Compare one Lain plan under two budgets and inspect the timing seen by each worker. |
| [Reassigning an occupied slot](docs/2026-12-26-focus.md) | Follow the author’s choice to keep, replace or reuse a worker and trace a release after a failed check. |
| [Revisiting a slow tool](docs/2026-12-26-tool-clock.md) | Follow a worker changing its own timer, holding a slot idle or inviting a peer during a tool wait. |
| [Revisiting a slow request](docs/2026-12-26-author-timer.md) | Watch a plan invite a peer, keep waiting or preserve independent work across a failed hypothesis. |
| [Preparing the next evaluator](docs/2026-12-26-renewal.md) | Compare startup wait, allocation and proof timing with immediate and delayed feedback. |
| [Refining an existing task](docs/2026-12-26-goal-refinement.md) | Inspect a Flash worker’s original Lain split and the resulting seven-task Django graph. |
| [Faster follow-up decisions](docs/2026-12-26-goal-batches.md) | Compare four scripted controls with the same worker grants and verified result. |
| [Optional subgoals](docs/2026-12-26-goal-trees.md) | Follow three saved Flash programs and see how a plan can choose fewer workers than available slots. |
| [Command and revision](docs/2026-12-26-alongside.md) | See how a worker can start a tool and propose a new Lain policy in one turn. |
| [Optional policy memory](docs/2026-12-26-scan.md) | Compare a changing team with and without memory of a rejected patch. |
| [Dynamic team selection](docs/2026-12-26-select.md) | Give an author one Lain function for deciding who works next as observations and capacity change. |
| [Observatory rule replay](docs/2026-12-26-rule-view.md) | Inspect worker grants, idle slots, retained Lain source and planning costs for two optional strategies. |
| [Learned rule reuse](docs/2026-12-26-rule-reuse.md) | Compare repeated finite search with reusing executable ordering rules on the current roster. |
| [Late-bound teams](docs/2026-12-26-late-binding.md) | Dispatch a team computed by DDB and switch specialists when the relevant evidence arrives. |
| [Optional search in the planner](docs/2026-12-26-study.md) | See how a Lain plan compares search orders, keeps the better rule and changes it when the constraints change. |
| [Open plans and worker signals](docs/2026-12-26-open.md) | Inspect a direct solve, agent-defined dispatch and selective recovery through the same endpoint. |
| [Continuation checkpoints](docs/2026-12-26-restart.md) | Compare the cost of keeping a routing decision with restarting after a failed route. |
| [Recovery after a successful probe](docs/2026-12-26-reserve.md) | Check how one rejected patch can redirect the team and how DDB avoids a second check of the same patch. |
| [Incremental worker selection](docs/2026-12-26-incremental.md) | Start with one declaration and inspect a worker revision, competing probes and fallback in four offline solves. |
| [Learning from a trial](docs/2026-12-26-experiments.md) | Inspect a guided Flash planning failure and two scripted solves that retained and revised a strategy. |
| [Scheduling cost](docs/2026-12-26-agenda.md#matched-scheduling-cost) | Compare time to proof and replay the matched offline decisions. |
| [Agent-chosen teams](docs/2026-12-26-agenda.md) | Follow the first authored decision, dependency reports, backjump and cancellation in offline replay. |
| [Adaptive allocation](docs/2026-12-26-adaptive.md) | See which workers received grants, how Lain can revise the team and how the audit measures overlap. |
| [DeepSWE on Meshnet](https://100.83.165.122:8451/#deepswe) | [Review the SCC audit and scheduler checks](docs/2026-12-27-scc-pair.md) or [the earlier stopped attempt](docs/2026-12-26-pilot.md#scc-interrupted-by-request). |
| [Named portfolios](docs/2026-12-26-assembly.md) | Replay a strategy revision, winning patch and independent grade on a synthetic repository |
| [Worker-first opening](docs/2026-12-26-foreground.md) | Trace a concurrent strategy revision and compare proof and release times |
| [DeepSWE pilot](docs/2026-12-25-deepswe.md) | Review ten proposed pairs, nine GX10 builds, [verifier results](docs/2026-12-25-deepswe.md#native-verifier-controls), [parallel workspaces](docs/2026-12-25-deepswe.md#parallel-workspace-controls), [inference budgets](docs/2026-12-25-deepswe.md#shared-inference-budget), [combined offline checks](docs/2026-12-25-combined.md), [worker delegation](docs/2026-12-25-dialogue.md) and [feedback timing](docs/2026-12-25-latency.md) |
| [Attempt lifecycle](docs/2026-12-25-ownership.md) | Compare tool cleanup and model reservations across four interrupted or exhausted searches |
| [Recovery after interruption](docs/2026-12-25-recovery.md) | Follow the replacement session as it regains capacity and verifies a repair |
| [Supervised model connections](docs/2026-12-25-supervision.md) | Check what happens when DDB and Autolith exit with outstanding model requests |
| [Large tool results](docs/2026-12-25-streams.md) | Follow an agent reading retained bytes without rerunning the command |
| [Native log retrieval](docs/2026-12-25-native-output.md) | Compare the bytes DDB and Autolith can recover and the cost of a scripted read |
| [Reading a hidden result](docs/2026-12-25-retained.md) | Compare identical patches under equal inference ceilings and inspect the startup timeline |
| [Reusing the Lain interpreter](docs/2026-12-25-warm.md) | Compare startup, task isolation and full grading time on two scripted inputs |
| [DeepSWE pilot](docs/2026-12-26-pilot.md) | Check the shared task boundary and frozen candidate limits for the GX10 comparison |
| [Offline tools](docs/2026-12-25-toolchains.md) | Compare nine workspace layouts in each arm and check the shared input for ten tasks |
| [Checked promotion](docs/2026-12-25-promotion.md) | Trace Lain candidate screening, resource transfer and a known positive grade |
| [Reusing pristine workspaces](docs/2026-12-25-forks.md) | Compare setup time and verify the original grader on a clean submission |
| [Disk-backed workspaces](docs/2026-12-25-volume.md) | Check private disk limits, repository integrity and both synthetic grades |
| [Concurrent review](docs/2026-12-25-concurrent.md) | Compare serial review, overlapping calls, an idle slot and late retirement |
| [Live ranking and withdrawal](docs/2026-12-25-transfer.md) | Trace a failed proposal and inspect the offline recovery of two solver prompts |
| [Workspace storage](docs/2026-12-25-storage.md) | Check the Lain grants, RAM cost, cleanup and remaining disk limit |
| [Supervised client delivery](docs/2026-12-25-delivery.md) | Compare the two scripted task clocks and verify patch transfer, removal and grading |
| [Time to the first allocation](docs/2026-12-25-opening.md) | Compare cold and reused interpreters through the first architect grant |
| [Task recovery and timing](docs/2026-12-25-lifetime.md) | Check forced solver exits, physical retirement, separate grading and the first worker grant |
| [Shared task adapter](docs/2026-12-25-adapter.md) | Compare scripted DDB and Autolith submissions, cold startup and independent synthetic grading |
| [Live Flash protocol check](docs/2026-12-25-provider.md) | Inspect a failed DDB ranking turn and verified provider charges for both clients |
| [Selecting evidence from long histories](docs/2026-12-25-history.md) | Inspect recovery of the third observation after a withdrawal at 512 visible rows |
| [Learning from tool failures](docs/2026-12-25-outcomes.md) | Follow a missed diagnostic through a Lain ranking change and independent grading |
| [Revising a context policy](docs/2026-12-25-feedback.md) | Inspect a rollback and compare time to accept peer evidence with time to verification |

## Runtime boundary

[soul-refined.lain](soul-refined.lain) imports the existing [model](model-refined.lain), creates a lexical child and connects completed responses to [source compilation](lib/compiler.lain). Independent [environment seeds](environments/) supply context; [experiment networks](experiments/) choose stages and bounded repairs. Host adapters provide external IO, source admission and observations. They do not supply a second agent phase controller.

Generated code remains inspectable. Saved Lain source can reconstruct selected definitions in a new process; this creates fresh runtime identities and is not resumption of the old graph or TTMS state. The kernel and deployed service are outside normal harness experiment changes.

## Verification and maintenance

Use the relevant dated report for its runner, runtime pin, model settings, controls and acceptance criteria. Focused module commands include `tools/test_module.sh session-api` and `tools/test_module.sh runtime-composition`; these are reproduction entry points, not claims that checks ran today. Real-model experiments must observe local resource admission and provider availability.

After each experiment or architecture change, update the status, plan and issues pages together with its dated report. Keep large databases, raw prompts/responses and logs local; publish compact reports and provenance only. The [documentation maintenance instructions](AGENTS.md) define the evidence fields and update triggers. A separate [small Lain scheduler](tools/scheduler/README.md) now monitors the authorized pilot and submits completion events to Codex; its receipts distinguish notification from completed review.

The [previous root README](docs/historical-root-readme-2026-11-14.md) preserves the early migration narrative and measurements without presenting them as today's status.

Current scheduler: [Lain ingress and isolated observers](tools/scheduler/reactive_scheduler/README.md), with explicit admission connections, file event logs, a single queue writer and disposable/renewable workers. See the deployment receipt before inferring current service health.

Historical revision-stamped Lain snapshots are in [process/](process/README.md).
