# Combinators and observable laws

The [goal planner](goal-graphs.md#choosing-a-plan-at-the-current-situation) composes open producers and races verified plans. The [observatory extension](../observatory/README.md#continuations) adds budgets, scopes, agent requests and evidence-keyed reuse.

Every constructor has signature `K × K → K`. A `K` is a unary [step network](continuations.md) or one of these descriptions. Construction is pure. Pass the result to another constructor or run it with `flow:run`. A leaf must return a step accepted by the [application adapter](../search/adapter.clj). A malformed leaf is an execution error.

| [Constructor](../search/continuations.lain) | Behavior | Runnable example |
|---|---|---|
| `(then f g)` | For each success of `f`, run `g` with that value, history and checks. A failed path skips `g`. | [Sequence](../examples/sequence.lain) |
| `(either f g)` | Queue both alternatives from the same immutable input, left then right. Each can succeed, fail or suspend separately. Keep every success. | [Alternatives](../examples/alternatives.lain) |
| `(both f g)` | Require two independent successes. Pair each success with every successful opposite branch. Return values in left/right order at the [validated join](situation-calculus.md). | [Development](../examples/develop.lain) |
| `(recover f handler)` | On supported failure, unwind to the nearest enclosing handler and run it at the failing situation with the evidence. A successful body bypasses the handler. A failed handler can reach an outer one. | [Recovery](../examples/recovery.lain) |

For `both`, the [scheduler](../search/flow.clj) keeps the fork point and the successful tips while other alternatives are live, including during suspension. Replay starts from that fork. A failed action merge or changed postcondition yields `:incompatible`. It cannot authorize learning or trigger a handler without evidence. Only joined situations, ordered values and checked observations leave the join. Application-specific fields on each child are local. Put anything the successor needs in the result value.

## What the laws compare

Run `./run.sh test flow` for the [law checks](../tests/flow_test.clj).

- **Identity.** For successful pure steps, `then(flow:id,f)` and `then(f,flow:id)` preserve the value and history of `f`. They may take extra scheduler steps.
- **Associativity.** Sequential regrouping preserves deterministic pure results. Starting with 1, adding 1 and doubling yields 4 under either grouping. Reversing the operations yields 3. This law excludes queue timing, fresh IDs and the arrival order of unrelated answers.
- **Ordering.** With equal-cost alternatives 1 and 2, the output is 1 then 2. A shorter right branch can finish first. Resuming the right arm of `both` first still gives the pair in argument order and replays left first.
- **Closure.** Nested alternatives on both sides of `both` produce four pairs. An identity arm can succeed without adding a tell. Equal tells to a shared port coalesce and unequal ones cannot join.
- **Recovery.** Only a current rejected observation can take the recovery path. An unresolved input, a forged version or a replay collision cannot prove that a choice is impossible.

The examples use scripted, pure steps. No law permits copying an external effect or reusing a receipt in the same execution history.

## Competing authors for one goal

The [isolated planner](../observatory/strategies.lain) offers `compete ∶ Name × Job × Job → Job`. Both operands must have the same prerequisites and own the same outputs. A plain job supplies a brief and an author. A compound supplies multiple alternative authors. As in the painter compositions in SICP §2.2.4, a caller can use either in the same position.

The [decoder example](../observatory/fixtures/compete.lain) can replace a single `(decode "digits" "Subtract the ASCII offset.")` with

```scheme
(define digits
  (compete "digits"
    (compete "pair" (decode "offset" "Subtract the ASCII offset.")
                    (decode "table" "Use a table."))
    (decode "count" "Count forward from zero.")))
```

Changing the placement of the inner pair preserves the ordered leaves. Its intermediate name never becomes a prerequisite. Reordering leaves can change which author starts when slots are scarce. There is no identity author. Even a failed author spends a request.

In the supervising OpenSession, [team:contest](../observatory/competition.lain) wraps a single job with the same live `:valid` and `:work` slots. It keeps the original goal port and constructs `(with-agent author work)` for each alternative. The [fold](../search/continuations.lain) combines them with `race`. A supported failure stays inside the failing arm's `recover`. A verified result closes the other tickets. Independent groups continue to use `both`.

[team:current](../observatory/admission.lain) has type `Dispatch → Dispatch`. The wrapper checks capacity and current reply notifications before invoking the given selector. An already queued answer for a goal defers further offers for that goal. An unrelated ready goal can use the slot. The [tests](../observatory/test.clj) require two separate DDB explanations for one cached diagnostic, a single winner, interrupted losing work, no stale publication and four supporting authors on the final join. The [host](../observatory/engine.clj) validates names and tickets, runs the checks and enforces physical resource limits. A local contract can still be incomplete. Final integration rechecks the combined source on public and held-out examples.

## Prepared folds

A reducer is a unary Lain network from `{:context C :acc A :item X}` to `{:done A}`, with an optional Boolean `:stop`. The output accumulator has the same type as its input. `(query:fold reducer context seed items)` returns that accumulator after visiting a finite vector from left to right. This follows the higher-order summation pattern in SICP §1.3. The application supplies the rule for an element and the [adapter](../search/adapter.clj) supplies iteration over a vector.

Declare the reducer in the machine's `:reducers` vector and use [prepare-query](execution.md#session-api). A reducer can itself be constructed by a higher-order network. For example, [feed:attach](../observatory/feedback.lain) lifts a briefing function to a reducer. The [SWE scheduler](../observatory/swe/resume.lain) constructs `swe:attach` once and supplies current observations in `:context`. [Candidate selection](../observatory/exploration.lain) and [priority selection](../observatory/scheduling.lain) work the same way for both software repairs and vehicles.

```clojure
(require '[search.adapter :as search])
(def query
  (search/prepare-query
    (search/open-flow (search/prepare)
      "(define sample:until (network [s]
         (define x (data:get s :item))
         (data:record :done (data:add (data:get s :acc) x) :stop (data:equal? x 0))))
       (define sample:take (network [s]
         (data:record :done (query:fold sample:until :none (data:vector) (data:get s :items)))))
       (flow:machine (data:record :next sample:take :reducers (data:vector sample:until)))")
    :next))
(assert (= [9 0] (query {:items [9 0 7 8]})))
(assert (= [] (query {:items []})))
```

The [fold tests](../tests/flow_test.clj) check that empty input returns the seed with zero activations and that duplicates retain their order. With fixed context and no stop, folding a concatenation equals folding the suffix from the prefix's result. That regrouping rule fails if the prefix stopped. In the example only two items were visited. Changing the context must change the answer when the rule reads it. A new call reuses the prepared network and starts with its own inputs.

Distinct reducers can nest. An undeclared rule, a cycle on the active reducer stack, a non-vector input, a signal or a non-Boolean stop is an error. Ordinary stages still execute at most once per query. A fold cannot submit a receipt or advance a suspended proof.

## Conditional work in a pure query

A selection on rows of type X has signature vector of X → vector of X. Selections compose by applying the next selection to the previous result, as in the composition example in *Software Design for Flexibility* §2.1. The identity returns every row unchanged. A reducer has a separate signature, described in [Prepared folds](#prepared-folds). Passing the reducer to a combinator follows the higher-order procedures in SICP §1.3.

The [data adapter](../search/adapter.clj) supplies `(data:where-in rows columns values)`. It retains a row if at least one named field is present and its value is a member of the supplied collection. For fixed columns and values this is an order-preserving selection. A double match includes the row once, while two input occurrences survive as two occurrences. Empty columns or values select nothing. Missing fields are distinct from present fields containing false or nil.

```scheme
(define north (network [rows]
  (data:where-in rows (data:vector :region :via) (data:vector :north))))
(define both-fields (data:record :region :north :via :north))
(define route (data:vector both-fields (data:record :via :south) both-fields))
(north (north route))
```

The answer has two copies of `both-fields`, in their original positions relative to one another. Selection is idempotent and distributes over concatenation. The [flow tests](../tests/flow_test.clj) check both laws using a third row that matches only the second column. A set of output rows would lose a copy. Combining separate column scans by concatenation would scramble the order.

[Lain's conditional fold](../search/continuations.lain) has the signature `(query:when present reducer context seed item) → accumulator`. When the Boolean is false the result is the seed, with zero reducer activations. When true it is the result of folding over a singleton. Arguments must already be data. Put the operation that may be inapplicable inside the declared reducer. The test passes a keyword on the false path to a rule that multiplies its input. Eager multiplication would fail. On a true input of zero the answer is again the seed, but the test observes one activation.

```scheme
(define weighted (network [s]
  (data:record :done (+ (data:get s :acc)
    (* (data:get s :context) (data:get s :item))))))
(define choose (network [s]
  (data:record :done (query:when (data:get s :ready) weighted 2 3 (data:get s :value)))))
(flow:machine (data:record :next choose :reducers (data:vector weighted)))
```

The [explorer](../observatory/exploration.lain) previously folded `explore:eligible` over offers. It now takes the submaps of each offer's `:needs` satisfied by the completed goals and selects the corresponding offers in input order. The prefix passed to `eligible` stays first. The proof lookup folds over at most the first failed observation. Zero failures require no DDB lookup. A failure still needs an applicable proof to prune its candidate.

The [notice rule](../observatory/notice.lain) selects by evidence kind, source or parent and any required fields. It takes the last matching observation in increasing ID order and checks its ID against the delegation boundary. Load it before the [scheduler](../observatory/scheduling.lain) with [with-scheduling](../observatory/controller.clj). The [forecast test](../observatory/test.clj) appends 256 unrelated observations. The same three reducer activations select the same finding for a parent and keep an independent offer ready. The host still traverses finite row vectors. This test measures Lain activations.

For machines built with `search/prepare-query`, use `:reducers schedule:reducers` for scheduling and `:reducers explore:reducers` for candidate selection. Both include the rules they call. The [SWE frontier](../observatory/swe/frontier.lain) concatenates the two vectors with its other reducers. Earlier hand-written lists containing only the top-level classifiers need to adopt these vectors. A caller supplies the observation order, the current clock and the scoped proof branch. External effects remain outside these pure queries.

## Estimating time to a verdict

[lesson:score](../observatory/learning.lain) is an outer fold over complete cases. For each order, `lesson:verdict` folds `lesson:place` over the same tests. The queue's state consists of the next free time for each worker, the earliest failure and the last completion. Both reducers must appear in the machine's `:reducers` vector. They read observations and cannot issue checks or commit evidence.

With one worker, the result is the sum of durations through the first failure or through the last passing test. With at least one worker per test, every permutation produces the same verdict time. With two workers and tests lasting 2, 3 and 100 ms, suppose the first passes and the other two fail. The order 1, 2, 3 fails at 3 ms. In order 3, 1, 2 the third test starts immediately, yet test 2 reports the first failure at 5 ms. The [unit tests](../observatory/swe/test_explore.py) cover this case, equal times, an all-pass case and a planning cost that exactly cancels the saving.

`(lesson:available prior-ms)` builds a predicate from a budget record to a Boolean. Both the [SWE briefing and action rules](../observatory/swe/responses.lain) apply the same predicate. [Vehicle search](../observatory/test.clj) uses the same comparison with one worker and two complete cases.

## Ordering after a refutation

A policy `P` maps `(slot, previous) → rank`. Slots are one-based integers, previous is the last supported failure slot or zero, and rank is an integer from 0 to 255. Smaller ranks run earlier. The [isolated library](../observatory/strategies.lain) follows the higher-order parameter in SICP §1.3. Replace an operation while keeping the surrounding search intact.

| Network | Signature | Law |
|---|---|---|
| `order:lift` | `(slot → rank) → P` | Every predecessor gives the same row. |
| `order:promote` | `predicate × rank × P → P` | The outer matching rule supplies the rank. Every other pair delegates to the inner policy. |
| `order:retry` | `P → P` | Match equal slots and assign rank zero. With previous zero every real slot falls through. |

For example, replace `(define rank (network [slot] (- 13 slot)))` with the following inside a situation.

```scheme
(define rank (network [slot] (- 13 slot)))
(define rank-after (order:retry (order:lift rank)))
```

With three slots and previous 2, the policy gives ranks `[12 0 10]` and order `[2 3 1]`. Wrapping it with `(order:promote (network [slot previous] (= slot 2)) 7 rank-after)` produces `[12 7 10]`. Interchanging the wrappers restores zero at slot 2. Equal ranks preserve registration order. An earlier slot tied at zero can still precede the promoted one.

[The worker](../observatory/worker.clj) projects the bounded table in the child world. [Candidate selection](../observatory/exploration.lain) uses a fixed ordering once per scan or chooses a table row per candidate. [Comparison](../observatory/learning.lain) scores the two policies with the same recorded inputs. The host stores prior slots, validates ranks and runs the requested checks. [Executable tests](../observatory/test.clj) cover a late failure arriving during another candidate, changing arity, precedence, full projection and vehicle constraints. [The SWE example](../observatory/fixtures/retry-order.lain) uses the same combinators. These rules select the order only. Acceptance still requires every check to pass.

## Independent actions

[actor:alongside](../observatory/coordination.lain) takes two collections of effect names and returns a binary network on transitions. A transition describes an effect and the lifecycle step that follows it. The network keeps the right transition and attaches the left effect as `:background` if both effects are allowed in their respective positions. An incompatible pair returns `(actor:step :incompatible :request)`. The combination is ordered. Swapping the arguments can change both eligibility and who owns the next turn.

```scheme
(define pair (actor:alongside (data:vector :forecast) (data:vector :measure)))
(define forecast (actor:step :forecast :wait))
(define readout (actor:step :measure :testing))
(define chosen (pair forecast readout))
```

The [independent-effects test](../observatory/test.clj) checks that `chosen` has effect `:measure`, foreground lifecycle `:testing` and background effect `:forecast`. The reverse pair is incompatible. The output remains a transition. A caller applies the combinator once per pair of primitive transitions. It represents one background effect, so applying it to an already paired foreground would replace the earlier background field.

[actor:delivery](../observatory/coordination.lain) preserves an ordinary transition. Given a background completion it changes only the lifecycle to `:remember`. Applying the same delivery policy twice is equivalent to applying it once. [schedule:idle](../observatory/scheduling.lain) permits recovery if there is no ready work, there are no new checks to issue and every in-flight operation is a background operation. For the [software repair application](../observatory/swe/README.md#planning-alongside-an-action), the policy allows a planner and one foreground action. The host gives the planner a fresh world and keeps mutable work on one actor's tree exclusive. These are functions over operations in the sense of SICP §1.3. The application supplies the compatibility rules.

### Choosing a pairing rule

[`actor:pair-by`](../observatory/pairing.lain) takes a responder, a table of binary networks and a fallback binary network. The resulting continuation looks up the original companion action, asks the responder to admit it against the current state and combines it with the foreground transition. It can reuse networks built by `actor:alongside`. Rules remain callable in Lain until the request arrives.

```scheme
(define allowed (actor:alongside (data:vector :announce) (data:vector :measure)))
(define never (actor:alongside (data:vector) (data:vector)))
(define announce (network [s input] (actor:step (data:get s :permission) :remember)))
(define choose-pair (actor:pair-by announce (actor:rule :alert allowed) never))
```

In the [executable law](../observatory/test.clj), an alert with permission to announce preserves all fields of the measurement and adds `:background :announce`. A different permission on the next invocation denies the same pair. A different action returning the same effect uses the fallback. Replacing the rule at the same key with `actor:combine` replaces its behavior. This uses higher-order operations and closure under composition as in SICP §§1.3 and 2.2.4, with dispatch by name as in Software Design for Flexibility, chapter 3.

The [software repair rules](../observatory/swe/pairs.lain) distinguish sharing while working from yielding with a final report. Either can produce a finding. Only the former leaves the foreground action in charge of the next turn. A finding supplies context. A verifier still has to establish the goal.

## Waiting for evidence

[schedule:await](../observatory/scheduling.lain) combines pending observations, new checks and alternatives waiting on a prerequisite. It removes alternatives with a recorded refutation, allowing their repairs to proceed immediately. Supplying an empty vector of prerequisites recovers `schedule:checking`.

`(schedule:select-after offers phase checking waiting slots)` defers a continuation when its subject is being checked or its actor is waiting on a result. The remaining offers compete in the original stable priority order. With an empty vector of waiting actors this is `schedule:select`. The [independent effects test](../observatory/test.clj) holds one forecast by actor and a survey by subject while calibration proceeds.

The [SWE controller](../observatory/swe/pairs.lain) composes `actor:alongside` a second way. A clean-base check can accompany an edit, adoption or trial group. The result uses `actor:delivery` to preserve its evidence without waking a second continuation. The check still gates the proof. Only a separate verified patch can finish the search.

## Bounded waiting

[schedule:grace](../observatory/scheduling.lain) takes a duration in milliseconds and returns a function from (needed, provider, board) to an optional wait policy. The board supplies a vector of active roles and a clock. This is a higher-order parameter as in SICP §1.3. The application chooses which prerequisite matters and which role might supply it.

```scheme
(define window (schedule:grace 50))
(define pending (window missing "sensor" board))
(define updated (data:put history :grace pending))
(define decision (schedule:resume offers :open checking waiting 5 updated))
```

Changing the final argument from `history` to `updated` leaves the offer interface and priorities intact. When a prerequisite is missing and its provider is active, a dated subject can wait until its first observation plus the window. A provider never waits on itself. An existing check or unsatisfied helper condition takes precedence. Expiry returns the offer to ordinary ranking. A missing clock, an absent provider or a zero window disables this policy.

`schedule:route` turns a placement rule into a reducer. The rule takes the accumulated groups, one ranked offer, a Boolean hold and the current history. It returns the next groups under `:done`. These rules share the same interface.

```scheme
(define schedule:classify (schedule:route schedule:place))
(define schedule:classify-timed (schedule:route schedule:place-timed))
```

Declare `schedule:reducers` in the machine. The timer rule adds the earliest alarm to the accumulator, then calls the ordinary placement rule. The two reducers give the same result for independent work and offers already held by a check. [Tests](../observatory/test.clj) compare their complete results in both cases. Both keep the input order within a priority.

`schedule:earlier` combines absolute wake-up times. On nonnegative times it is associative, commutative and idempotent with identity zero. The [survey example](../observatory/test.clj) starts a forecast at 10 ms and a survey at 30 ms. At 40 ms the first alarm is 60 ms in either input order. At 60 ms the forecast can continue and the next alarm is 80 ms. At 80 ms no timer remains. An independent actor can proceed throughout. The [SWE instance](../observatory/swe/README.md#waiting-for-a-missing-probe) uses the same fold for a patch and a missing regression.

## Conditional checks

A decision is an immutable record containing selected work. A preview rule reduces a decision to another decision with the same interface. Each rule can attach a group of checks that depends on a pending observation. Another rule can consume the result. The first matching rule wins. This is the closure principle of SICP §2.2.4 applied to scheduling. The independent inputs follow SICP §3.3.5. Either measurement may arrive last.

| [Scheduling network](../observatory/scheduling.lain) | Signature and behavior |
|---|---|
| `schedule:capacity` | Slot count and two ordered offer vectors → selected prefix and a flag indicating that offers remain |
| `schedule:preview` | Operation name → reducer over the current decision, board and available tool count |
| `schedule:anticipate` | Operation name, ordering function and maximum group width → reducer with the same contract |
| `schedule:condition` | Ruling and outstanding flag → ruling with an instruction to admit or discard the dependent result when there is one |

The board carries current alternatives, tests already running and outstanding previews. Each prerequisite names its operation and test identity. The reducer considers running observations before newly selected ones and pairs the first match with the newest available alternative. An existing selection, an occupied slot, an absent candidate or a missing prerequisite leaves the decision unchanged. Applying the same rule twice cannot add another check. Reversing two different matching rules can change which one runs.

Instead of returning the original decision immediately, [the SWE application](../observatory/swe/frontier.lain) applies one rule while a regression is pending. A calibration task can use two in sequence. Register both with the prepared query.

```scheme
(define calibrate (schedule:preview "calibration"))
(define survey (schedule:preview "survey"))
(define first-plan (query:when true calibrate slots work board))
(define decision (query:when true survey slots first-plan board))
```

In the [law checks](../observatory/test.clj), calibration claims the spare slot even when a survey is running. With just one slot needed for calibration the decision is unchanged. With no calibration, the survey's dependent measurement can run. Both rules return a plan. The [driver](../observatory/swe/explore.py) executes it against isolated copies. A completed result stays outside the evidence and learning tables until its own prerequisite is accepted. An inconclusive or rejected prerequisite discards even a successful dependent result.

### Competing measurements

`schedule:anticipate` takes the order of experiments as a higher-order parameter, as in SICP §1.3. Supply a function from a vector of alternative IDs to a permutation of that vector. Names, pending tests, selected tools and available capacity arrive at each call. Order and width can change by replacing the rule in Lain.

```scheme
(define oldest (network [xs] xs))
(define latest (network [xs] (data:reverse xs)))
(define thermometer (schedule:anticipate "calibration" oldest 2))
(define gauge (schedule:anticipate "survey" latest 3))
```

In the [measurement test](../observatory/test.clj) the alternatives are A, B, C and D. The first rule schedules A and B against the calibration. The gauge receives that decision unchanged. On its own the gauge selects D, C and B. When C is already running on the survey, the next application selects D and B if there is room. One remaining slot selects D. Even a recently completed C counts toward the width until the prerequisite settles.

The board supplies `:previews` for pending prerequisite identities and `:provisional` for the alternative IDs already attached. The group stays on the same prerequisite between decisions. A board without `:provisional` uses the single-check rule. The [SWE instance](../observatory/swe/preview.lain) orders the newest alternatives first. The [effect boundary](../observatory/swe/explore.py) checks identities and capacity, holds provisional results, and publishes admitted observations in their arrival order. The [replay check](../observatory/swe/policy_replay.py) reconstructs those identities and rejects reordered launches.

[`schedule:batch`](../observatory/preview.lain) has the same ports as `schedule:anticipate`. It prepares a single network and selects data within it as the board changes. The ordering function must accept an empty vector. The measurement tests exercise both implementations with the same observations, alternative orders, widths and remaining tool slots.

### Assigning tool jobs in Lain

[`schedule:using`](../observatory/strategies.lain) has type Job × Label → Job. It preserves the job's identity, inputs, output and brief. Applying it again replaces only the label. The [inspection plan](../observatory/fixtures/inspect.lain) takes the constructor as a parameter. A caller can use either of these expressions with the same dependency graph.

```scheme
(race (network [task label] task))
(race schedule:using)
```

This uses higher-order parameters and closure under composition as in SICP §1.3 and §2.2.4. The [weather station test](../observatory/test.clj) wires the forecast to the survey before the instrument is known. A later tell on `receipt0` chooses a cup or sonic anemometer in separate child situations. The parent stays pending and neither child's observation can establish the other's result.

[`actor:assign`](../observatory/assignments.lain) maps a group admission reducer to another reducer. It preserves a denial and leaves a group with no bindings unchanged. Each selected label needs its own grant and sufficient capacity. The [SWE application](../observatory/swe/assign.lain) publishes one measured result and closes the leaf. An agent can choose the constructor itself in a [later experiment](../observatory/fixtures/choose-work.lain) using observations from both kinds of job.

[`schedule:before`](../observatory/before.lain) has type (board predicate, preparation reducer, dispatch stage) → dispatch stage. On a miss the next stage gets the original board. On a hit it gets the prepared board. Register the dispatch as a separate pure query stage and the preparation in `:reducers`. The [SWE predicate](../observatory/swe/inherit.lain) checks that the board has an inbox, a candidate, a requirement and a parent continuation without its own subject. The [preparation](../observatory/settlement.lain) associates a settled parent with the latest eligible patch from its children while preserving offer order. A matching explicit wake event takes precedence. Ordinary verification determines whether to hold the parent.

```scheme
(define swe:screened (schedule:screen swe:assign swe:repair-window? swe:repair-window))
(define swe:ready (schedule:before swe:can-inherit? swe:inherit-child swe:screened))
```

In the [measurement test](../observatory/test.clj), a survey reports east and then west. West wins unless only east is eligible. An old reading, an unrelated station or a fresh warning cannot supply a new subject. The board without an inbox activates zero reducers. With a matching entry the query activates the preparation once and the parent rule once.

### Restricting child jobs to granted operations

[`actor:require-tools`](../observatory/grants.lain) takes a predicate on the current event and an admission reducer. It returns another reducer. On a restricted proposal the item needs a `:grants` field. On the compiled group the number of bindings must equal the number of jobs in `:budget :units`. A missing proposal grant returns `:capacity`. A partial assignment returns `:unbound`. In other cases the wrapped reducer decides. Compose it with [`actor:assign`](../observatory/assignments.lain) to check distinct labels, membership and available capacity.

The [SWE application](../observatory/swe/granted.lain) applies this rule to its sole solver. Presentation of a label grants no access to the command text in a planner. The [effect boundary](../observatory/swe/explore.py) validates the submitted label table, freezes the seed, checks the physical limits and executes selected labels once. [Examples and tests](../observatory/test.clj) exercise restricted and unrestricted events against the same prepared query.

### Resuming an agent-authored Lain network

A briefing maps (offer, state) to a packet. [`actor:resume-with`](../observatory/on-wake.lain) maps (briefing, permission predicate) to another briefing. The permission predicate sees the offer, packet and current state. A separate `on-wake` network has type (observations, budget) → reply. The original source, situations and score function remain lexical bindings. This follows the higher-order procedures of SICP §1.3 and the closure principle of §2.2.4.

| Operation | Contract | Observable law |
|---|---|---|
| `actor:with-continuation` | Admission reducer → admission reducer | Preserve ordinary admission. Reject a saved callback paired with a foreground action that already owns the next turn. |
| `actor:resume-with` | (Briefing, permission predicate) → briefing | A denial preserves the packet. Permission and a saved network with a wake signal request one invocation. Permission alone offers the facility to the agent. |
| [`event:race-by`](../observatory/history.lain) | Observations → (incumbent, challenger, scorer, margin) → choice | Apply the same scorer to each situation and the same rows. It selects event IDs. Only a strictly earlier challenger outside the margin wins. A tie or missing observation preserves the incumbent. |
| `strategy:continue` and `strategy:adopt` | (Jobs, wake rule) → reply and (reply, choice) → reply | Adoption preserves jobs and the wake rule, adding the chosen situation and input references. |
| [`strategy:then`](../observatory/history.lain) | (Reply, (events, budget) → reply) → reply | Preserve the current jobs, watch and retained strategy. Bind the next network in the current lexical scope. Only an admitted wake from this group can invoke it. |

The [SWE composition](../observatory/swe/resume.lain) changes the briefing supplied to the same fold. The role and signal come from Lain dispatch. The [worker](../observatory/worker.clj) supplies bounded observations to the network in the child world. The returned job graph goes through the usual admission, grant and proof checks.

```scheme
;; Before
(define swe:attach (feed:attach swe:experiment-brief))
;; With an optional continuation
(define swe:attach (feed:attach (actor:resume-with swe:experiment-brief swe:room-for-plan?)))
```

In the [survey test](../observatory/test.clj), the original station stays east even when a fresh budget names the west station. The new instrument count still changes whether a gauge is used. Rebuilding the original frame gives the same answer. The [first-report plan](../observatory/fixtures/continue-first.lain) reacts to a tool while its peer is running. The [comparison plan](../observatory/fixtures/continue-work.lain) waits for both reports and changes assignments when their order reverses. A [spent grant](../observatory/swe/test_explore.py) cannot launch a second job. The handler can [keep watching](#continuing-a-watch) an existing job without spending another grant.

When a handler lacks the evidence to proceed it can return [`strategy:yield`](../observatory/history.lain). This is the terminal value `{:plan []}`. Only a resumed exploratory handler can return this value. A terminal return may include a learned revision with its citations. It ends the watch. The worker reports whether the original declaration was still present. Both reuse and reconstruction are valid. The [validator](../observatory/swe/graph.clj) requires a nonempty group on initial submission. The [single-author example](../observatory/fixtures/solo.lain) branches on the actual source of a refutation and the remaining trial budget before spending the last grant.

### Responding to successive observations

The [range example](../observatory/fixtures/chain.lain) uses the first wake to test a proposed adjustment and the second to react to its refutation. A nested network can close over an event view or a Situation as well as a scalar. Its new arguments reflect the latest evidence and remaining resources.

```scheme
(define on-wake
  (network [reports resources]
    (define diagnosis (inspect reports))
    (define reconsider
      (network [evidence budget]
        (choose-repair diagnosis evidence budget)))
    (strategy:then (strategy:continue candidate (data:vector "refutation"))
                   reconsider)))
```

Here `inspect`, `candidate` and `choose-repair` are application bindings. Each invocation may install another handler with `strategy:then`. Omitting it ends the chain. A new handler replaces the previous one. Composing with `strategy:adopt` keeps the handler and the cited event IDs. Settlement or a deadline can wake a handler without matching evidence, so check the incoming events before issuing a repair.

The [worker](../observatory/worker.clj) retains the reply in its own Lain world. The following invocation reads the handler from that cell. On eviction it replays the source with the original strategy and each preceding observation packet in order. The [weather test](../observatory/test.clj) checks that the original scale, first instrument reading and latest input all contribute, including after reconstruction. Replacing the intermediate reading invalidates the checkpoint. Each new job still consumes capacity. Each operation grant can be spent only once across the chain.

### Scheduling callbacks independently of model slots

| Network | Contract |
|---|---|
| [`actor:charge-requests`](../observatory/capacity.lain) | Given ranked offers with briefing packets and a model slot count, keep every invocation plus the leading model requests that fit. Preserve their order. |
| `actor:meter` | Compose a delivery network with a charging rule. Apply the rule to the selected packets using the original model capacity. |
| `actor:independent` | Compose a dispatch stage and a metered delivery stage. If necessary, consider the complete ranked queue before charging. A final decision, withdrawal or verified winner passes through unchanged. |
| [`actor:when-crowded`](../observatory/congestion.lain) | Bind the ordinary and crowded stages and select one when the board is available. The crowded stage requires more offers than model slots and at least one saved continuation. |
| `schedule:before-by` | Prepare the board under the same condition as `schedule:before`, then choose the next stage from that board. Register both stages on the query and the preparation rule in `:reducers`. |
| [`schedule:invoke`](../observatory/invoke.lain) | Turn a registered assignment reducer into a unary network. Pass its argument through a singleton fold. The reducer shares an installed query across calls, with fresh inputs each time. |

The [SWE controller](../observatory/swe/shared.lain) uses the existing decision and admission networks on both paths. Only a selected `:invoke` packet can use the independent planner. An offer carrying a saved reference can still ask the agent for a fallback. That request needs a model slot. Unselected offers remain queued without spending grants. The [late model capacity test](../observatory/test.clj) connects two callbacks, two regular requests and one fallback before filling the capacity input in sibling situations.

The capacity and stage networks bind their scratch cells with `let-cell`. A caller may use the same names, including `internal` and `saved`, in the surrounding session. Those bindings keep their own values when the slot count changes. With ranked requests A, B, C, D and E, suppose B and D invoke saved networks and C is a fallback. Zero free slots select B and D. One free slot selects A, B and D. Two select A through D.

### Choosing between a saved network and an agent

Use the [timed follow-up](../observatory/history.lain) when a correction might save a slow request. In the example above, change the last expression to

```scheme
(strategy:then-if-faster (strategy:continue candidate (data:vector "refutation"))
                         reconsider 250)
```

The margin is an integer from 0 to 7,200,000 ms. It may depend on the current research budget or results in sibling situations. The handler stays live in the child world. When this group wakes its author, the [scheduler](../observatory/latency.lain) can compare two intervals that have now ended.

| Input | Meaning |
|---|---|
| `:split-ms` | From submitting the callback that installed this handler through accepting its plan, including queueing and admission. |
| `:reply-ms` | From this author's latest model request to the poll that collected its response. Includes delays in collecting a ready reply. |
| `:margin-ms` | Additional lead requested by the author, for costs such as launching another job. |

`(actor:budgeted allowed? prefer?)` composes a permission predicate over the offer, packet and state with a preference over these observations. [Edition 20](../observatory/swe/adaptive.lain) uses `actor:cheaper?`. It invokes the saved handler only when the current packet allows a split and the last callback plus the margin took strictly less time than the last reply. Otherwise the agent receives the evidence and can decide anew. An ordinary `strategy:then` needs no timing sample. Existing limits on splits still apply.

The [survey test](../observatory/test.clj) wires two different preferences before either clock is supplied and varies the clocks in sibling worlds. The [repair test](../observatory/swe/test_chain.py) changes the reply delay with identical Lain source. These clocks describe earlier work. A larger repair or a faster response can reverse the advantage on the next turn.

### Deferring a repair

A dispatch network takes a step and returns either a completed decision or a continuation carrying a decision for a briefing. [`schedule:assignment`](../observatory/window.lain) adapts a dispatch network to a fold reducer. `schedule:screen` combines that reducer, an applicability predicate on the step and a reducer on the board to produce another dispatch network. The closed interface lets an application wrap the result again (SICP §1.3 and §2.2.4).

```scheme
(define swe:hold-repair (schedule:hold-for 1500))
(define swe:repair-window (schedule:window swe:hold-repair))
(define swe:assign (schedule:assignment swe:available))
(define swe:ready (schedule:screen swe:assign swe:repair-window? swe:repair-window))
```

The [current application](../observatory/swe/conditional.lain) uses the conditional assignment above and registers each reducer in the machine. The [guard](../observatory/swe/repair.lain) sees the current step. The window selects the first alternative that has passed or started every check, with at least one check still pending. Missing, duplicate, failed or inconclusive results cannot qualify. Each eligible repair has its own deadline anchored to the first published refutation of its subject. Changing alternatives cannot extend that deadline. Offers with a watch keep their own wake rule.

The screen removes held offers before allocation, preserving the order of the rest. The allocator runs once at its own lexical checkpoint. The screen keeps any earlier alarm and leaves winners and withdrawals unchanged. With no holds the decision is unchanged. The [fleet test](../observatory/test.clj) gives the freed slot to charging while a bus is under evaluation. Two refutations at 20 and 32 ms with a 40 ms allowance release the route repair at 60 ms. The same test exercises both a direct decision and a continuation.

### Closing a goal on the last check

[`conclude:when`](../observatory/conclusion.lain) takes a unary judgment network and a readiness predicate on the same state. It returns another unary judgment network. This is higher-order composition (SICP §1.3) with the same input and output convention for a primitive or a combination (SICP §2.2.4). Both functions remain Lain values. An application can change readiness without changing the verifier or serializing its closure.

```scheme
(define swe:verdict (conclude:when swe:judge swe:can-finish?))
```

The judge returns a terminal record with a ruling in `:done`. A positive ruling can gain a `:winner` field. The wrapper preserves all other fields. An ordinary judgment without `:coverage` is unchanged. The application supplies a distinct list of requirements, the list of pending prerequisites and one row per dispatched check of the candidate. The current row still says `"pending"`. Its experiment and test must match the event. When all other requirements have passed on that candidate and no prerequisite is outstanding, an accepting judge and a true readiness predicate select the candidate.

The [SWE predicate](../observatory/swe/verdict.lain) requires an open edit and a closed reproduction port. A result cannot settle a different edit. A queued guard postpones the decision even when all known checks passed. The [OpenSession tests](../tests/live_test.clj) vary the ports, coverage, verdict and experiment independently. The [driver tests](../observatory/swe/test_explore.py) cover both arrival orders, guard admission and selective repair.

## Delayed resource reservation

The [team constructor](../observatory/teams.lain) produces a record of members, proof owners and limits. `schedule:reserve` takes a delay in milliseconds and returns a function of type (team, allowance) → team. Its result has the same interface as the input. This is a higher-order parameter as in SICP §1.3. The application supplies the delay.

```scheme
(define reserve (schedule:reserve 1000))
(define selected (schedule:configure limit solo parallel))
(define configured (reserve selected allowance))
```

Where the caller previously returned `selected`, it now returns `configured`. The only field set is `:reserve-after-ms` in the limits. Zero disables startup. The team must have room for a new actor, a free process allowance and positive idle capacity. Reapplying the same rule with the same allowance is idempotent. A later rule replaces the previous delay. The [fleet example](../observatory/test.clj) expects 750 ms for a surveyor with room for two helpers and zero for a full team or a zero allowance. It also checks repeated application. [SWE](../observatory/swe/README.md#starting-a-sandbox-while-waiting-for-a-model) supplies the outstanding calls. Process creation and cleanup remain host effects. Only a planning request supplies source and starts a fresh world.

### Making room for tools

[`schedule:room-for-tools`](../observatory/tool-room.lain) takes a graph size and returns a transformation from a team to a team. When the supplied size exceeds the current actor limit it sets that limit and preserves the previous author limit. A team with no explicit author limit starts with as many authors as its original actor limit. A smaller or equal size leaves the team intact. Increasing the size twice keeps the initial author limit. The constructor leaves the members, owners, model slots and tool slots unchanged.

```scheme
(define expand (schedule:room-for-tools graph-size))
(define reserve (schedule:preload (schedule:reserve 750)))
(define selected (reserve (expand survey-team) allowance))
```

In the [survey example](../observatory/test.clj) the team has one member and one actor slot. After the limit arrives, three graph actors fit while only one can reason. Applying the reservation before expansion would see a full team. After expansion a positive allowance enables the 750 ms timer. A sibling situation with no allowance has the same graph capacity and no timer. Applying the wrapper again with allowance zero clears a previously active preparation flag. `let-cell` keeps `selected`, `limits` and other intermediate cells separate from identically named caller bindings in one OpenSession.

The [current SWE composition](../observatory/swe/prepare-team.lain) first expands the team and then applies its reservation policy. A [separate admission rule](../observatory/swe/granted.lain) enforces which jobs are allowed for a lone author. Team construction itself launches no effects.

### Preparing a library during a reservation

The [preparation combinator](../observatory/preparation.lain) maps a reservation rule to a reservation rule. Both have type (team, allowance) → team. As with the higher-order procedures of SICP §1.3, the caller can substitute the compound at the same port. The [SWE caller](../observatory/swe/reserve.lain) changes one definition.

```scheme
;; Previously
(define swe:reserve (schedule:reserve 1000))
;; With preparation
(define swe:reserve (schedule:preload (schedule:reserve 1000)))
```

The inner rule determines eligibility and sets the delay. The wrapper preserves that delay. With a positive timer it sets `:prepare-planner` in the limits. A disabled timer still disables reservation. Applying the wrapper twice produces the same team as applying it once. The [fleet test](../observatory/test.clj) checks these laws with an allowed surveyor, no allowance, a full team and zero idle processes.

The [reservation primitive](../observatory/isolate.clj) starts a credential-free process. The [worker](../observatory/worker.clj) may load the standard strategy library while the issuer waits. Agent source, prior situations, evidence and budget are unavailable until actual submission. A later plan cannot resolve the previous plan's private bindings. A saved continuation can reuse its own declaration under the conditions above. The first request consumes the readiness signal under the ordinary timeout. Releasing an unused reservation needs no planning request.

## Conditions for another turn

A rule has type event kind → boolean. [`wake:on`](../observatory/strategies.lain) takes a kind and returns a rule. `wake:either` and `wake:both` each take two rules and return a rule. Both predicates see the same event. They combine their answers with disjunction or conjunction, following the fan-out and join example in *Software Design for Flexibility* §2.1. A compound rule is a higher-order parameter as in SICP §1.3.

```scheme
(define finding (wake:on "finding"))
(define alert (wake:either finding (wake:on "refutation")))
(define narrowed (wake:both alert finding))
(define wake-on (wake:project (wake:either narrowed narrowed)))
```

`wake:project` maps a rule to the matching names in vocabulary order. The [conditional resumption test](../observatory/test.clj) observes exactly `["finding", "refutation"]` for `alert` and `["finding"]` for the final expression. A disjunction implemented by concatenating matches would duplicate the finding. An intersection implemented by disjunction would keep the refutation.

The [scheduler](../observatory/scheduling.lain) extends `(schedule:select-after offers phase checking waiting slots)` to `(schedule:resume offers phase checking waiting slots history)`. Existing offers without a watch keep their original ordering. A watch consists of a group of roles, a fact count at creation and allowed names. `schedule:signal` returns the newest matching evidence, settlement of the whole group, or a wait. The test reuses the same observation twice, checks that an unrelated finding and an old finding leave the parent asleep, and keeps independent work eligible. A child experiment can supply the finding. No reads consume evidence.

The [application](../observatory/swe/README.md#resuming-a-parent-after-delegation) attaches that evidence to the next admitted turn. Compiling a new rule can still cost more than an avoided request. Host services isolate the authored source and deliver observations. A rule can influence when an agent is called and cannot discharge a proof obligation.

### Waiting for an observed outcome

A watch describes which observations can release a continuation. A plain watch and a refined watch have the same type. This follows closure in SICP §2.2.4. The [planner combinators](../observatory/strategies.lain) construct the watch in Lain. Their arguments may settle in different child situations. The [notice rule](../observatory/notice.lain) supplies the observation stream only when the scheduler considers an offer.

| Network | Signature | Law |
|---|---|---|
| `wake:events` | [Kind] → Watch | No restriction beyond the supplied kinds |
| `wake:matching` | Pattern × Watch → Watch | Replace the pattern and preserve kinds and deadline |
| `wake:bounded` | Milliseconds × Helper × Watch → Watch | Replace the deadline and preserve kinds and pattern |
| `wake:exit` | Integer → Watch | Select trials whose status equals this integer |
| `schedule:listen-for` | Job × [Sibling] × Watch → Job | Use the watch on the initial request, preserving hard dependencies and priority |

For a sensor report, a forecast can require a particular quality code. A second sensor can meet the same requirement. For a repository inspection, a failed endpoint assertion can authorize proposing a specific correction. A future adapter could expose an instrument's calibration state. The generic rule intersects a record pattern with the stream before choosing the newest match. An observation with a missing field cannot match a required field. The [SWE boundary](../observatory/swe/graph.clj) admits only one pattern, an integer exit on trials. It permits deadlines on a parent watch and ordinary sibling providers on a job.

```scheme
(define either (data:vector "sign" "edge"))
(define eager (schedule:listen fix either (data:vector "trial")))
(define diagnosis (wake:exit 1))
(define conditional (schedule:listen-for fix either diagnosis))
(define wake-on (wake:bounded 1500 "edge" diagnosis))
```

In the [law checks](../observatory/test.clj), a new status 1 leaves the last status 0 available to a second observer. A status 2 predating the watch releases neither. Changing the code after wiring the graph changes the selected event in a separate situation. The outer pattern wins, and applying it before or after a deadline yields the same condition. A match at the deadline takes precedence over withdrawal. The [Git cases](../observatory/swe/test_outcomes.py) check actual activation counts and the fallback to a reasoning agent when all trials settle without the requested result.

### Choosing work after a report

A [route](../observatory/history.lain) is a network from an ordered event sequence and a budget to a job graph. An [observation view](#ordering-an-observation-view) selects the rows that matter. As in SICP §1.3, the selection and both alternatives are procedure arguments. Following the closure principle of §2.2.4, a whole route can occupy either branch of another route.

| Constructor | Signature | Observable rule |
|---|---|---|
| `route:fixed` | Jobs → Route | Always return the given jobs |
| `route:when` | View × Route × Route → Route | Apply the first route for a nonempty selection, otherwise the second. Pass the original events and budget to the selected route. |
| `route:using` | View × Job × Label → Route | Bind a command on a match with positive trial budget. Otherwise pass the original job through. |
| `route:resume` | Route × Watch → Continuation | Return the selected jobs and the next watch to the scheduler |

The [explicit diagnosis](../observatory/fixtures/diagnose.lain) computes a predicate, chooses between two networks and calls `strategy:continue`. The [shorter version](../observatory/fixtures/route-trials.lain) uses the same view and job.

```scheme
(define repair (route:using matches correction "apply"))
(define on-wake (route:resume repair (data:vector "refutation")))
```

In the [weather example](../observatory/test.clj), an urgent wind warning takes priority over a forecast, even when both match. Ordinary wind with one trial available selects a forecast tool. Without that trial the same forecast job requests reasoning. The [Git example](../observatory/swe/test_outcomes.py) can finish before the other command returns. The command label still needs an unspent grant from the original author. Selecting a job confers no authority to run a new command or mark the goal verified.

### Starting a dependent job

The closed type is a job. A job describes a name, hard dependencies, owned ports and instructions. The [isolated planner library](../observatory/strategies.lain) provides the following operations.

| Constructor | Signature | Observable result |
|---|---|---|
| `schedule:by` | Job × (Phase → Rank) → Job | Replace scheduling priority |
| `schedule:upon` | Job × Sibling × (Event → Boolean) → Job | Replace the additional evidence condition |
| `schedule:upon-any` | Job × [Sibling] × (Event → Boolean) → Job | Replace the condition with alternative providers of the same evidence |

Each constructor updates one field of a Lain job record. Priority and evidence conditions commute. Nesting two of the same kind gives precedence to the outermost rule. This uses the closure principle of SICP §2.2.4 and the parameterized operation of §1.3. Composing a rule never submits work.

```scheme
(define forecast (job "forecast" (data:vector) (data:vector "prediction") "Predict rain"))
(define ready (wake:either (wake:on "finding") (wake:on "accepted")))
(define urgent (schedule:fixed 0))
(define left (schedule:by (schedule:upon forecast "survey" ready) urgent))
(define right (schedule:upon (schedule:by forecast urgent) "survey" ready))
```

In the [law checks](../observatory/test.clj) swapping the two wrappers must leave the entire isolated plan equal. Hard dependencies and rank all survive composition. The late-input case wires a forecast job and replaces an existing condition with `(wake:on receipt0)`. One situation supplies `"finding"`, the other `"accepted"`. Each observes only its own event. The parent stays pending and joining conflicting observations fails. Reconstructing the job from four fixed fields would silently erase an inner condition.

The original [editor](../observatory/fixtures/upon-report.lain) names `"mapper"` in its hard dependencies. The [rewrite](../observatory/fixtures/upon-finding.lain) moves that name to `(schedule:upon edit "mapper" early)`. A [reviewer](../observatory/fixtures/upon-proposal.lain) uses the same constructor to start on a proposal. A separate hard prerequisite still needs its own report. The host qualifies local identifiers and bounds the exported vocabulary. The live [signal network](../observatory/scheduling.lain) uses new observations at each admission decision. Its output enters [briefing selection](../observatory/swe/briefing.lain) before the model effect. The [tests](../observatory/swe/test_explore.py) cover release, fallback, withdrawal and replay of the consumed evidence.

### Alternative providers

The original call `(schedule:upon forecast "west" ready)` is now defined as `(schedule:upon-any forecast (data:vector "west") ready)`. To let the first useful reading from either of two stations release the job, supply both names. The result remains a job. This is the generalization by a parameter in SICP §1.3, with closure as in §2.2.4.

```scheme
(define reporters (data:vector "west" receipt1))
(define observation (wake:either (wake:on "finding") (wake:on "accepted")))
(define publish (schedule:by (schedule:upon-any forecast reporters observation) urgent))
```

In the [law checks](../observatory/test.clj) the second name and predicate can arrive independently. The unbound parent remains pending while separate situations bind a different station. A one-element list must produce the same isolated plan as `schedule:upon`. Repeating a provider, pairing it with itself as a hard prerequisite, naming a foreign job or forming a cycle fails validation. As before, only a finite projection crosses the [isolated boundary](../observatory/worker.clj).

The [scheduler](../observatory/scheduling.lain) checks ordinary prerequisites first. A matching observation from any provider or its child since the split suffices. If several have arrived, the newest wins. Reversing the provider names leaves evidence selection unchanged. Without a match the job waits for all surviving reports, delivered in declaration order. The [briefing](../observatory/swe/briefing.lain) places the triggering observation first. Verification still requires the ordinary proof.

[`actor:withdraw-with-alternatives`](../observatory/providers.lain) maps a target and topologically ordered dependency graph to removed jobs and changed subscriptions. The fold propagates loss of required inputs. A surviving provider preserves the waiting job and its downstream work. If the last provider disappears, the loss propagates again. A job that has already consumed evidence no longer depends on the supplier's continued activity. In the forecast test, losing the western station preserves the eastern route to publication. Losing calibration removes both forecast and broadcast even with two stations. [SWE checks](../observatory/swe/test_explore.py) exercise the same behavior and reject a replay that substitutes a withdrawn supplier.

### Bounded delegation

`wake:within` takes milliseconds, a helper name and an event predicate. It accepts the same higher-order argument as `wake:project` (SICP §1.3). The result carries the projected event names, the limit and the name. For example, `(wake:within 50 "survey" alert)` accepts the same two kinds as `alert`. The caller binds the group, the acceptance time and the evidence boundary.

The [scheduler](../observatory/scheduling.lain) uses the timer as the fallback for the same evidence selection. A matching fact overrides that fallback. A completed group produces settlement. Before expiry the timer contributes an absolute alarm to `schedule:earlier`. At expiry a still-open target can produce a withdrawal instruction independent of the number of free slots. The caller applies the dependency closure, records retired roles and asks for a fresh decision. A retired target cannot generate a second withdrawal.

The [forecast test](../observatory/test.clj) gives a survey 50 ms starting at 20 ms. At 69 ms independent work proceeds. At 70 ms the scheduler requests withdrawal with zero free slots, unless a finding has arrived. The [SWE example](../observatory/swe/README.md#setting-a-helper-deadline) adds the verification gate and an agent-authored revision of the limit.

## Comparing strategies on observed events

An event predicate maps an observation to a Boolean. [`event:from` and `event:kind`](../observatory/history.lain) make predicates from a source or a kind. [`wake:both` and `wake:either`](../observatory/strategies.lain) combine them. The result is another predicate, so an agent can nest the rules or leave a parameter open until the surrounding situation supplies it. This uses higher-order parameters and closure as in SICP §1.3 and §2.2.4.

```clojure
(define reading (event:kind "rain"))
(define coast (wake:both reading (event:from "coast")))
(define hill (wake:both reading (event:from "hill")))
(define either-station (wake:either coast hill))
(define earliest (event:first either-station strategy:events))
```

`event:first` returns the first matching ID, or `:none`. The ID refers to the same observation in each world. The [weather test](../observatory/test.clj) wires the rule with an unresolved station. Two child situations bind it differently. The parent stays pending.

The [briefing views](../observatory/feedback.lain) also work in a child with a timeline. A view takes ordered observations and returns ordered observations. Keep the view and its parameters in Lain until the experiment asks for an event ID.

```clojure
(define local (feed:matching (data:record :source station)))
(define rain-only (feed:matching (data:record :kind "rain")))
(define local-rain (feed:then local rain-only))
(define preferred (feed:combine local-rain rain-only))
(define selected (event:via preferred strategy:events))
```

`feed:then` applies the second view to the first result. `feed:combine` sends the same rows to both views and keeps the first occurrence of each row, left before right. This is the fan-out and join of SDF §2.1. Here the local station wins whenever it reports rain. Only when it has no rain report does another station supply the ID. `event:via` returns the first ID in the resulting order, or `:none` for an empty result. With a single filter and no reordering, it agrees with `event:first` on the equivalent predicate.

For a known event vocabulary, `(schedule:listen job providers (data:vector "finding"))` gives the same job as `(schedule:upon-any job providers (wake:on "finding"))`. Providers may still depend on an unresolved cell. `wake:project` wires the eight known names independently and gathers matches in declaration order. `wake:select` also handles a dynamic vocabulary. The [projection tests](../observatory/test.clj) check both implementations at the same ports, as in SICP §3.3.4.

In a [timed split](../observatory/swe/README.md#learning-from-arrival-times), a situation can define an arbitrary predicate such as `ready`. Its sibling can replace that network. Given both situations, this expression compares their first matches.

```clojure
(define result (strategy:race-on strategy:prior challenger
  "(event:first ready strategy:events)" 100))
(define retain-strategy (data:get result :winner))
(define trial-inputs (data:get result :inputs))
```

The [network](../observatory/history.lain) evaluates the same expression once in each world and looks up both IDs in the common history. The challenger must improve the arrival time by more than the given margin in milliseconds. Ties and missing observations preserve the incumbent. If either ID is missing, the pair is empty. Otherwise the IDs stay in incumbent and challenger order. The selected situation can be revised again. The author sets the margin and must account for the cost of planning.

The [descendant example](../observatory/fixtures/refine-route.lain) sets the margin to `(data:get strategy:observations :last-split-ms)`. This measures a previous accepted split. It can guide a decision but cannot predict the cost of the next experiment. Unique, increasing IDs let `event:race` share one index of the common observations across the two lookups.

The [worker](../observatory/worker.clj) extends the unsampled OpenSession with the observations for this request. Only the strategy's bounded source history is inherited. A later plan reconstructs its worlds using its own selected observations. The parent receives a validated job graph, optional source history and optional event references. It never evaluates the proposed source in the proof session.

### Testing two policies on one observation

Use [`strategy:instrument`](../observatory/strategies.lain) inside an experimental situation. It installs a unary policy with fresh ports. A trial tells a scalar to a descendant of that situation, leaving the original input open. Its observation carries the descendant under `:situation`. This lets a result include further instrumented networks alongside ordinary values.

```clojure
(define station (strategy:fork strategy:prior
  "(define sensor (strategy:instrument (network [wind]
     (data:record :cost wind :forecast
       (strategy:instrument (network [bias] (+ wind bias)))))))"))
(define rival (strategy:revise station "sensor"
  "(strategy:instrument (network [wind]
     (data:record :cost 5 :forecast
       (strategy:instrument (network [bias] (- wind bias))))))"))
(define cheaper (strategy:compare "sensor"
  (network [b a] (< (data:get b :cost) (data:get a :cost)))))
(define choice (cheaper station rival 9))
(define prediction (strategy:advance choice :forecast 2))
```

In this example the rival costs five against nine. The forecast consumes the later bias in the measured child and returns seven under `:value`. A second `strategy:advance` on the same choice forks again with the original wind. Reading an arbitrary closure into the parent can leave its captured cells unresolved. Pass the instrument ports and use their owning situation instead.

* `(strategy:trial branch label sample)` observes one instrument. Check `:status` before using its value. `strategy:compare` gives the predicate the challenger and incumbent results in that order. A strict comparison keeps the incumbent on ties. A single ready result wins by default. If neither is ready, the result is `:none`.
* A choice carries the original source situation in `:winner` and the measured observation, including its value and situation. With two ready results, `:other` holds the alternative. Both choices stay local to the isolated planner.
* `((event:compare view :exit cheaper) station rival events)` samples the first row of the ordered view and records the same observation ID twice. Missing rows and missing fields return `:none`. Use a view restricted to the expected source and observation kind. The [event combinator](../observatory/history.lain) can also use another scalar field.
* Use `strategy:adopt` on the selected reply to retain the winning source history. Keep a remaining alternative in a `strategy:then` closure. The worker exports only the validated reply fields and portable source actions. A temporary tell, cell reference or error is never a proof.

The [weather and budget tests](../observatory/test.clj) check ready and pending choices, missing observations, recovery after rebuilding the worker state and a later zero budget. The [range example](../observatory/fixtures/contrast.lain) connects these operators to actual jobs.

### Learning across author replies

A saved handler can revise a policy in the situation that owns it. In this example, a closure in one city only affects the matching route.

```clojure
(define routes (strategy:fork strategy:prior
  "(define old-rule :none) (define may-use (network [option] true))"))
(define restricted
  (strategy:wrap routes "may-use" "old-rule"
    "(strategy:except old-rule (data:record :city 1 :bus 3))"))
(define permitted (strategy:measure restricted
  "(may-use (data:record :city 2 :bus 3 :day 1))"))
```

[`strategy:wrap`](../observatory/strategies.lain) rewrites the snapshot name to refer to the current rule, then rewrites the rule in that scope. Declare both names in the source situation. Wrapping the resulting situation again preserves the previous restrictions. The original situation stays available. `strategy:except` tests all fields in its pattern. The extra day field is immaterial here. The other city still returns true. Within the situation, `(strategy:select may-use options)` returns the first eligible proposal in order or `:none` when exhausted. The pattern, record and predicate remain Lain values.

Use [`strategy:learn`](../observatory/history.lain) as a saved handler to transfer the revised source to a fresh split. For example, a handler for the first route can be written as follows.

```clojure
(define on-wake
  (strategy:learn routes
    (feed:matching (data:record :source "north" :kind "refutation"))
    (network [current signal budget]
      (strategy:wrap current "may-use" "old-rule"
        "(strategy:except old-rule (data:record :city 1 :bus 3))"))))
```

The view receives the current observations. Its first matching row and the fresh budget go to the refinement. An empty view or a refinement returning `:none` yields without changing the prior rule. With a revision the handler returns control and includes the situation under `:retain` and the observation ID under `:basis`. The [worker](../observatory/worker.clj) exports only portable source actions for that situation. A later split can use `strategy:prior` directly. Initialize the rule once, when `(data:empty? (actions strategy:prior))` holds.

To act immediately, use `(strategy:learn-with routes view refine proceed)`. The network `(proceed updated signal budget)` can return a job plan, attach another handler with `strategy:then`, or yield. It should close over the updated situation when continuing recursively. This keeps future inputs open. The [repair example](../observatory/fixtures/remember.lain) checks the source of each failure and the remaining resources before using another grant. The [tests](../observatory/test.clj) include repeated restrictions and reconstruction on a fresh worker.

The [admission check](../observatory/swe/graph.clj) accepts a cited revision only from a resumed exploratory handler, with nonempty portable source and an ID from its current observations. A terminal return with a revision cannot also install another watch. A citation establishes which observation the handler selected. Only independent verification can establish that a proposed solution works.

### Learning from concurrent observations

When two checks can finish on the same scheduling turn, use [`strategy:learn-each`](../observatory/history.lain) to consume all relevant rows available in **this invocation**. It never waits for a second result. The enclosing watch decides when the invocation happens.

```clojure
(define failures
  (feed:then (feed:matching (data:record :kind "refutation"))
             (feed:one-per :source)))
(define on-wake
  (strategy:learn-each rules failures update-rule
    (network [updated selected budget]
      (if (or (= 0 (data:get budget :actors-left)) (= 0 (data:get budget :trials-left)))
        strategy:yield (try-combination updated)))))
```

The example above is the parallel case of the [two-edit network](../observatory/fixtures/combine.lain). The full network shares the same resource check between serial and parallel paths.

* The view determines order. Duplicated observation IDs are consumed once, keeping the first occurrence. The example view also retains only the first refutation per source. Choose a different view when one source can provide several independent observations.
* `(update-rule current signal budget)` can return a revised situation or `:none`. Each revision supplies the situation for the next row. Ignoring a row leaves the last revision intact and adds no citation.
* If at least one row contributed, `(proceed updated selected budget)` returns one reply for the whole revision. It can select another job, attach a continuation or yield. With no contributions the handler yields without changing the prior. The budget describes one invocation and is shared by the refinements.
* The worker retains the final source and cites just the contributing IDs under `:basis`. A single reference remains an integer. Multiple references form a distinct ordered vector of two to eight IDs. The source history still has a separate limit of 16 operations. Check available resources before adding more wrappers.

Select by source and context. A briefing can include earlier observations, including refutations of a prior plan. The serial case narrows its second view to the second job. A [reconstruction test](../observatory/test.clj) checks that the first job's rejection is applied only once. The same tests change the row order for a measurement policy and check the resulting arithmetic after a cold reconstruction.

### Continuing a watch

When the first observation is enough to act, a handler can start the next job immediately. When the best next action depends on a pending result, use [`strategy:await`](../observatory/history.lain) from an evidence callback. In the [parallel example](../observatory/fixtures/combine.lain), setting `wait-for-peer` to true changes the single-failure path to

```scheme
(strategy:await (data:vector peer) wake-on
  (after-failure updated feed:all try-combination))
```

`peer` is a local job name from the current watch. The new network closes over the policy revised by the first failure. It receives fresh resources and only the rows of the next briefing published **after dispatch of the current callback**. That includes observations published during planning. The watch selects when to invoke the handler. A briefing may include unrelated facts, so filter its rows by source and kind. It holds at most eight observations.

To keep earlier rows available or add work in the same reply, compose `(strategy:carry roles reply)` with a handler. The [weather test](../observatory/test.clj) starts a gauge while retaining one of two stations. Both can wake the next stage.

```scheme
(strategy:carry (data:vector peer)
  (strategy:then (strategy:continue (station "gauge")
    (wake:bounded 50 peer (wake:exit 0))) sample))
```

In this form the handler sees the whole selected briefing. Use `(event:after (data:get budget :observed-through) events)` for the fresh suffix. The event cursor belongs to the previous invocation. A new deadline begins on acceptance of the new plan. [Settlement](../observatory/settlement.lain) can still find the pending verification of an older trial. Fresh evidence takes precedence.

Only a wake with evidence can install a continued watch. Names must be distinct members of that immediate group. A nonempty event rule and another handler are required. The [boundary](../observatory/swe/review.py) binds names and the cursor to the original activation. A subscription alone allocates no job, spends no trial and restores no grant. A handler can still yield on missing evidence. The usual admission and history limits apply.

### Queuing a fallback on evidence

[`schedule:hedge`](../observatory/strategies.lain) takes a granted tool job, a vector of providers, a watch and an integer limit in milliseconds. It returns a job. `schedule:pace` takes that job and the name of an earlier observation to measure from. Both transform Lain records, preserving the operation, output and hard dependencies. The [forecast test](../observatory/test.clj) wires the job before the second station and wait limit are supplied in child situations.

```scheme
(define on-failure (wake:events (data:vector "refutation")))
(define fallback
  (schedule:hedge both (data:vector "endpoint" "order") on-failure 10000))
(define accepted
  (all-goals (all-goals endpoint-job order-job) (schedule:pace fallback "trial")))
```

The [reducer](../observatory/gates.lain) takes a view of observations whose subjects may still be under verification. The [SWE frontier](../observatory/swe/frontier.lain) passes a view of trial reports. An offer is considered only after its ordinary prerequisites finish. One or two distinct direct siblings can supply evidence. The first matching publication from each surviving sibling counts once. The clock starts on the first match, even if an ordinary prerequisite delays selection. Repeated polls never reset it.

* All surviving providers matched. Release the job immediately.
* A partial match reached its deadline. Release the job even while a competing verification is pending. With a zero limit the first match is sufficient.
* All surviving providers finished and their relevant checks settled. Release the job even with no matches.
* Otherwise hold the job. A partial match arms the earliest outstanding alarm.

With a sample, the wait is the lesser of the authored limit and the interval from that provider's first earlier sample to its first match. Without an earlier sample the full limit applies. The interval includes publication and scheduling latency. An alarm makes work eligible for selection. Capacity and verification still govern execution.

The [plan boundary](../observatory/swe/graph.clj) enforces an acyclic graph, disjoint hard and watched providers, a limit from 0 through 7,200,000 ms and the existing observation and exit filters. Admission consumes a grant, actor and trial even if the tool never starts. Only launch occupies a tool slot. [The example](../observatory/fixtures/hedge.lain) binds the limit to remaining time. [Offline controls](../observatory/swe/README.md#queuing-a-fallback-on-evidence) show both launch and cancellation.

## Screening competing hypotheses

[The Lain networks](../observatory/history.lain) let a single observation test an ordered vector of child situations. Keep that vector in the network so later inputs can still resolve pending bindings. A comparator takes a situation and an observation. Only `false` eliminates a candidate. A missing measurement or pending prediction is inconclusive.

```lain
(define port-of (network [row] (data:get probes (data:get row :source))))
(define screen (strategy:screen (strategy:expected port-of :exit)))
(define first-result (screen alternatives rows))
(define next-result (strategy:rescreen screen first-result fresh))
```

In the [worked example](../observatory/fixtures/diagnostics.lain), `probes` maps each diagnostic source to a binding name. Use `strategy:expected` for a prediction available by observing that binding. Use `strategy:predict` for a predicate built with `strategy:instrument`. It applies the new measurement to a disposable branch with `strategy:trial`. A custom comparator can do either.

`strategy:screen` uses each distinct observation ID once in view order. It tests every survivor against each remaining row, even when only one survives. The result holds the situations in `:remaining`, the IDs that eliminated at least one candidate in `:basis` and an ordered trace in `:screen`. On a later wake apply `event:after` to the timeline before selecting relevant observations. Give only that fresh selection to `strategy:rescreen`. It reuses the survivors and appends the new basis and trace. The caller decides when to wait, act, or yield.

`(strategy:report reply result)` optionally attaches the trace to a resumed reply. All cited IDs must still be visible. The [boundary](../observatory/swe/graph.clj) permits up to eight distinct observations and twelve starting alternatives. Each row has one entry for every situation remaining before the observation, in order. A value of 1 means agreement, 0 means inconclusive and −1 means conflict. This trace explains a decision. A separate verifier still has to accept a solution.

## Choosing the next measurement

The [question selectors](../observatory/strategies.lain) take a vector of hypotheses and an ordered menu. Choose measurements by the most hypotheses that could remain consistent after each answer. For instance, a split of four hypotheses into groups of two and two costs 2. A split of three and one costs 3. Every unknown prediction counts toward the worst case.

```lain
(define offers (data:vector "wide" "negative" "singleton"))
(define decision (probe:next hypotheses offers))
(define followup (probe:next (data:get screened :remaining) (data:get decision :unused)))
```

In this example each label names a declared prediction in each child situation. Use an open binding or `:none` for an unknown. The first call selects a question. Screen the answer when it arrives, then use the second call in a continuation. A selection does not authorize or launch work.

| Network | Meaning |
| --- | --- |
| `probe:next` | Use `probe:forecast` to observe each named scalar, then prefer the smallest worst case. |
| `(probe:choose predict prefer)` | Build a selector. The predictor receives a hypothesis and an offer. Return a scalar or `:none`. |
| `(probe:binary label left right prefer)` | Read one prediction record per situation at the named binding for this decision. Its keys are offers. Only the two distinct specified answers count as known. Use this when branches can compute a whole row together. |
| `(probe:rank cost-of prefer)` | Supply the survivor bound directly as `(cost-of pool offer)`. Skip bounds as large as the entire pool. |
| `probe:strongest` | Compare `(challenger cost incumbent prior-cost)` with strict preference for the smaller bound. A replacement can consider cost of execution, urgency or other limits. |

The reply gives the chosen offer in `:selected`, its bound in `:cost`, all distinct offers' bounds in `:costs` and the unselected offers in `:unused` in original order. Ties keep the earlier offer by default. If no offer guarantees any separation, `:selected` is `:none` and `:cost` is the current pool size. The caller can yield, request a new prediction or use a different policy. A custom forecast must reserve `:none` for uncertainty. Distinguish a missing forecast from a negative answer.

The [range example](../observatory/fixtures/questions.lain) uses `(probe:binary "readings" 0 1 probe:strongest)`. The first probe identifies which of two remaining tests could settle the question. The handler keeps the live situations for screening, revisiting only the survivors. The largest predicted group is a planning estimate. An omitted explanation can still invalidate a repair.

## Selecting checks to stop

A view has type `[Observation] → [Observation]` over an ordered collection of uniquely identified rows. [The view primitives](../observatory/feedback.lain) include identity, empty and pattern selection. Limiting a view and combining two views both yield views. In the combined output the first occurrence of an experiment takes precedence. This uses the fan-out and join example in *Software Design for Flexibility* §2.1.

[`schedule:release`](../observatory/scheduling.lain) takes a view and produces a pure reducer over a decision. A view can be replaced by a compound with no changes to the interpreter. This follows the parameterization in SICP §1.3. The reducer receives tool demand, the prior dispatch decision and the same observation board. It restricts input to pending checks of candidates already pruned by [proof search](../observatory/exploration.lain), applies the view, then projects the selected experiment identities. An empty selection preserves the decision. Working on another hypothesis or having a waiting tool is enough to wake the scheduler on release.

The old [frontier](../observatory/swe/frontier.lain) passed the conditional dispatch directly to delivery. Now it binds that dispatch to `proposed` and applies an optional reduction. The example uses the standard SWE choice. Register the reduction in the machine's reducers.

```clojure
(define swe:release (schedule:release feed:all))
(define decision
  (query:when prune swe:release (data:get allocation :waiting) proposed board))
```

[The fleet test](../observatory/test.clj) substitutes a preference for wheel checks followed by at most two pending checks.

```clojure
(define wheels (feed:matching (data:record :test "wheels")))
(define priority (feed:combine wheels (feed:limit 2 feed:all)))
(define release (schedule:release priority))
```

With pending experiments 3, 4 and 5 on the pruned fleet and only 4 checking wheels, the result must be `[4 3]`. A duplicate 4 would interrupt twice. Including experiment 1 from an unrelated alternative would disrupt independent work. Selecting before filtering would let that experiment consume the limit. No pruned candidates means the decision is unchanged.

The [effect boundary](../observatory/swe/explore.py) can signal a selected future and interrupt its active tool. It retains the reservation until completion is observed. [Local tests](../observatory/swe/test_explore.py) let a repair proceed in the remaining slots while a rejected check finishes. An abandoned observation cannot add another failure, support success or reduce the set of checks required on a future winner.

## Ordering an observation view

An [observation view](../observatory/feedback.lain) maps a sequence of distinct observations to a selection or permutation of the same observations. It preserves their identities. As in SICP §1.3, the procedure describing a selection is itself an argument. Following *Software Design for Flexibility* §2.1, the result of composition has the same calling convention.

| Constructor | Effect |
|---|---|
| `feed:then a b` | Apply view `a`, then apply `b` to its output |
| `feed:highest field` | Order by decreasing field value, preserving input order among ties |
| `feed:one-per field` | Keep the first observation of each distinct field value |
| `feed:combine a b` | Run both views on the original sequence and append new observations from `b` after `a` |

Use comparable weights and supply the grouping key on every row. For pure views, `feed:then` is associative with identity `feed:all`. Changing the order of the stages can change membership.

```clojure
(define high (feed:highest :weight))
(define once (feed:one-per :family))
(define best-per-family (feed:then high once))
(define rank-first-occurrences (feed:then once high))
```

In the [test](../observatory/test.clj), rows 1–4 have families red, blue, red, gold and weights 1, 2, 3, 2. The first pipeline keeps rows 3, 2, 4. The second keeps 2, 4, 1. Blue precedes gold in both because ties are stable. Both preserve the empty input. [The SWE application](../observatory/swe/briefing.lain) sorts by overlap before sorting by hits so that overlap breaks ties. It groups by file before combining a test view with an implementation view. An agent can receive a different order without repeating a source read or modifying the underlying observations.

## Selecting instructions in Lain

A [guide](../observatory/guide.lain) is an ordered sequence of conditional sections. `guide:section` makes a one-section guide from a name, a partial record and text. `guide:join` concatenates two guides. Grouping preserves order and the empty vector is a two-sided identity. `guide:reader` turns a guide into a network from a request packet to the applicable sections. The first matching entry for each name wins. Moving a fallback before its specialization can change the result.

```scheme
(define alert (guide:section "wind" (data:record :high true :active true) "Close intake"))
(define normal (guide:section "wind" (data:record :active true) "Observe only"))
(define select-text (guide:reader (guide:join alert normal)))
(define selected (select-text (data:record :active receipt0 :high receipt1)))
```

The [situation tests](../observatory/test.clj) leave the measurement open, then fork high and low outcomes. Arrival order preserves the answer. Reversing rule priority changes it. The [SWE guide](../observatory/swe/guide.lain) uses the same mechanism for overlapping split and revision instructions. `guide:with` maps a briefing network and reader to another briefing network. It preserves deferred work and leaves invocations of a saved network without a model guide. Each request gets a fresh selection after admission. Only the [transport boundary](../observatory/swe/briefings.py) joins the selected text and records its fingerprint.

## Selecting a response handler

A rule table maps event kinds to values. The [actor language](../observatory/coordination.lain) uses the same table operations for two types of value. A default is a transition with an effect and a next step. A handler is a unary Lain network from a reducer input to a record containing a completed transition. Its input has `:context`, the current situation or event context, `:item`, the particular request, and `:acc`, the default transition. The distinction lets us pass a rule as a value as in SICP §1.3 and resolve overlapping rules as in the generic handlers in *Software Design for Flexibility*, chapter 3.

| Operation | Contract |
|---|---|
| `actor:rule` | Name and value → table |
| `actor:combine` | Two tables of one type → table of that type. Rightmost binding wins |
| `actor:choose` | Table, name, fallback → value |
| `actor:respond` | Defaults, handler table, fallback → network from context and request to transition |
| `actor:handlers` | Handler table → distinct reducers for the query, including the identity used for empty selections |

Combining tables is associative with the empty table as identity. Ordering matters when two tables bind the same name. The chosen default can be a compound transition wired to a still-open cell. A handler can read that transition and replace one field. Choosing a fixed action or the fallback activates zero handlers. A matching request activates exactly one in the current query. Neither construction nor lookup runs a tool.

The [tests](../observatory/test.clj) use a weather survey. An initial handler would fail if activated. A later binding replaces it before dispatch. The same prepared query reads two different next steps, then the original one again.

```clojure
(define revise (network [s]
  (data:record :done (data:put (data:get s :acc) :after (data:get s :context)))))
(define rules (actor:rule :survey revise))
(define defaults (actor:rule :survey (actor:step :measure :wait)))
(define ask-weather (actor:respond defaults rules (actor:step :unknown :wait)))
(define respond (network [s]
  (data:record :done (ask-weather (data:get s :after) (data:get s :event)))))
(flow:machine (data:record :next respond :reducers (actor:handlers rules)))
```

With a survey and context `:remember`, the effect is still `:measure` and the next step is `:remember`. A separate test builds a compound rule before supplying the effect through an open cell. Two child situations bind it differently. The parent stays pending. Compare the full observation in the proposed situation, since the same cell can have a first assignment in both branches.

The [SWE policy](../observatory/swe/responses.lain) formerly constructed `(actor:bounded (actor:interaction e) (data:get e :budget))` on every event before applying additional rules. It now calls `(swe:respond s e)` and passes a companion through the same network with its own request. Only budget-sensitive actions need the bounded table. The host timestamps completed effects and enforces the effect boundary. The existing query reducer registry restricts which networks can run at the trusted checkpoint.
