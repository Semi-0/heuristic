# DDB research goal

**Paused for review on December 28, 2026.** The [architecture checkpoint](2026-12-28-ddb-evidence.md#where-the-current-design-departs-from-the-goal) records which parts are working and which remain research questions. The user stopped the [SCC campaign](2026-12-28-scc-pair.md) before any redesign. This document describes the intended system.

**Derive the organization of the work from the open goal graph.** The goal graph represents the current understanding of the problem. It can start with one goal. Planners and workers can discover new subgoals, dependencies, alternatives and checks as they work. The organization should change when that understanding changes.

Build a generic, self-extensible, goal-directed dependency-directed backtracking (DDB) search system in Lain that beats historical Heuristic on the archived SWE-bench comparison and Autolith on DeepSWE in time to first verified solution while maintaining or improving resolution rate, generality, correctness and composability. Reuse existing Lain machinery. Make zero kernel changes.

1. Compose all search and orchestration decisions in Lain, including goal decomposition, dependencies, hypothesis generation, single-agent and multi-agent coordination, scheduling, priorities, resource allocation, verification, learning, backjumping and termination. The host supplies primitives and effect boundaries only, such as inference, shell execution, isolation, storage and observations. Changing strategy must require no host changes.
2. Explore competing hypotheses concurrently. Let agents create, revise, combine and abandon subgoals, discover alternative paths, share discoveries immediately, promote candidates from any branch and cancel unnecessary work once the goal is verified.
3. Let agents author new Lain networks, combinators and orchestration strategies during problem solving. Use the existing World and Situation APIs to fork situations, create isolated experimental worlds, test alternative strategies and agent organizations against observable objectives, retain successful strategies, discard unsuccessful experiments and recursively improve the orchestrator itself.
4. Use DDB, TTMS, propagators and continuations to track supporting assumptions, explain failures, learn from refuted hypotheses and selectively backjump while preserving independent successful work. Avoid repeated failed experiments and redundant computation.
5. Tighten feedback loops. Consume results as they arrive, keep agents informed of current goals, relevant context, evidence, failures and remaining resources, balance exploration and exploitation dynamically, and minimize avoidable planning, model calls and synchronization.
6. Build a small, composable language of reusable search strategies, agents, verifiers and orchestration policies. Demonstrate generality across multiple problem domains, with SWE-bench as one application.
7. Extend the existing tracer and Observatory website for live visualization and deterministic replay of evolving goal graphs, dependencies, agent-authored Lain code, parallel hypotheses, experimental worlds, evidence propagation, contradictions, DDB explanations and backjumps, strategy revisions, resource use and timing.
8. Verify all of the above, including successful agent-authored strategy experiments, concurrent progress without unnecessary waiting and selective recovery without repeating refuted work. Compare DDB with Autolith on the ten selected DeepSWE tasks. On tasks both solve, demonstrate lower total elapsed time through independent verification, while matching or improving Autolith’s resolution rate across all ten. Report the two-hour checkpoint and the full three-hour task budget, with separate times for submission, grading and cleanup. Keep prior Heuristic results as historical SWE-bench evidence only. Do not run Heuristic on DeepSWE. Use comparable model settings and explicit resource budgets. Include planning, exploration, orchestration, verification and synchronization overhead.

## How the goal graph organizes work

Each goal can have several ways to satisfy it. Keep the domains of available choices, strategies for exploring them, prerequisites and supporting evidence explicit and revisable. A worker can introduce a missing prerequisite, propose a new strategy or attach a test result to a goal. The planner and other affected workers should see that change through the graph.

Use the graph and current resources to decide which work is ready, what can run concurrently, where to share information and when to split, combine or reassign work. Independent goals can proceed in parallel. Goals with a shared prerequisite can reuse a single verified result. An agent can serve several goals, and competing strategies can serve the same goal. A worker identity or an available slot does not define a goal.

When evidence contradicts an assumption, DDB should trace its actual supports, reopen choices that lost their justification, keep conclusions with other valid supports and preserve independent work. Recompute assignments from the resulting graph. Retain the reason for the change so the organizational decision is explainable and replayable.

**Acceptance check**. Start with one goal, discover two dependent subgoals and an independent one, then discover a shared prerequisite while work is under way. Show how that edit changes assignments. Refute the shared assumption, verify selective recovery and reuse, and show that the independent result survives. Repeat with different worker names and a different slot count. The schedule can change while the logical dependencies and valid conclusions stay the same.

## Distributed context in Lain

Give every subagent a locally bound context for its assigned goal and a way to query its parent context. Use Lain's distributed computation model so the agent can work on local bindings, ask for a missing constraint, assumption, decision or piece of evidence, and keep working on anything independent while an answer is pending. Apply the same rule recursively when an agent delegates a subgoal.

Bind a returned fact locally with its source, version and supporting assumptions. Make a deliberate parent lookup possible even when a local binding shadows the same name. Keep local experiments isolated. A child can propose evidence or a goal graph edit back to its parent without silently overwriting the parent's bindings or those of siblings. Honor the existing evidence reader boundaries and distinguish a pending or unavailable answer from a contradiction.

**Acceptance check**. Give two children different local bindings and access to a shared parent fact. Query the parent from each and through a grandchild. Revise the parent fact while a query is in flight. Show that a stale answer cannot replace a newer one, that dependent conclusions are reconsidered and that local bindings and unrelated work survive. Trace both the query and its use in a decision.

## Measurement plan

**December 28 priority**. Keep DDB at the center of the architecture. A planner should state an assumption, predict an observable result, and use the smallest contradicted support to change its choices. Check that concurrent independent work survives and old evidence cannot refute a changed version. Measure useful alternatives, verification, retained work and elapsed cost before tuning worker allocation. The [SCC audit](2026-12-28-scc-pair.md) found that the earlier team could run entirely through supervision without exercising the search API. Keep that evidence separate from a solver that actually searches.

The [parallel plan checkpoint](2026-12-27-parallel-plans.md) separates two programs authored by Flash from the decision to combine them. Count actual issued requests and verified patches. A successful opening alone gives no estimate of time to solution.

[The isolated controller comparison](2026-12-27-isolated-cost.md) measures one cost of running an authored policy. Track process replacement and time inside each continuation separately. Preserve late-bound inputs and check identical decisions before attributing any wall time change to scheduling.

[The queued review check](2026-12-27-review-backlog.md) distinguishes the planner's remaining service time from an avoidable timer wait. Report both, and distinguish evidence available in a prepared context from a reply that changed a worker's action.

[Deadline supervision](2026-12-27-deferred-review.md) separates expiration from actual slot release. Distinguish a deferred review, a planner grant, context delivery and an applied change. Charge the expired turn and every review.

[Feedback timing](2026-12-27-offer-cost.md) now distinguishes the first delivery of an observation to each recipient from its reappearance in later contexts. Check the subsequent action and actual provider overlap before attributing elapsed time to scheduling.

[Policy timing](2026-12-27-offer-cost.md) is a component of allocation wall time. Count it once. Compare whole solver times from the start of planning through verification and account separately for release. Controlled offer equivalence does not establish a matched speedup.

[An offline continuation](2026-12-27-revisit.md) reduced assignment attempts from 25 to 20 for eight matched states. Measure time and retained memory alongside work reuse. A saved assignment does not quantify the effect on time to a verified repair.

[A live repair](2026-12-27-live-first-receipt.md) demonstrated a shared grant and earlier planner feedback. Count a retired model reply as resource use. It supplies no operational evidence of a delivered instruction or successful revision.

[Earlier review eligibility](2026-12-27-first-receipt.md) is a policy measurement. Verify actual thread overlap, time to planner and worker contexts, resource cost, settlement and independent proof on the task clock.

[Use the same isolated monitor](2026-12-27-private-wake.md) for both sides of a future paired run. Measure the solver through verification and release on its own clock. Record later notification delay separately.

[Measure both directions of feedback](2026-12-27-paired-observer.md). Record time from tool completion to planner context and from an addressed instruction to the receiving worker context. Report missing deliveries separately. A receipt cannot prove the model acted on it.

[The selective interruption check](2026-12-27-interrupt.md) distinguishes a posted note, a withdrawn authorization, a settled lease and delivery to a replacement turn. The remaining live comparison must account for wasted generation and independent progress during withdrawal.

[The shorter opening](2026-12-27-early-opening.md) limits only the first forecast. Include rejected proposals and any unproductive planning in wall time. A local repair cannot establish a matched DeepSWE speedup.

[Recorded dispatch feedback](2026-12-27-dispatch-outcome.md) establishes delivery to the next review. Track actual changes in live planner behavior and include time before the first command in the DeepSWE comparison.

[An all-live local check](2026-12-27-live-pace.md) measured first command at 806.080 s, verification at 1,044.681 s and release at 1,044.933 s. Separate worker receipt of a failure from the planner's view of that same failure. The ten-task Autolith comparison remains open.

[The paired runner](2026-12-27-paired-settlement.md) keeps the solver deadline fixed. Account for final usage and release in wall time. A timeout with complete accounting remains ungraded.

[Paired preflight](2026-12-27-paced.md) establishes matching inputs and ceilings. Offline decisions contribute no solves or timing wins.

[A local backjump](2026-12-27-refutation-review.md) reached the planner in 7.168 s. The replacement worker received the same scoped rejection in 52.314 s from the backjump. Preserve separate clocks for the new policy, worker inference, overlapping reviews, proof and settlement. The previous policy replay isolates a grant difference. The matched DeepSWE comparison remains open.

[An initial Flash redirection](2026-12-27-live-reviews.md) reached the board 102.343 s from dispatch and reached the worker's next context 59.732 s after the planner signal. A later hint went undelivered. Separate these outcomes from improvements in work or time to proof. The first command already contained a correct candidate.

[The structured review](2026-12-27-structured.md) measured the first planner context at 66.218 s from dispatch. The response was rejected. Track elapsed time to both review and accepted effect, including failed attempts. A successful worker alone cannot establish that the planner steered it.

[The live budget experiment](2026-12-27-deliberation.md) separated reasoning allowance, completion cap, usable action and actual release. Always report effective per-role overrides and measured usage. Preserve fixed budgets on historical comparisons.

[The expired review](2026-12-27-questioned.md) shows why the time to withdraw a grant and the time to release the provider slot must be recorded separately. Include both proof and fully settled wall time. Compare scheduler variants on identical observations before attributing end-to-end effects.

[The live planner and worker check](2026-12-27-dispatch-history.md) demonstrates concurrent model service. Distinguish context delivery, a legal decision, an applied intervention and independent verification. A successful worker with a rejected planner action cannot establish that supervision accelerated the solution.

[Opening selection and supervision](2026-12-27-open-choice.md) have separate evidence. Count a saved opening followed by scripted intervention as a protocol check. Include planning, early scheduling, pending tool time, review latency, verification and settlement when assessing performance. The ten matched DeepSWE pairs remain the comparison target.

[The first fresh planner response after adding a role-specific reference](2026-12-27-planner-context.md) would have selected a passing candidate. It missed the deadline. The controlled replay verified with an overlapping review window. Preserve both outcomes and assess the cost of retaining work through a checkpoint.

[The planner context trial](2026-12-27-planner-context.md) separates live planning from controlled worker actions. A timer-triggered change and an agent-authored revision require separate attribution.

[The reused supervisor](2026-12-27-offer-session.md) passed a controlled repair and nine scheduling decisions. Report time from refutation to planner and worker contexts alongside total time to verification and release. A recorded response gives no live resolution estimate.

For [supervised revisions](2026-12-27-portfolio-guard.md), measure both time from rejection to the next context and wall time through proof and resource release. Report evaluator restarts and the cost of restoring accepted continuations separately. An offline control sequence cannot establish a live speedup.

The [standard-client handoff](2026-12-27-portfolio-session.md) demonstrates that an archived planner decision can change teams while retaining the DDB rejection. Measure whether fresh planners keep bounded feedback after a revision. Keep a scripted proof, a live model decision, a verified benchmark submission and a fully released session distinct.

[Live standby dispatch](2026-12-27-supervised-flash.md) verifies a supplied timeout edit and a concurrent repair on a fixed local problem. The original SCC attempt and comparison denominator are unchanged.

[Pair 1 on SCC](2026-12-27-scc-pair.md) timed out before DDB submitted. Two unsettled calls block Autolith. The remaining nine pairs stay unstarted.

The [new offline candidate](2026-12-27-checkpoints.md) adds timed and event-driven review to the [earlier optional request](2026-12-27-worker-review.md). All ten pairs retain their task identities and budgets. The paired comparison remains outstanding.

The [implementation and current inputs](2026-12-27-autolith-comparison.md) cover the shared invocation, scoring and comparison view. The catalog is for offline inspection. The earlier SCC pilot remains closed.

The December 27 update to item 8 makes Autolith the baseline for DeepSWE. The opening reference to historical Heuristic applies to the archived SWE-bench task set only. The plan below specifies how to measure the new target.

The [ten task pairs](../experiments/world-search/observatory/deepswe/pairs.json) fix the task identities, base revisions and alternating arm order. Both arms use the same local Flash model, inputs, resource ceilings and independent verifier. The [candidate settings](2026-12-26-responsive-entry.md#audit-and-reproducibility) allow four slots, 512 calls, 131,072 context tokens, 32,768 output tokens per call and 67,108,864 aggregate tokens per assignment. Keep the agent free to use fewer slots or solve directly. Reserve five live repetitions for substantial local changes.

The [existing scorer](../experiments/world-search/observatory/deepswe/pilot_metrics.py) and [paired comparison](../experiments/world-search/observatory/matched.py) report submissions by each cutoff that later pass, and passes confirmed by each cutoff. Use the full task budget for the primary comparison. Include every planned task and show pending, interrupted and ungraded attempts separately. On shared successes compare total time through grade as Autolith divided by DDB. A value above one favors DDB. Show each task, the geometric mean and results with each repository omitted. With no shared successes the speed comparison is undefined. An incomplete campaign cannot establish the goal.

Keep the [interrupted SCC pilot](2026-12-26-open-blazux.md) as a reference for feedback latency. It supplies no grade or matched time. Keep [historical SWE-bench results](2026-12-25-swe-observatory.md) separate. This change sets the research target and does not launch or resume a campaign.
