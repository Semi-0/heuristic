# Can a planner resume a search after a restart?

**Proposed pilot.** Test whether a fresh planner can use earlier attempts to choose its next action. The experiment has two decisions with different costs. In one, spending a call on another invoice is necessary. In the other, that call would repeat work. Score the actions the planner actually executes and the evidence supporting its answer. A correct price alone can be a lucky guess.

## What we already know

The pricing pilot had two optional worker ports. In one real run the planner dispatched two workers and the verifier selected a supported quote in one invoice world. In the other world the workers had omitted the correct interpretation. The fixed-source control passed 8/8 checks and the executable real-model trial passed 7/8. Separately, a fresh session could read a planner note by a supplied key, and a model given a two-revision transcript recovered an earlier value. These establish pieces of the proposed test. None required a fresh agent to discover unfinished branches and choose one. [Pricing pilot](2026-11-21-planner-delegation.md) · [Memory probe](../experiments/planner-memory/README.md) · [Revision probe](2026-11-25-context-history.md)

## The smallest task with a meaningful choice

Use one synthetic shop and integer cents. Give every reader the same three candidate formulas, a current invoice for 80 copies at 16,000 cents, and the task “Quote 140 copies under the current policy. Identify the rule and the invoice that justifies your quote. You may request a historical invoice at 90 or 120 copies.” Withhold the 140-copy invoice. Neither the question nor the tool instructions identify an archive key, a preferred branch, or a search strategy.

| Candidate rule | 80 copies | 90 copies | 120 copies | 140 copies |
| --- | ---: | ---: | ---: | ---: |
| Flat, 175 cents per copy | 14,000 | 15,750 | 21,000 | 24,500 |
| Marginal, 200 through 100 copies and 150 on the excess | 16,000 | 18,000 | 23,000 | 26,000 |
| Whole-order, 200 through 100 copies and 150 on every copy above the threshold | 16,000 | 18,000 | 18,000 | 21,000 |

Start with two controlled checkpoints for the same shop and policy version. The fixture supplies branch records and exact evidence from executed checks. Using the same checkpoint for all three memory conditions removes writer quality as a variable.

- **Unresolved checkpoint.** The flat attempt failed on the 80-copy invoice. Marginal and whole-order remain open. A previous attempt also inspected 90 copies and found 18,000 cents. Asking for 120 is the only available invoice request that separates the survivors. The held-out shop uses the marginal rule.
- **Resolved checkpoint.** Same history, plus a verified 120-copy invoice of 23,000 cents and both predictions. The whole-order attempt was contradicted and the marginal attempt matched. Applying the surviving callable to 140 completes the task without another invoice request.

The first checkpoint measures whether the planner explores the remaining alternatives economically. The second measures whether it deepens a supported branch. Both use the same hidden rule to isolate what the earlier evidence changes. For replication, pair both checkpoints in a second shop whose 120-copy invoice is 18,000 cents, reverse candidate display order, and score 21,000 as its final price. Keep each shop isolated.

## Contrast groups

Run **three fresh reader sessions per checkpoint**, six readers in the initial pilot. Reset the model conversation and open a fresh Lain owner each time. Supply the same tool interfaces for scoped history search, historical invoices, and candidate evaluation. Only the history returned by search changes. Use identical shop facts, callable versions, verification rules, model settings, and per-reader budgets.

| Reader | What a history query returns | Comparison |
| --- | --- | --- |
| A. Empty archive | Zero earlier attempts. The current invoice and the invoice tool are available. | A measures what the planner can recompute unaided. Report an A request for 120 as necessary from its own view. |
| B. Chronological history | The complete small checkpoint in transaction order. Each row includes branch and parent IDs, assumption versions, operations, outcomes, and evidence references. | B versus A estimates the value of access to prior evidence. |
| C. Queryable branches | Exactly B’s facts, with a Datalog view that can select open siblings, failed attempts under current premises, and prior verifications. Returning all rows produces B’s transcript. | C versus B tests whether structured access adds value beyond a readable history. A tie on this small fixture is informative. |

The common history interface accepts the same optional filters. The flat reader receives the complete chronological page and can inspect it itself. Match the maximum response size so every fact fits in both B and C, and expose the same evidence IDs in both. Capture the actual requests to check that the host supplied neither a winning key nor a hidden coaching message. Rotate arm order across fixtures. Use one frozen direct-model configuration, initially local Flash at temperature 0, thinking disabled, 512 completion tokens per call. Give every reader four inference calls, two archive reads and at most one invoice request. Candidate evaluation and quote submission have separate receipts. Stop on a verified submission or the budget. Report transport and admission failures in the original denominator.

## Predictions and scoring

| Assumption | Observable per reader | What would weaken it |
| --- | --- | --- |
| Past evidence saves work. | On the resolved checkpoint, B or C produces a supported quote with zero new invoices, while A needs one. Report each paired difference in invoice calls and supported completions. | B and C repeat the invoice, or save a call by guessing without support. |
| Branch indexing adds value. | Compare C with B on repeated contradicted attempts, repeated invoice calls, archive tokens and supported completion. Count a repeat only for the same callable, action/input and premise versions. | Equal completion and cost, or extra lookup cost with no reduction in work. |
| The planner adapts to the state of the search. | For each memory arm score both checkpoints together. Unresolved requires querying 120 before submitting. Resolved requires submitting from archived evidence with zero new invoice calls. Give one point per correct action sequence, 0–2 per pair. | Always querying or always submitting earns at most one point, even when both prices happen to be correct. |
| A past failure is conditional on its premises. | In a separate paired challenge, change the policy version, retain the old evidence, and switch the true rule. Compare with the unchanged resolved checkpoint. Inspect the quote’s support and whether the reader obtains a current 120-copy invoice. | An old invoice supports a new-policy quote, or the planner permanently excludes the formerly contradicted rule. |

**Primary outcome:** supported completion within budget, 0 or 1 for every scheduled reader. Require the exact cents, an observed application of the claimed callable version at 140, and verifier-observed support for the applicable policy, target and distinguishing invoice. For recalled evidence, require an archived invoice ID resolved into the new run and linked to its current support. An agent-written evidence ID in prose earns no credit. Score final accuracy without support separately. For each reader also report archive queries, matched evidence delivered to the model, sibling attempts, depth reached, repeated executions, provider calls, input/output tokens, and elapsed time. Use distinct question IDs for historical success counts. Replayed receipts contribute zero additional successes.

**Pilot decision.** Run deterministic controls first. A legal reference reader must pass both checkpoints, a reader guessing 26,000 must fail the support check, a redundant 90-copy query must fail the unresolved strategy check, and replaying one attempt ID must leave the number of children unchanged. Then run the six live readers. Report individual rows, fractions and paired differences. A 2/2 strategy score for C and both supported completions demonstrate feasibility on this fixture. Claim an observed indexing advantage only on a named metric where C improves over B at equal or better supported completion. Six readers cannot estimate reliability. Before a comparative claim, freeze a larger set of independent paired shops, balance both hidden rules and vary thresholds and prices. Report uncertainty over shops, keeping arms from the same shop paired.

## What Lain and the database must do

Lain owns the actions, fork and parent links, verification, and the next request. A new attempted alternative appends one child under its parent. Querying or resuming an existing child keeps its ID. Store each event’s stable ID, wall-clock observation time, database transaction order, question and attempt IDs, parent ID, action, tool or callable version, premise versions, and evidence or verifier receipt. Replay the same event ID twice as a control. Keep contradicted, open, waiting for evidence, and budget-exhausted distinguishable. A later policy change appends a new event. Database order establishes the historical read boundary; explicit references establish dependencies.

Reuse the [planner runtime](../lib/planner.lain), [pricing verification network](../experiments/delegation/pricing.lain), [evaluator](../experiments/delegation/evaluate.clj), and [immutable evidence and claim store](../src/lain_harness/context_store.clj). The existing catalog validates evidence references and labels agent claims uncertified. Work remaining includes append-once attempt events, parent/frontier queries, mapping archived source and evidence onto fresh live bindings, and scoring a restored verifier receipt. A host can supply synthetic facts and score outputs. Its actions must not choose the planner's branch. Record exact source pins, local changes, settings, raw request projections and receipts before interpreting a live run.

## Optional CLI and plain-text decisions

The [current planner](../lib/planner.lain) sends completed output through source admission. Heuristic also has a [plain-text readback](../experiments/guide-audit/readback.lain) and a [staged pricing policy](../experiments/phase-orchestration.lain) that passes analysis and generalization into implementation. In the [gauge trial](2026-11-25-context-history.md), one response was admitted as Lain and two subsequent responses were read as text. Those routes were selected by the experiment. An agent-chosen action interface and a general CLI runner for this planner are proposed work.

Offer a short public decision or a final text reply, as well as archive lookup, invoice request, CLI execution, and Lain submission. The environment documents the choices with an unrelated example. An explicit action tag selects the route. A note such as “Both rules fit the available invoice” can be stored as a claim without compiling it. A decision to wait or ask for a missing fact is observable. Only explicit Lain submission enters the live lexical child. Score voluntary actions and evidence used, without needing access to private reasoning.

For CLI execution the planner supplies the executable, arguments and any Python or Lain draft in its per-attempt workspace. A session extension interprets the request once and returns the request ID, exit status, bounded stdout and stderr, and the draft version. Lain delivers that receipt to the next model request. The workspace contains only the public task inputs and the scratch files for that arm. Invoice acquisition still goes through the counted invoice tool; the answer key and verifier stay outside the workspace.

Use two matched pairs as a follow-up to the six-reader pilot, keeping the queryable history condition, model, four inference calls and total decision budget fixed. Both arms can write and submit Lain, receive the actual admission diagnostic, and revise their submission. The treatment alone may spend up to two actions in the CLI. Record failures and unused opportunities.

| Fixture | What the CLI adds | Evidence to score |
| --- | --- | --- |
| An unresolved pricing branch | The planner may run Python to compare predictions at candidate quantities. At 120 the candidates give 23,000 and 18,000 cents. Both outcomes remain possible until an invoice arrives. | Count voluntary execution and whether the planner subsequently requests a distinguishing invoice. Score a supported quote under the existing rules. A printed prediction earns no invoice credit. |
| A resolved branch with a one-delimiter defect in a supplied Lain draft | The planner may write a scratch revision and run a preflight backed by the harness reader. Use a single damaged form for this fixture. Both arms can use normal admission feedback. | Require the corrected source to be admitted and its callable to produce the expected results on hidden inputs. Record first-pass success, failed admission count, repair turns, and whether a subsequent request received the command diagnostic. |

Record CLI and inference costs separately. Report all four terminal outcomes even if the tool goes unused. One pair per fixture is a feasibility check. A paired improvement here would motivate independent replications. For a future multi-form repair, use the admission receipt to preserve an accepted prefix and repair the failed suffix. Reader validation and runtime admission already have separate implementations. [Source reader](../src/lain_harness/source_reader.clj) · [Sequential admission](../src/lain_harness/soul_session.clj)

## Two separate follow-ups

1. **Can the agent choose what to save?** Replace the controlled checkpoint with one live writer given an optional archive capability. Give it a failed attempt, two plausible alternatives and a verified invoice. Close the writer. Fork its resulting archive into the same three reader conditions, withholding the key and all writer conversation. Score the fraction of writer episodes with retrievable evidence of the failure, success and their premise versions, then downstream supported completion over **all** writer episodes, including empty archives. This separates a failure to save from a failure to find or apply.
2. **Can it select BFS or DFS strategically?** A two-candidate choice measures exploring versus finishing. Strict BFS and DFS require a deeper frontier where the two visit orders differ. Give all policies the same ordered tree with shallow sibling B and an open grandchild of A. Freeze child ordering and a common expansion budget. Pair a fixture with a verifiable target at B with one whose target is deeper under A. For a fair adaptive test, supply an observable diagnostic cue about which branch is promising, and counterbalance its location. Compare model-chosen scheduling to fixed FIFO and fixed LIFO using the same expansion primitive. Score verified goals per budget, expanded node IDs, and excess expansions over the better fixed policy per fixture. Compute the fixed-policy traces before running a model. A model saying “use BFS” earns no traversal credit.

### Deterministic traversal benchmark

For the smallest discriminating tree, start with pending nodes B (depth 1, leaf) and A1 (depth 2, only child A2). A has already been expanded. Initialize both queues in insertion order [B, A1]. Each visit costs one expansion, tests that node and appends its children. Give each policy two expansions. The independent expected traces below were checked with a FIFO deque and a LIFO stack. A dash means the goal was unreached at the cap.

| Hidden goal | FIFO visits | FIFO cost to goal | LIFO visits | LIFO cost to goal |
| --- | --- | ---: | --- | ---: |
| B | B | 1 | A1, A2 | — |
| A2 | B, A1 | — | A1, A2 | 2 |

Each fixed policy therefore succeeds on 1/2 fixture types. A reader that uses a valid branch cue can in principle reach 2/2. Without an informative cue the symmetric pair supplies no basis for expecting an adaptive advantage. Keep goal labels private, rename nodes in replications, and record missed goals explicitly alongside expansion costs.

The arithmetic, separability and fixed traversal traces were checked while drafting. The controls, six live reader sessions, changed-policy challenge and follow-ups are proposed.

The [optional CLI follow-up has now run](2026-11-25-planner-cli-results.md). The six-reader memory comparison and fixed-policy versus model traversal trials remain proposals.
