# Lain Observatory

The [live private site](https://100.83.165.122:8451/#deepswe) now follows [one fresh SCC pair](../../../docs/2026-12-27-scc-pair.md). The earlier stopped recording remains in the private archive.

[Host verification](../../../docs/2026-12-27-autolith-host.md) covers the earlier interrupted snapshot and both form factors.

The [responsive policy](deepswe/responsive_initial.lain) describes the optional planner review in a worker's grant. [Message checks](../../../docs/2026-12-27-worker-review.md) cover correction, yield and replacement.

[Paired observation and replay](../../../docs/2026-12-27-autolith-comparison.md) compares DDB and Autolith with the same clocks used by [the scorer](deepswe/pilot_metrics.py). The [caller](deepswe/invoke.py) reads its named Lain portfolio and reply budget from the frozen catalog.

The [DDB research goal](../../../docs/DDB-GOAL.md) uses the [ten DeepSWE pairs](deepswe/pairs.json) and [Autolith baseline](deepswe/pilot_metrics.py). The [SWE request timing audit](../../../docs/2026-12-27-request-timing.md) covers the earlier Heuristic results.

Use `(plan:time b "architect" :last-model-ms fallback)` for the latest planner request duration and `(plan:within-time estimate reserve-ms)` for an optional [budget condition](../../../docs/2026-12-27-participant-clock.md). A busy planner stays visible to the clock even when it cannot receive a grant.

The [planner feedback clocks](../../../docs/2026-12-27-feedback-clocks.md) in the DeepSWE goal graph and scorer follow a worker note or DDB refutation to the planner, then show any resulting policy revision and worker request. The [private scripted replay](/home/lain/reports/lain-deepswe-20261225/feedback-clocks/review.html) includes a correction, yield and concurrent review.

Select [the responsive assembly](portfolios/responsive.toml) with `--assembly responsive` on the existing DeepSWE client to allow direct work and optional planner consultation. The [private replay](/home/lain/reports/lain-deepswe-20261225/responsive-entry/review.html) shows an opening correction, a returned slot and a concurrent review. [Report and limits](../../../docs/2026-12-26-responsive-entry.md) cover the scripted controls and ten offline task pairs.

[Measurements on the initial board](../../../docs/2026-12-26-measured-opening.md) are available to the policy and counted planner via [SolveSession](solve_session.py). The five live openings all reached the reasoning limit. The report links their private context replays.

[Flash review decisions](../../../docs/2026-12-26-review-decision.md) compare timings from other repairs with a blind condition. The [private renderer](deepswe/render_review_decision.py) shows each arm and the earlier fixed plan. Select the planner input to inspect its evidence scope, then the reply to distinguish an explicit skip from a reasoning cutoff.

[Request withdrawal](../../../docs/2026-12-26-slot-release.md) has two scripted HTTP controls. The [private replay](deepswe/render_withdrawal.py) checks when the original stream settles and when the next grant can use its slot.

[Live Flash review comparison](../../../docs/2026-12-26-live-review.md) covers 15 sessions. [Render the local replay](deepswe/render_live_review.py) to switch among the three policies for the same repair, inspect the accepted Lain revision and follow proof through slot release.

[Concurrent review](/home/lain/reports/lain-deepswe-20261225/author-context/overlap.html) compares starting an alternative search while a review is pending with waiting for the same answer. The [replay helper](deepswe/overlap_review.py) takes the original compact case 3 folder, the control folder and `--replay OUTPUT.html` to recheck the receipts without inference.

[Planner review](../../../docs/2026-12-26-author-context.md) compares optional manuals across five pairs. The [audit](deepswe/audit_author_context.py) checks author feedback and actual grants. Run [render_author_context.py](deepswe/render_author_context.py) with the completed run folder and an output HTML path to regenerate the private view. The [paired replay](/home/lain/reports/lain-deepswe-20261225/author-context/review.html#event-27) shows the accepted program and the matching fallback.

[Final-grant review](../../../docs/2026-12-26-review-at-zero.md) shows a backjump, a choice to keep or withdraw workers and two verified repairs. To inspect the existing controls, run [last_grant.py](deepswe/last_grant.py) with the session folder and `--replay OUTPUT.html`. The [private replay](/home/lain/reports/lain-deepswe-20261225/review-at-zero/review.html) includes both Lain plans.

[Competing Flash workers](../../../docs/2026-12-26-arrival-review.md) use [a Lain offer transformation](deepswe/arrival.lain) and the [existing clock port](effect_port.py). The [audit](deepswe/audit_arrival.py) counts overlapping and retired calls. The [private replay](/home/lain/reports/lain-deepswe-20261225/arrival-review/competition.html) shows grants, failed checks, simultaneous workers and which proposals actually reached verification.

The [selective review replay](/home/lain/reports/lain-deepswe-20261225/selective-review/review.html) compares early review with waiting for a deadline. Select the scripted planner to read its policy and follow the receiving context back to the failed check. The [report](../../../docs/2026-12-26-selective-review.md) separates timer accuracy from time to proof.

[Refutation replay](../../../docs/2026-12-26-refutation-feedback.md) links a real receiving context to the earlier backjump. Select **Normalize a label · Schedule first** in the [private replay](/home/lain/reports/lain-deepswe-20261225/refutation-feedback/flash-replay.html) and follow **Peer refutation delivered**. The [scripted examples](/home/lain/reports/lain-deepswe-20261225/refutation-feedback/scoped.html) cover the updated messages.

The [policy recovery report](../../../docs/2026-12-26-policy-recovery.md) links three scripted controls. [plan:rescue](route.lain) uses the existing [entry mechanism](restart.lain). Run [policy_rescue.py](deepswe/policy_rescue.py) with an existing control directory and `--replay OUTPUT.html` to audit and render it locally. [replay_rescue.clj](deepswe/replay_rescue.clj) independently evaluates the decisions and lease history.

See [generation feedback](../../../docs/2026-12-26-generation-feedback.md) for per-worker token counts and the one-grant response to a cutoff. The local [journal replay](deepswe/journal_replay.py) accepts `--generation` for scripted receipts and `--cut-feedback` for fully audited live pairs. Only measured counts enter the public failure row. Reply text stays private.

See [command continuations](../../../docs/2026-12-26-command-continuations.md) for live choices and timing. Run `deepswe/audit_command.py` with `--interrupted` on the saved Flash directory to reconcile the partial comparison. The `--stopped-commands` option in `deepswe/journal_replay.py` includes the unfinished order without assigning a grade.

[Live worker decisions](../../../docs/2026-12-26-worker-choices.md) compare two scheduling orders with [one local Flash worker](deepswe/worker_control.py). The [read-only auditor](deepswe/audit_worker.py) checks the private traces. Add `--workers` and the completed trial directory to [the journal replay](deepswe/journal_replay.py) to view delivery, backjumps and the wait for verification.

[Queued submission check](../../../docs/2026-12-26-verification-priority.md) documents [the opt-in runner](portfolio_runner.lain), [eleven receipt sequences](deepswe/check_priority.clj) and [the scripted checkout comparison](deepswe/priority_control.py).

[Reactive plans](../../../docs/2026-12-26-reactive-plans.md) use [Lain handoffs](delegation.lain) to respond to new evidence during a review. The [private replay](/home/lain/reports/lain-deepswe-20261225/reactive-plans/handoff.html) traces one verified repair and the interrupted comparison. [Audit](deepswe/audit_reactive.py) the historical receipts with `--interrupted`. The [regression check](deepswe/check_handoff.clj) evaluates the corrected plan against the failed decision.

[Planner questions](../../../docs/2026-12-26-planner-questions.md) adds a bounded [Lain consultation](delegation.lain) and a [private replay](/home/lain/reports/lain-deepswe-20261225/consultations/questions.html) of five Flash pairs. Follow the evidence from the reporter to a planner signal, then inspect candidate grants, rejection, backjump and proof. The [read-only audit](deepswe/audit_questions.py) checks the prompt, grants and committed patch. The [alternative plans](deepswe/question_alternatives.lain) are replay examples only.

[Generation limits](../../../docs/2026-12-26-turn-limits.md) adds an optional [Lain transformation](history.lain) to each credited role. [Audit](deepswe/audit_caps.py) the five local pairs or use [the replay exporter](deepswe/journal_replay.py) with `--caps` to include their allocation, slot use and outcomes. The [private replay](/home/lain/reports/lain-deepswe-20261225/turn-caps/limits.html) includes the five pairs and 24 earlier entries.

[Bounded review](../../../docs/2026-12-26-planner-review.md) adds `plan:consult-once` to the [delegated plan vocabulary](delegation.lain). The author chooses the trigger and time budget. [audit_review.py](deepswe/audit_review.py) accepts `--interrupted` for the stopped diagnostic. [journal_replay.py](deepswe/journal_replay.py) accepts `--planner` pointing at its Flash directory. The private replay distinguishes the internal check from actual provider settlement.

[Partial feedback](../../../docs/2026-12-26-partial-progress.md) uses the [normal journal replay](deepswe/journal_replay.py) with `--partial` pointing to a completed local test directory. Select an early or full reviewer to inspect the delivered evidence. A time difference is shown only when both answers verified.

[Parallel handoffs](../../../docs/2026-12-26-citations.md) combine peer citations with reader-specific Lain preferences. The [replay exporter](deepswe/journal_replay.py) accepts `--citations` with the directory of a completed, [audited](deepswe/audit_citations.py) five-pair run. Select a reader in the graph to see the observations in its actual prompt.

[Finding earlier observations](../../../docs/2026-12-26-journal-index.md) shows how to combine [catalog, recall and preference](delegation.lain) with an existing plan. The [private replay exporter](deepswe/journal_replay.py) follows a dispatch through a read and its first delivery without embedding raw messages.

[Recursive journals and timed handoffs](../../../docs/2026-12-26-delegation.md) uses the [delegated portfolio](portfolios/delegated.toml) and the existing OpenSession endpoint. Use [History](journal_tree.py) locally to follow worker delegation and reopen a recorded turn. Keep the memory files and prompts out of public projections.

Use the [open Blazux protocol](../../../docs/2026-12-26-open-blazux.md) for the fresh comparison. Pass `--output 32768` to both `deepswe/pilot.py` and `deepswe/pilot_metrics.py`. The viewer reads the frozen cap.

To check a completed three-issue archive, run `python3 -B swe/compare_archive.py /path/to/graph-run` from this directory. The [paired timing report](../../../docs/2026-12-26-paired-clocks.md) explains the independent grade and repository checks.

In the [response feedback replay](../../../docs/2026-12-26-response-feedback.md), select **Change worker** and event 14. Follow **Category on board** to the next decision. Compare with **Repair the response** to see a private correction reach the original worker.

The [layout example](../../../docs/2026-12-26-expansion.md) forks a search, compares two orderings and uses the selected network to dispatch work. In the [offline replay](/home/lain/reports/lain-deepswe-20261225/expansion/replay.html#event-9), events 3, 6 and 9 show the author brief, retained source and grant. The brief is advisory. Use **Previous source change** to find the earlier rule.

In the [worker signal replay](../../../docs/2026-12-26-action-signals.md) select **Signal and note** and follow **Tool start**, **Visible to decision** or **Peer note**. A proposal and signal evaluated at the same decision share one link. In the recovery case event 40 shows the failed peer check while Left's command is still pending. Follow **Tool start** on Left's later output to find the original command.

The [opening replay](../../../docs/2026-12-26-mixed-opening.md) shows commands and an optional Lain plan from one reply. Select **Commands and plan** and follow **Policy decision**. Follow **Reply still pending** from a result to the outstanding request or **Tool still pending** from a request to its overlapping tool. This works with the private replay and redacted feed. The controlled replay alone includes audited source.

Open [the recorded SCC timeline](../../../docs/2026-12-26-startup.md) to inspect **Resuming Lain**. Select a row to jump to the first visible event after the longest return of that kind. The [offline exporter](deepswe/pilot_replay.py) accepts a pilot directory and an unused output HTML path. It reads completed or interrupted arms and verifies recorded model reservations. Add `#timing` to open the saved timeline.

The [private instruction replay](../../../docs/2026-12-26-assignments.md) opens on a result. Follow **Author instructions** to the chosen team and **Included for** to the worker request. An addressed worker can be cancelled before delivery. The text stays private.

The [ordered selection comparison](../../../docs/2026-12-26-ordered-selection.md) replays the same Docker assignments before and after the [Lain effect change](effects.lain). Select **Timeline** and the **Reply to first tool** bar to see the receipt count and processing time. Follow **Author reply** back to the planner. The [paired controls](deepswe/check_selection.clj) isolate dispatch from model and shell time.

In the [physical workspace replay](../../../docs/2026-12-26-tool-release.md), open **Timeline** and select an amber cleanup bar. Follow **Discarded result** or **Release confirmed**. Withdrawing a receipt ends the solver's interest. The workspace holds capacity until the owner confirms release. The [audit](deepswe/audit_process.py) checks clock samples, leases, private delivery, cgroups and cleanup.

The [author](deepswe/open_prompt.txt) can issue private commands or define a strategy. In the [four-command replay](../../../docs/2026-12-26-direct-work.md) select **Direct work**, then **Tool start** to follow each result or withdrawal. The [initial policy](deepswe/open_initial.lain) and [application](deepswe/open.lain) control dispatch. Pending tools and model requests are counted separately.

Workers can attach a note to a signal for selected teammates. The [Lain runner](portfolio_runner.lain) asks the application for authorized peers. In the [delivery replay](../../../docs/2026-12-26-peer-notes.md), select **Note from Right** and follow a recipient link to see which context included it. The graph omits the text.

Select the first grant in the [opening replay](../../../docs/2026-12-26-turn-setup.md) to compare private context setup, evaluator readiness and time blocked. The [meter](meter_limits.lain) can request overlap with `:prepare-turns true` in its counted opening record. The default opens the context synchronously. Both preserve the author's choice of team and strategy.

New DeepSWE assignments use the [open Lain portfolio](portfolios/open.toml) by default. The author chooses the initial team. A [private replay and binding audit](../../../docs/2026-12-26-endpoint.md) show one or four initial workers, a revision, signal delivery and recovery. The live feed exposes only event references for signals.

The [meter](meter_limits.lain) can request early reconstruction of a stateful continuation while a worker is pending. In the [timing replay](../../../docs/2026-12-26-prefetch.md), select **Reconstruction started** on a replacement decision to inspect the previous grant. The preparation interval can overlap worker time. Only the remaining wait contributes to that order.

Use `(plan:evolve-goals tasks seed view revise rank)` when the work itself might change. For each new event, `revise(tasks,met,row,b)` returns either `(data:record :reported ids)` or `(data:record :tasks replacement)`. A replacement keeps only reports on unchanged tasks with supported prerequisites. See the [complete author](deepswe/evolving_control.py) and [graph comparison](../../../docs/2026-12-26-evolving.md). A simple plan can omit the graph entirely.

The [open author](deepswe/open_prompt.txt) chooses the approach and worker count. DDB, revision and extra workers are optional. A plan that requests resampling can reuse its callback with fresh inputs. In [the private replay](../../../docs/2026-12-26-wake-cost.md), select a later grant and follow **Callback connected** to inspect setup cost. **Previous strategy change** leads to the separate decision that changed the retained source.

Use `(plan:brief describe plan)` to send the result of `describe(rows,b)` to workers granted on that decision. The data appears under `experiment.brief` and expires with the grant. For example, `(plan:brief (network [rows b] (data:record :turn (data:get b :turn))) plan)` adds the decision number. The general `plan:map-offers` accepts a network over rows, board and offer. See [field limits, costs and a private replay](../../../docs/2026-12-26-brief.md).

Start with the objective, evidence and available budget. A single worker is a complete plan. An author can also form teams, revise a goal graph, compare hypotheses or write new Lain. The [direct plan](deepswe/goal_tree_control.py) and the [DDB example](fixtures/reader-search.lain) use the same solve interface. See the [timing and replay](../../../docs/2026-12-26-author-source.md).

Send just the plan source to the open author port. The installed library is supplied separately and can refer to the author's later `plan` definition. The source limit is 32,768 UTF-16 code units within the response budget. Use `let-cell` for private bindings in a shared scope. A library digest on a declaration records the file boundary for replay. Replaying a saved run requires the matching sources.

Use `(plan:track-goals tasks seed view revise rank)` to remember the reports a plan has seen. The view selects events in their original order. For each new event, `revise(supportedIDs,row,b)` returns a new set of claims. Only supported reports reach the next event. The [worked example](../../../docs/2026-12-26-tracked-goals.md) follows one rejected candidate through a backjump and fresh confirmation. The simpler `plan:goals` still takes a whole report set per decision.

The open profile gives the plan and its workers a snapshot of the solve budget. Read `(data:get b :clock)` for elapsed and remaining milliseconds. Use `(plan:time b name :model-ms fallback)` or `:tool-ms` for pending work, and `:last-model-ms` or `:last-tool-ms` for the latest settled request. A [fixed team or a time-aware plan](../../../docs/2026-12-26-time-view.md) can use the same endpoint. Select **Decision budget** in the graph to see the last sample.

Use `plan:select` to rank new work while keeping active peers. Use `(plan:focus rank)` to name the whole desired worker team each time. Omitted model requests drain before their slots become available. Tools continue. The [one-slot and two-slot examples](../../../docs/2026-12-26-focus.md) show how a release can trigger a new decision.

Use `(plan:after ms plan)` for a one-time check while a tool or model request is outstanding. The ordinary continuation can keep its team, invite a peer or change course. A newer accepted order replaces the clock. [Tool examples](../../../docs/2026-12-26-tool-clock.md) include changing a deadline while the only worker is busy. [Model examples](../../../docs/2026-12-26-author-timer.md) include a delayed reply, an early reply and selective recovery.

In the [evaluator replay](../../../docs/2026-12-26-renewal.md), select the eighth grant and follow **Next startup**. The [Lain meter](meter_limits.lain) can reserve a fresh evaluator without consuming a model turn. Startup wait and library preparation can overlap.

Use `(goals:refine tasks id children)` to insert child tasks before an existing owner. The owner keeps its worker and waits for the children. The original task vector stays available. [See the combined replay](../../../docs/2026-12-26-goal-refinement.md), the [scripted worker revision](deepswe/refinement_control.py) and the [isolated reconstruction](deepswe/check_refinement.clj).

The [timing comparison](../../../docs/2026-12-26-goal-batches.md) follows the same goal graph under the ordered and batched resolvers. The [differential test](deepswe/check_goal_batches.clj) compares open tasks and reported IDs across all subsets of a graph with two independent branches that meet at a final task.

For [optional subgoals](../../../docs/2026-12-26-goal-trees.md), use `(define plan (plan:goals tasks reports rank))`. The author decides what counts as a report and which eligible workers to invite. A direct team can skip the graph. The [local example](deepswe/goal_tree_control.py) shows task descriptions, worker signals and a join. Use `--audit --replay replay.html` with its existing recording to inspect the graph offline.

In the [open profile](deepswe/open.lain), a worker can send `inspect+revise` or `share+revise` with both `command` and `source`. Use these actions only when the command can run independently of policy acceptance. A malformed envelope starts neither action. A valid command can run even if the new allocation is rejected. See the [paired controls and local replay](../../../docs/2026-12-26-alongside.md).

An author can [remember selected events](../../../docs/2026-12-26-scan.md) with `(define plan (plan:scan seed update rank))`. The update network takes the previous state, fresh rows and the board. The ranking network takes the state and current board and returns ordered, distinct names. State may be a network. Use `plan:scan-by view seed update rank` to select an ordered subsequence with the original IDs. See the [two scripted policies](deepswe/scan_control.py) and the [cursor and handoff tests](deepswe/check_scan.clj).

For a team that changes with evidence, use `(define plan (plan:select rank))`. The author supplies a network `rank(rows, board)` returning ordered, distinct names. Entry starts with no rows. Later calls see a rolling window and a fresh board. See [a policy with local bindings](fixtures/width.lain) and the [scripted comparison](../../../docs/2026-12-26-select.md).

The [open profile](portfolios/open.toml) asks for a plan and gives the author control over team size, dispatch and strategy changes. For a minimal direct plan, supply `(define plan (plan:team (data:vector "left")))`. For an example that tries and retains new rules, see the [private replay guide](../../../docs/2026-12-26-rule-view.md). [check_rules.clj](check_rules.clj) accepts the installed open JSON, `forward` or `reverse`, and an optional output HTML path. Verify the export with `node check_rules.cjs PATH_TO_HTML`. The file contains scripted Lain source.

To keep an executable rule when the same conditions return, compose [`study:remember` and `study:follow`](study.lain). The [example author](fixtures/meeting_rules.lain) keeps two independent ordering networks and binds them to the live roster. See the [paired comparison and key requirements](../../../docs/2026-12-26-rule-reuse.md).

Use `plan:team` for either a literal vector or names computed by another network. See the [computed team](fixtures/desks.lain) and the [specialist handoff](fixtures/meeting_handoff.lain) for two uses of the same search. [Checks and timings](../../../docs/2026-12-26-late-binding.md) cover occupied slots and resumed decisions.

An author can enable finite search inside an isolated plan with `(define strategy:search true)`. The [study combinators](study.lain) accept a recovery policy, a problem in a child Situation and an ordering of its domains. The [meeting example](fixtures/meeting.lain) revises the ordering and [offers feasible pairs to workers](fixtures/desks.lain). See [offline checks and limits](../../../docs/2026-12-26-study.md).

The [open profile](portfolios/open.toml) gives workers a shared interface and leaves the search strategy to their Lain programs. See the [routing combinators](route.lain), [seven scripted examples](deepswe/open_control.py) and [verification report](../../../docs/2026-12-26-open.md).

The [optional restart profile](portfolios/restart.toml) exposes [Lain continuation checkpoints](restart.lain) to the same solve endpoint. The [comparison](../../../docs/2026-12-26-restart.md) covers the cost of retaining or releasing an exhausted route, with [isolated checks](deepswe/check_restart.clj) for resource changes and retained rules.

[Agent-authored task graphs](../../../docs/2026-12-26-agenda.md) use the [agenda manifest](portfolios/agenda.toml) with the normal portfolio endpoint. The planner is the only initial grant. [Task composition](agenda.lain) and the [author prompt](deepswe/agenda_prompt.txt) let agents choose their own worker count and revise dependencies. The previous SCC arm is stopped.

[Adaptive allocation](../../../docs/2026-12-26-adaptive.md) passes all workers to a [replaceable Lain rule](deepswe/adaptive_initial.lain) through the [adaptive manifest](portfolios/adaptive.toml). Use the same offline catalog with assembly set to adaptive. The stopped SCC attempt used foreground. [Read-only metrics](deepswe/pilot_metrics.py) separate solver concurrency from the provider meter.

[Replay SCC on Meshnet](https://100.83.165.122:8451/#deepswe). The [read-only observer](deepswe/observe_pilot.py) adds anonymous event links to the existing export. [Replay controls and measurement limits](../../../docs/2026-12-26-pilot.md#what-the-site-shows) describe live and historical views.

[Installed Lain portfolios](../../../docs/2026-12-26-assembly.md) use local manifests. For the worker-first contract, pass `assembly="foreground"` to the [pilot](deepswe/pilot.py). The CLI prints offline settings only. Use `--legacy-dialogue` for the older unnamed contract. Each recorded configuration also pins its runner.

[Worker-first controls](../../../docs/2026-12-26-foreground.md) combine an [effect prefix](foreground.lain) with [optional strategy advice](foreground_policy.lain). [OpenSession checks](deepswe/check_opening.clj) feed the real ports. [Offline replay](deepswe/foreground_replay.clj) rechecks every grant ledger.

[DeepSWE pilot](../../../docs/2026-12-26-pilot.md) uses [one timed entry point](deepswe/pilot.py) for either client. Running the module prints the input snapshot. The [offline inspection](deepswe/test_pilot.py) stops before starting a solver.

[Offline tools](../../../docs/2026-12-25-toolchains.md) checks both workspace layouts. [capability:brief](capabilities.lain) intersects observed command names. [Task profiles](deepswe/tool_facts.py) bind that result to the original and solver images. [Replay the controls](deepswe/tool_replay.clj) or [verify the input bindings](deepswe/test_tool_facts.py) without starting clients.

[Checked promotion](../../../docs/2026-12-25-promotion.md) uses [workspace:first-checked](workspace_checks.lain) to screen immutable candidates and [temporary grants](workspace_probe.py) to adjust a check’s resources. [Inspect the receipt audit](deepswe/audit_promotion.py) or [exercise the continuation offline](deepswe/check_screening.py).

[Pristine workspace control](../../../docs/2026-12-25-forks.md) uses [Lain admission](scratch.lain) to select independent copies of a verified source. [Audit the timings and grading receipts](deepswe/audit_forks.py) and [export the redacted replay](deepswe/forks_replay.clj).

[Bounded disk controls](../../../docs/2026-12-25-volume.md) use the existing [Lain storage grants](scratch.lain) and the [volume boundary](volumes.py). [Audit the saved deliveries](deepswe/audit_volume.py) and [check image bindings](deepswe/audit_layers.py) without starting agents.

[Concurrent review](../../../docs/2026-12-25-concurrent.md) uses [turn policy](turn.lain) and [portfolio:with-reviews](front.lain) to request an optional grant under the existing budget. [Inspect recorded controls](deepswe/audit_concurrent.py), [replay four ledgers](deepswe/concurrent_replay.clj) and [check the standalone page](deepswe/concurrent_replay.cjs).

[Live ranking and withdrawal](../../../docs/2026-12-25-transfer.md) links the [live failure](/home/lain/reports/lain-deepswe-20261225/transfer/replay.html#event-8) and the [offline delivery recovery](/home/lain/reports/lain-deepswe-20261225/transfer/repaired/replay/0e9f2f4f-9e61-4a3b-a658-45a3154aabd7/replay.html#event-12). Both replays are private.

[Temporary storage controls](../../../docs/2026-12-25-storage.md) measure writable mount ceilings and RAM costs. The [private replay](/home/lain/reports/lain-deepswe-20261225/storage/replay.html#event-8) shows the Lain policy and capacity returned on removal.

[Supervised client delivery](../../../docs/2026-12-25-delivery.md) checks DDB and native ACP against the same binary fixture. The [private replay](/home/lain/reports/lain-deepswe-20261225/delivery/replay.html#event-10) covers policy changes, context, grants, both clients and time through grading.

[First allocation timing](../../../docs/2026-12-25-opening.md) measures a recorded OpenSession prefix up to the architect grant with no inference. Compare the cold and reused intervals in the [private replay](/home/lain/reports/lain-deepswe-20261225/opening/replay.html#event-6).

[Single-task supervision](../../../docs/2026-12-25-lifetime.md) covers the collector, mounted client and independent verifier. The [cold startup timing](../../../docs/2026-12-25-lifetime.md#cold-startup-timing) distinguishes the architect grant from the first worker grant in the earlier [private replay](/home/lain/reports/lain-deepswe-20261225/adapter/replay.html#event-10).

The [task adapter report](../../../docs/2026-12-25-adapter.md) compares scripted DDB and Autolith deliveries. In the [private replay](/home/lain/reports/lain-deepswe-20261225/adapter/replay.html#event-10), inspect the allocation at event 10, the evidence at [event 18](/home/lain/reports/lain-deepswe-20261225/adapter/replay.html#event-18) and the committed patch handoff at [event 32](/home/lain/reports/lain-deepswe-20261225/adapter/replay.html#event-32). The independent synthetic grade is separate from the handoff proof.

In the [live diagnostic replay](/home/lain/reports/lain-deepswe-20261225/provider/local/ddb/replay/fca59b37-d14d-4584-a57c-f5fab3b7bcf4/replay.html#event-8), compare the request at event 4, rejection at event 8 and unchanged rule at event 9. The [audit](deepswe/audit_provider.py) reads private transcripts locally. See the [outcome and limitations](../../../docs/2026-12-25-provider.md) before interpreting the times.

In the [long-history replay](/home/lain/reports/lain-deepswe-20261225/history/replay.html#event-518), use the slider to jump across the session and the scrolling timeline for individual events. Follow E512 back to its support, then inspect E3 after withdrawal. The [report](../../../docs/2026-12-25-history.md) and [browser checks](flash/history_replay.cjs) cover the full 522-event trace.

Open the [missed diagnostic](/home/lain/reports/lain-deepswe-20261225/outcomes/replay.html#event-25), advance to event 28 for the proposed ranking and event 42 for its use on a fresh failure. The [report](../../../docs/2026-12-25-outcomes.md) explains the scripted workers and independent grade.

The [release review replay](/home/lain/reports/lain-deepswe-20261225/feedback/review-dkkj4fey/adaptive/replay/990ccd35-2a96-44cb-aece-12c5f5d14877/replay.html#event-22) shows the earlier ranking recovering a refutation while preserving the signature. Select the retained version to return to its adoption trial. The [feedback report](../../../docs/2026-12-25-feedback.md) explains the grants, decisions and timings.

The [startup replay](/home/lain/reports/lain-deepswe-20261225/warm/view/replay.html#event-9) shows cold and warm DDB timing at the first author request. Compare both inputs and follow the private page at event 29. The [report](../../../docs/2026-12-25-warm.md) covers isolation, separate grading and the subsequent concurrent routing check.

The [hidden result replay](/home/lain/reports/lain-deepswe-20261225/retained/view/replay.html#event-29) shows DDB reading from temporary storage. Select **Autolith · Hidden bytes** at event 7 to compare the same byte range. [Measurements and limitations](../../../docs/2026-12-25-retained.md) cover the shared storage budget, audience and startup time.

The [log comparison](/home/lain/reports/lain-deepswe-20261225/native-output/view/replay.html#event-7) opens on Autolith's 512-byte read. Select **DDB · Long output** and event 29 for the same range. Compare the bytes retained, preview and next prompt. [Scope and measurements](../../../docs/2026-12-25-native-output.md) cover five scripted histories.

In the [tool output replay](/home/lain/reports/lain-deepswe-20261225/streams/view/replay.html#event-29), event 29 links the private page E3 to the shared result E1. Step to the next prompt to see both references included. Select **Short output** to compare the same policy with no page read. [Results and limits](../../../docs/2026-12-25-streams.md)

The [shared inference replay](/home/lain/reports/lain-deepswe-20261225/supervised/view/replay.html#event-7) shows two solver exits. Compare events 7 and 8 for the first release, then 12 and 13 for the second. Select **Replacement DDB** to inspect the shared slot decision. [Details and limits](../../../docs/2026-12-25-supervision.md)

In the [recovery replay](/home/lain/reports/lain-deepswe-20261225/recovery/view/replay.html#event-6), compare events 6 and 9 of **New session**. W5 waits until the previous session's provider request settles. At events 11 and 12 the verified branch stops the peer and its final reply retires the grant. [Recovery report](../../../docs/2026-12-25-recovery.md)

In the [stopped attempts replay](/home/lain/reports/lain-deepswe-20261225/ownership/view/replay.html), compare **Lost stream** with **Deadline**. Both finish with zero tool grants. Only the lost stream retains model tokens. The [report](../../../docs/2026-12-25-ownership.md) reconciles the clocks and receipts.

The [feedback timing study](../../../docs/2026-12-25-latency.md) replays the same worker returns through two versions of the Lain listener and allocation queries. It separates session time, grant processing and full scripted delivery.

In the [dialogue replay](/home/lain/reports/lain-deepswe-20261225/interaction/view/replay.html#event-27) a worker changes the Lain policy. Switch to **Private first** and go to event 24. E1 was available but restricted. The scout received E2 alone. Event 27 shows both observations reaching the peer. Select an evidence ID to return to its origin. [Audit and limits](../../../docs/2026-12-25-dialogue.md).

The [combined offline replay](/home/lain/reports/lain-deepswe-20261225/combined/view/replay.html#event-10) opens on the scripted Lain revision. At event 20 the repair keeps two model reservations. At event 24 the peer's duplicate skips another check. Event 40 shows three proof premises and the held balance. The late reply retires at 41. Switch runs to swap branches. [Audit and limits](../../../docs/2026-12-25-combined.md).

In the [metered replay](/home/lain/reports/lain-deepswe-20261225/meter/view/replay.html#event-9), the third decision uses a balance that still includes a withdrawing peer's reservation. The budget panel gives the last sample taken before issuing grants. Step to events 11 and 12 to separate proof from physical release. The [Lain allowance rule](allowance.lain) and [six isolated samples](../../../docs/2026-12-25-deepswe.md#allocating-against-a-pending-request) explain why the same policy can grant two calls, one or none.

The [parallel workspace replay](/home/lain/reports/lain-deepswe-20261225/branches/view/replay.html#event-14) shows three concurrent tools. Follow the rejected commit at event 17 and the transfer of resources at event 27. Switch between Original and Swapped to inspect the other winner. The [Lain policy](deepswe/race.lain) uses [workspace combinators](workspaces.lain). The [control report](../../../docs/2026-12-25-deepswe.md#parallel-workspace-controls) distinguishes handoff, independent grading and physical cancellation. This is a private scripted replay.

The [counted turn control](../../../docs/2026-12-25-context.md#isolated-view-revisions) compares two isolated Lain rankings. Set `OBS_VIEW_TRACE` to a private directory before opening a counted bridge to record sessions. Each subdirectory contains a redacted journal, a local `watch.html` feed and a final `replay.html`. The [scripted example](/home/lain/reports/lain-view-20261225/views-px_318ui/context-replay/f44eb808-af9e-41b4-813d-71d0ae4f3d1f/replay.html#event-20) shows the comparison that advanced the policy. Select a support link to visit its original observation.

[Grouping interchangeable workers](allocation.md#wait-for-progress-on-covered-goals) lets an author defer a decision when all ready groups have active workers. The [local replay](/home/lain/reports/lain-allocation-20261225/coverage/view/failure-first.html#event-206) shows two successful rules with separate sources, evidence and leases. See the [paired timing report](../../../docs/2026-12-25-allocation.md#waiting-when-active-workers-cover-every-ready-goal).

[Concurrent repair claims](allocation.md#track-concurrent-repairs) let one repair fail while a peer succeeds. Open the [failure-first](/home/lain/reports/lain-allocation-20261225/pending-initial/view/failure-first.html#event-159) and [pass-first](/home/lain/reports/lain-allocation-20261225/pending-initial/view/pass-first.html#event-139) examples. Follow **View evidence** to the outcome or open **Inside the isolated callback** to inspect [where the time went](../../../docs/2026-12-25-allocation.md#cost-of-processing-results).

[Learning from a verified repair](allocation.md#learn-from-a-repair-outcome) changes the next allocation. In the [scripted replay](/home/lain/reports/lain-allocation-20261225/outcomes-paired/view/transfer.html#event-177), use **View evidence** to see the earlier public check or the lease button to inspect the choice that produced it. The [paired controls](../../../docs/2026-12-25-allocation.md#using-a-verified-repair-on-a-second-goal) show what changes when the first repair succeeds.

An [open search session](../docs/execution.md#running-ddb-in-an-open-session) can run headlessly with live Lain ports. The Lain Editor can observe the same owner. The standalone Observatory reads the trace independently.

The optional [`:attach-session!` callback](../docs/execution.md#attaching-to-a-running-team) lets a trusted in-process observer register with the actual team session and release its view on exit. Normal execution starts without a view.

[Watch an interaction fail](/home/lain/reports/lain-observatory/arrival-2026-12-24/graph.html#event-46), [see which jobs survive](/home/lain/reports/lain-observatory/arrival-2026-12-24/graph.html#event-71) or [watch an independent check pass during repair](/home/lain/reports/lain-observatory/arrival-2026-12-24/graph.html#event-87). Run `./observatory/run.sh demo assembly` for the same scripted problem. The [test](test.clj) controls reply order to demonstrate overlap. The demo lets workers return freely.

[Competing authors](#racing-implementations) can try different implementations of one goal concurrently. [Inspect the three-way race](/home/lain/reports/lain-observatory/competition-2026-12-24/graph.html#event-62) in the private scripted replay.

The [SWE goal search pilot](swe/README.md) connects the isolated planner, continuation controller, offline repository agents and official SWE grader. It has a separate [live graph view](http://127.0.0.1:8743/#goal).

[Worker allocation](allocation.md) lets a Lain author revise the team and its remaining turns while calls are in flight. The [controlled replay](/home/lain/reports/lain-allocation-20261225/view/index.html#event-7) follows a stop request, delayed exit, reassignment and a decision to leave a slot idle.

[Allocation during verification](allocation.md#allocate-workers-on-an-open-goal-graph) connects an architect's Lain policy to the same OpenSession that checks candidate code. The [scripted graph and allocation replay](/home/lain/reports/lain-allocation-20261225/team/view/index.html) shows an initially idle slot, a misleading local pass and selective repair. Use the run selector to switch between the private graph and the redacted ledger.

[Remote completion receipts](allocation.md#remote-completions) keep a slot occupied if the client loses contact with the server. [Verification in an OpenSession](allocation.md#stop-on-a-verified-goal) can end allocation and retire speculative work without another model turn.

[Worker disconnects](allocation.md#continue-after-a-worker-disconnects) leave independent proof tickets open. The [local replay](/home/lain/reports/lain-allocation-20261225/loss/view/loss.html#event-19) shows a peer completing verification while a lost call still occupies a provider slot.

[Repair strategies](allocation.md#compare-repair-strategies-after-a-backjump) compare orders in authored child Situations. In the [local comparison](/home/lain/reports/lain-allocation-20261225/recovery-final/view/recovery.html#event-89), inspect the retained Lain source and use **Previous strategy** to see how a disconnect changed the choice. The [timings](../../../docs/2026-12-25-allocation.md#where-the-callback-time-went) separate policy evaluation from full solve time.

[Shared provider capacity](allocation.md#share-provider-capacity-across-solves) accounts for disconnected calls after a solve closes. The [scripted HTTP team](/home/lain/reports/lain-allocation-20261225/feedback/view/shared-team.html#event-17) starts at reduced capacity. A provider receipt releases the second slot and wakes the author. [Event 34](/home/lain/reports/lain-allocation-20261225/feedback/view/shared-team.html#event-34) consumes a queued reply without invoking the allocation callback.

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

## Live Lain views

Run `./observatory/run.sh serve-views /path/to/view.edn` to serve the snapshot
published by `propagators.runtime.live-dashboard`. The process serves a read-only
dashboard and SSE for that file. Build the browser bundle first with `npm ci`
and `npm run build` in `lain-renderer/web/charts`. Set `LAIN_RENDERER_WEB_ROOT`
to the checkout's `web` directory if it is outside
`$HOME/projects/lain-renderer`. `OBS_PORT` selects the loopback port and
defaults to 8742. The API reference covers the publisher, trace binding,
layout, and example program. [Lain API reference](https://github.com/Semi-0/lain/blob/main/docs/reference/live-dashboard.md)

## Traces and views

A tracer projects one public event to a smaller event or no match. A view is a description interpreted by the [browser](web/app.js). [The layout](fixtures/layout.lain) names a composition of both. The [journal](trace.clj) records sequence numbers and matching view names. [Semantic capture](scene.clj) selects topology directly from a frozen compiler-2 observation. Vijual lays out the bounded upstream graph and the first available nested application. At most 48 nodes per scope are projected. The job-level graph is laid out by dependency stage.

- `trace:goals`, `trace:agents`, `trace:worlds`, `trace:continuations`, `trace:evidence`, `trace:recovery` and `trace:source` select a channel with a job ID or a broad scope such as `"run"`. `(trace:combine a b)` merges matches, `(trace:filter t key value)` tests a field and `(trace:project t keys)` retains selected fields. `(trace:record t)` wraps a recorded subscription. `(trace:apply t event)` returns a projection or `:none`. The durable journal retains the whole public event for computational replay.
- `view:graph`, `view:source`, `view:inspect` and `view:timeline` consume trace descriptors. `(view:beside a b)` and `(view:below a b)` arrange children. `(view:tabs views)` groups inspector views. `(view:link "selection" layout)` synchronizes the selected job and timeline position. Browser controls operate on projections and cannot submit work.

The [test suite](test.clj) exercises source isolation, supported failure, branch and scope behavior, concurrent calls, plan validation, bounded retries, a simulated live transport and deterministic replay. The [benchmark report](../../../docs/2026-12-24-observatory.md) documents the measured costs and remaining constraints.
