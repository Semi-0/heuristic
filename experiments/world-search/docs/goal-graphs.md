# A partially satisfied Heuristic goal

See the [observatory](../observatory/README.md) for executable multi-agent decompositions, network revisions, semantic capture and the local graph website.

Run `./run.sh example develop`. The [scripted agents](../examples/develop.lain) operate on a single Boolean network. Each producer owns one declared input. A partial solution is simply the strongest information in that network at the current situation. No separate graph of completion flags is maintained.

```text
spec = 1 ────────────────┐
parser ? → parsed ? ────┼→ integrated ?
evaluator ? ────────────┘
unused ?                  outside the upstream slice

open ports → both(parser, evaluator) → join → integration test
                    │                              │ false
                wait for receipt                   ↓
                                        keep spec and parser
                                        replace evaluator → retest
```

The [goal constructors](../search/continuations.lain) declare the target and producer ports. [Network inspection](../search/goals.clj) traverses incoming cell and propagator edges on a frozen snapshot. It visits each node at most once, stops at settled cells and only emits declared open ports. Undeclared dependencies can block a goal without authorizing any producer.

| Signature | Inputs, result and evidence |
|---|---|
| `(producer ref agent)` | Associates a known input cell reference with a [continuation](continuations.md) for dispatch. The descriptor can also carry a label for inspection. Construction schedules nothing. |
| `(goal ref producers)` | Pairs a target cell reference with a vector of producer descriptions. This names an ordinary network output. |
| `(observe s g)` | Returns the current [world observation](world.md) of goal `g`, retaining support and versions. Unknown targets fail. Check the actual Boolean value to establish success. |
| `(unresolved s g)` | Returns the actionable subset of declarations in declaration order. Unknown or duplicate ports fail inspection. A ready false goal, a blocked goal and a satisfied goal can all have zero open ports. |

The initial tell supplies the spec. Two agents are selected from `unresolved`. The parser supplies 1 and verifies its test. The evaluator waits for a scripted receipt of 0. The parser result stays in the join group during suspension. Replay orders the evaluator last. A false integration check explains that tell, so backjumping keeps the prefix with the verified parser. A new inspection chooses only the evaluator port, now filled with 1. The repeated test passes.

The output has `:open 2`, `:before-receipt :suspended`, `:integrated true`, `:support 3`, `:remaining 0` and `:history 3`. The [tests](../tests/flow_test.clj) also compare the actual parent checkpoint IDs of the failed and repaired tips. This script expects two producers at dispatch and one open port at repair.

## Choosing a plan at the current situation

A join has type `K × K → K` for [continuations](continuations.md). A planner has type `(state, nonempty vector of open producers) → K`. The [Lain library](../search/continuations.lain) supplies both. The varying operation is an argument, following the higher-order sums in SICP §1.3. As with the painters in §2.2.4, a team and a single job expose the same connections.

| Network | Rule |
|---|---|
| `flow:fold join ks` | Compose a nonempty vector left to right. A singleton returns its original continuation. Empty input fails. Grouping matters for paired answers. |
| `goal:arrange join` | Build a planner by folding the open producers' continuations in declaration order. `all` and `any` fold vectors of continuations with `both` and `either`. |
| `solve-with plan` | Read the incoming goal, inspect upstream ports in the current situation and schedule the plan followed by final verification. When the slice is empty, skip the plan and verify the target directly. |
| `goal:compete a b` | Race two complete solvers at the same goal. Local success cannot cancel another plan before the objective passes. |

The old call `(solve-unresolved :both)` still works. The [SWE goal](../observatory/swe/seek.lain) spells this as `(solve-with (goal:arrange both))`. The planner can also use its state and select a different join without a host change.

```scheme
(define right-first (network [a b] (then b a)))
(define parallel (goal:arrange both))
(define serial (goal:arrange right-first))
(define choose (network [s work]
  (if (data:equal? :solo (data:get s :mode)) (serial s work) (parallel s work))))
(define solve-current (solve-with choose))
```

In [the competing plans example](../examples/compete.lain), one plan establishes `0 < x` using 1. That plan fails the actual goal `x = 2`. The suspended sibling retains one request and succeeds on 2. Run `./run.sh example compete`. The [flow tests](../tests/flow_test.clj) also wire a plan before a seed tell. Only the remaining producer requests work.

[team:job](../observatory/team-goal.lain) returns a live structure with independent `:work` and `:valid` slots. `team:combine` accepts two of these structures and produces one. `team:group` folds a linked Lain list. Until a verdict arrives the corresponding validity slot remains pending. The [nested group test](../tests/live_test.clj) reads all three requests first, delivers them backwards and checks all three premises in the joined world. The original world stays unresolved.

The host still traverses observed topology, applies the continuation machine's primitive operations and validates evidence. The standalone agent protocol admits bounded job data from isolated planners. Only trusted Lain may directly extend the owner's planner.

## Repairing an interaction

This section describes the joined strategy used in schema 3. New standalone interaction tasks [check as results arrive](#checking-as-results-arrive).

[`certify`](../search/certify.lain) takes a solver continuation and a function from eligible roles and a previous choice to one role. It produces another continuation. As in SICP §1.3, the changing operation is a parameter. [Jobs, teams and public checks](../observatory/contract.lain) combine through `:valid` and `:work`, following the closure property in §2.2.4. The valid slot can settle long after another network has used the work slot.

```scheme
(define parallel (solve-with (goal:arrange both)))
(define first-role (network [roles previous] (data:first roles)))
(define try-first (certify parallel first-role))
(define rotate-on-repeat (certify parallel certify:rotate))
```

The initial situation precedes the producer receipts. Each subject supplies a receipt port, a Boolean test, direct prerequisites and a repair continuation. An obligation names the entire set of sources its public verifier may see. Subjects precede obligations in dependency order. A positive integer identifies a checked implementation of one subject by its exact source within this solve. An interaction's truth depends on the versions of *all* its inputs, including transitive dependencies.

1. Solve the local goal, then verify the public interactions. Each interaction conjoins the participating verdicts with a separate Boolean receipt. Only a settled, supported failure can enter `ddb:explain`.
2. The learned proof contains the participating source versions and the failed check receipt. `ddb:backjump` removes the deepest implicated tell. The chooser selects one participating producer to revise. This choice is a hypothesis about the fix. The proof establishes that the combination failed.
3. Walk the subject and obligation rows once, extending a fresh situation with still-valid tells from that prefix. Drop the selected producer and everything that depends on it. Recheck downstream source after repair and request another author only if that check fails.
4. Before issuing a public verification ticket, match the proposed failure against the learned proof, current versions, world root and external evidence. An exact match explains the failure without another worker call. The default chooser then prefers another participant. Changed versions require fresh evidence.
5. Verify the conjunction again. The [effect boundary](../observatory/engine.clj) checks the source store against the surviving receipts and evaluates the complete program independently. A compiler failure, timeout or incomplete response cannot create a learned public counterexample. Terminal held-out failures stop the solve.

This is an opt-in contract for [standalone applications](../observatory/README.md#public-interactions). Existing journals and the SWE protocol keep their own verifier contracts.

## Checking as results arrive

Both strategies are continuations. The [incremental strategy](../search/incremental.lain) replaces the initial join with a [receiver](continuations.md#receiving-one-result). The caller can change both which rows are ready and how to select a participant for repair.

```scheme
(define joined (certify parallel certify:rotate))
(define incremental (certify:incremental certify:rotate certify:ready))
```

In the [assembly network](../observatory/arrival.lain), `joint:offer` wraps either a single job or a competition. Both expose the same live validity slot and work rows. Each offer has distinct start and repair continuations. `certify:ready` selects rows whose prerequisites are a subset of the roles with facts in the current situation. An alternative eligibility rule must preserve these prerequisites.

1. Copy only the arriving role's checked version into the coordinator's current situation. Check its verdict again. This preserves independent facts added since the worker began.
2. Check ready obligations in declaration order. On failure, learn the precise combination, select a participant and reconstruct the surviving situation. Preserve independent work. Withdraw a pending request whose input was rejected. Recheck a saved implementation when its replacement inputs are ready.
3. Offer the remaining eligible jobs, repairs first. Keep unchanged pending arms. A never-started dependent has no source to recheck. Once the work is exhausted, verify the objective and run the complete suite in isolation.

The [controlled tests](../observatory/test.clj) require the symbol author to wait for a decoder repair, then require that repair to wait for the operator check. A join before public verification would stall. A second test makes symbols depend on digits and requires the old ticket to disappear when digits is reopened. The controller serializes checks and commits while the external workers run concurrently.
