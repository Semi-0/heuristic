# Choosing a team and reassigning model turns

An allocation policy maps observations to an offer. The offer contains a team, an ordered vector of model credits and a wake delay in milliseconds. One occurrence of a role reserves one turn for that role. The team can contain an active worker that needs no future turn. A role outside the team cannot receive credits.

[Allocation networks](allocation.lain) follow the higher-order construction in [SICP §1.3](https://github.com/sarabander/sicp). Each of the following returns another policy with the same input and output.

| Expression | Effect |
| --- | --- |
| `(allocation:fixed offer)` | Use a constant team and distribution. |
| `(allocation:when test yes no)` | Call the selected policy with the current board. The other branch remains inactive. |
| `(allocation:first role policy)` | Prepend one turn for an existing team member. Outermost preference is first. The cap still applies. |

Inside a policy, `(allocation:workers board order delay)` builds an offer that keeps the current workers and grants turns in the order supplied. Wrap the result with `(data:put offer :feedback-first true)` to check a queued reply before invoking the next allocation callback. The [Lain guard](leases.lain) still reconciles withdrawn and draining tickets first. By default each receipt triggers a new decision. An author can also [wait when all ready groups have active workers](#wait-for-progress-on-covered-goals).

For example, one can retain a single reviewer when there is promising evidence and use different workers when uncertainty rises.

```lain
(define review
  (allocation:fixed (allocation:offer (data:vector "inspect") (data:vector "inspect") 500)))
(define team (data:vector "derive" "inspect" "propose"))
(define explore (allocation:fixed (allocation:offer team team 250)))
(define choose
  (allocation:when (network [b] (< 0 (data:get b :progress)))
    review (allocation:first "propose" explore)))
(define accepted (choose strategy:observations))
(define wake-on (data:vector))
(define on-wake (allocation:watch choose))
```

[An isolated example](fixtures/allocate.lain) forks a strategy situation and rewrites the width network in one descendant. It compares two estimates of cost from an observed waiting count, then supplies uncertainty to an open port in the selected situation. A new measurement can change the winner. The selected source history omits trial inputs. The callback and any captured networks stay in the worker. The cost function is an authored example, not a measured model latency.

[The effect boundary](allocation.clj) passes pure source to the existing isolated worker. It limits the wire format to a bounded offer, retention actions and diagnostics. [The trusted Lain policy](leases.lain) checks proposal version and grants, reserves eligible turns in priority order, and emits starts and cancellations. A host must serialize observations per solve, advance the version when observations change and supply a fresh board to each decision. Never apply the same result twice. The pair of version and role names one request within a solve.

Each distinct ready worker receives at most one start. With two credits left, an ordered grant list of inspect, inspect, derive starts just inspect, reserving its other credit. A new plan can instead assign that unspent turn to derive. Protected calls survive team changes. A retired request remains busy until its matching terminal receipt. A cancellation request alone is insufficient. A late reply for an old identifier cannot release a replacement. A worker that finishes a turn must receive fresh readiness before starting again.

## Revise an active solve

The [second author](fixtures/reassign.lain) uses `strategy:revise` on the first author's retained situation. Progress opens an alternative. Contention keeps an independent check running and leaves capacity idle. Once contention falls, the callback can give the alternative another turn. The [isolated worker](worker.clj) keeps the original prior and ordered observations together. It can reconstruct a displaced callback for up to eight wake inputs. A new authored source starts a fresh history from the accepted winner.

The [transport adapter](allocation_runtime.clj) gives one owner authority to publish changes. Only the transport callbacks and isolated author evaluation need separate threads. An embedding follows this sequence.

1. Use `open!` with a prepared library, the permitted roles, capacity, total turns, a transport and an optional [journal](trace.clj). A local transport function owns its physical slot until it returns. Use the [remote adapter](allocation_remote.clj) for non-streaming chat completions.
2. Use `sample` to capture a version, source and numeric facts. A nil source selects the last accepted callback. Evaluate the sample through `allocation/propose!` in the isolated pool. While it runs the owner can consume receipts. Pass both the original sample and its reply to `submit!`. Stale or invalid offers leave the winner and running work unchanged.
3. Use `receive!` for the next receipt, a shared capacity change or the authored wake deadline. A wake is a prompt to resample. The two-argument form polls with an explicit timeout. Neither form releases a worker on timeout. On retirement Lain discards the obsolete payload. Dedicated transports apply the latest grants immediately. Shared transports return control first so that the next grant uses current provider capacity.
4. On a useful reply, integrate the evidence before authorizing more work. Call `observe!` with the full ready and protected sets when evidence changes, including when a worker becomes ready again. Either use `continue!` to spend existing grants or submit a new offer. Call `close!` in a `finally` block. It waits for outstanding callbacks and requires cooperative transports.

## Allocate workers on an open goal graph

Pass `:allocation {}` to [engine/execute](engine.clj) alongside the existing controller, worker, task and invoke function. Supply a cooperative local function or [shared completions](#share-provider-capacity-across-solves). Pass `:allocation {:journal (trace/journal sink nil)}` for a separate, redacted resource journal. A prepared allocation library can be supplied as `:prepared` inside that map. The standard path still works without this option.

The architect returns one Lain program containing its usual `accepted` job graph and an allocation callback. This example starts only one new author at a time until a backjump opens the whole ready set.

```lain
(define wake-on (data:vector))
(define on-wake
  (allocation:watch
    (network [board]
      (let-cell [ready]
        (define ready (data:get (data:get board :roster) :ready))
        (allocation:workers board
          (if (= (data:get board :backjumps) 0) (data:take ready 1) ready)
          30000)))))
```

The callback runs inside the existing [isolated planner](worker.clj). It can use the current roster's `:ready`, `:running`, `:repair`, `:done`, `:withdrawn`, `:unavailable` and `:unconfirmed` vectors. The board supplies remaining calls, capacity, busy and draining counts, queued replies, verified goals and backjumps. A callback can return a different continuation with its next offer. The worker retains at most 32 prior inputs for this path, including the initial observation. Other allocation histories retain their existing eight-input bound.

[The team adapter](allocated_team.clj) maps grants to open tickets. A withdrawn ticket loses authority even if the author keeps requesting it. Its slot stays busy until exit. A successful public check can still fail a joint obligation. A completed search must pass the integrated suite before the ledger can seal. The graph records arrival order and timer wakes, so replay can evaluate the architect, verifier and proof again with recorded replies.

Use the [scripted checks](allocated_team_test.clj) from the world-search directory. Keep this export private. It contains source in addition to the redacted ledger.

```bash
export OBS_ALLOCATION_DIR="$HOME/reports/lain-team-example"
./observatory/run.sh test-allocated-team
node observatory/browser-test.cjs "$OBS_ALLOCATION_DIR/index.html"
node observatory/browser-test.cjs "$OBS_ALLOCATION_DIR/shared-team.html"
```

## Compare repair strategies after a backjump

An [order selector](orders.lain) maps a scalar observation and the current board to either `:none` or a record with `:order`, `:winner` and `:trials`. The order lists eligible roles. The winner is a source Situation. The trial orders start with the selected one. As in [SICP §2.2.4](https://github.com/sarabander/sicp), a compound has the same interface as either child. The caller supplies the comparison, following §1.3.

| Expression | Result |
| --- | --- |
| `(allocation:among order allowed)` | Filter an ordered vector, preserving priority and duplicates. |
| `(allocation:one-per-goal board order)` | Keep the first ready role per goal in priority order. Skip goals covered by a running author. |
| `(allocation:trial branch label project)` | Build a selector. Give the scalar sample to the named instrument in a disposable child. Apply `project` to its measured value and the live board. An unsettled measurement gives `:none`. |
| `(allocation:prefer better? left right)` | Build a selector from two selectors. Prefer the right order only if `(better? right-order left-order)` succeeds. A missing candidate yields to a ready one. |
| `(allocation:resample offer)` | Return an allocation reply whose next observation starts at this callback's original checkpoint. |

Use the roster's parallel `:authors` and `:goals` vectors to identify competing roles. After a public interaction fails, `:reopened` lists authors of the pivot, `:displaced` its previous producer, `:participants` the authors whose sources the check used and `:retained` the authors whose work survived that backjump. These are snapshots of the failure. Current `:ready`, `:repair`, `:running`, `:unavailable` and `:unconfirmed` can change with each arrival. Once the pivot passes again, the recovery vectors clear.

For example, replace `(allocation:workers board ready delay)` with `(allocation:workers board (allocation:one-per-goal board ready) delay)` to spend spare slots on distinct goals. The [recovery policy](fixtures/recovery.lain) also compares two child Situations on the same failed producer. It keeps the original producer on ties and switches after that producer becomes unavailable.

```lain
(define compare-repair
  (allocation:prefer (network [b a] (< (data:count a) (data:count b)))
    (allocation:trial keep-owner "offer-repair" eligible-repair)
    (allocation:trial replace-owner "offer-repair" eligible-repair)))
```

The [selector tests](allocation_test.clj) check that a third alternative can join either side. A strict ranking yields the same best order under regrouping. The order of losing traces can differ. The solver accepts up to twelve reported orders over known roles. These are author diagnostics. Only the trusted ledger grants a turn and only the verifier changes evidence.

Use `allocation:resample` when the next decision needs the same lexical bindings and a fresh board. It discards this wake's temporary measurements, preserves inputs to earlier continuations and can still return `:retain` with a winning source Situation. Use a network in `:then` to capture new state. This choice belongs to the author. An independent sample consumes a real decision and any granted calls still count.

Allocation protocol 2 records the callback wall time, isolated worker phases, checkpoint reuse, repair context, trial orders and retained source actions in the private graph. The public ledger omits the policy source and role identities. Playback chooses a trusted library by protocol version and recomputes decisions. Timing and cache hits can differ. The [test](recovery_test.clj) rejects changes to a recorded participant list, comparison or selected source.

```bash
export OBS_ALLOCATION_DIR="$HOME/reports/lain-recovery-example"
./observatory/run.sh test-recovery
node observatory/browser-test.cjs "$OBS_ALLOCATION_DIR/recovery.html"
```

## Learn from a repair outcome

The [outcome library](outcomes.lain) adds feedback to an order selector. A selector still maps `sample × board → choice | :none`. A wake handler still maps `events × board → reply`. The branch, comparison function and captured claim stay in the isolated Lain world. As in [SICP §1.3 and §2.2.4](https://github.com/sarabander/sicp), supply the varying operation as a parameter and reuse the result anywhere the original operation worked.

| Expression | Result |
| --- | --- |
| `(allocation:track board role)` | Capture the current failed check, the role's goal and the next lease number. Outside a reopened pivot it returns `:none`. A claim spends no turns. |
| `(allocation:verdict claim board)` | Return the first matching public result after the failure or `:none`. Test for `:none` before reading `:pass`. |
| `(allocation:after claim react)` | Build a new wake handler. Call `(react verdict events board)` each time the handler receives an observation. |
| `(allocation:or-else preferred fallback)` | Build a selector. Evaluate the fallback only when the first selector returns `:none` or an empty order. A nonempty first choice takes precedence. |

Allocation protocol 3 exposes the proposed `:turn`, a `:failure` event number (zero outside recovery) and up to 32 recent `:outcomes` in chronological order. Each public pass or validated DDB backjump has an `:event`, `:check`, `:pass` and corresponding vectors of `:goals`, `:versions`, `:authors` and `:turns`. A backjump can reuse a learned failure without repeating the verifier. Receipt numbers identify source versions. A turn and author together identify one request within a solve.

The [OpenSession adapter](engine.clj) records the leases behind each observation. The [team adapter](allocated_team.clj) projects those observations to the [isolated worker](worker.clj). Lain matches the check, ordered goals, exact trial lease and author, and the other inputs' source versions. A changed peer, a lost call, a proposal that never launched or a result missing from the window supplies no matching verdict. Local success does not establish a joint result. Only the trusted verifier and final objective can establish correctness.

The [example author](fixtures/learn-repair.lain) starts with two child Situations. One offers the original producer and the other offers a peer. A tied initial comparison favors the original. A repeated failure selects a peer when possible. A matching public pass retains the winning source Situation and tries its instrument first on a later repair. The new goal can have entirely different authors. Here is the change from an unconditional comparison to a selector that tries the retained rule first.

```lain
(both-rules producer board)
((allocation:or-else (selector preferred) both-rules) producer board)
```

Attach a claim to the reply's `:then` using `(allocation:after (allocation:track board role) react)`. The callback can return `allocation:resample` if a peer finished while its trial is still pending. To cite a result, put its event number in the reply's `:basis`. The supervisor rejects unknown event numbers before dispatch. A citation records the author's explanation. It grants no proof authority. The private viewer follows it to the check and the contributing leases. Replay recomputes claims, orders, citations and retained source. The public ledger omits these names and private sources.

The [law and integration checks](outcome_test.clj) vary only the first repair reply in two complete solves. They also vary author, lease, event order, check name, input set and peer version independently. The [report](../../../docs/2026-12-25-allocation.md#using-a-verified-repair-on-a-second-goal) records both paths and their overhead. The example tracks one pending repair. It cannot infer the counterfactual utility of untried orders.

```bash
export OBS_ALLOCATION_DIR="$HOME/reports/lain-outcome-example"
./observatory/run.sh test-outcomes
node observatory/browser-test.cjs "$OBS_ALLOCATION_DIR/transfer.html"
OBS_DIR="$OBS_ALLOCATION_DIR/replay" ./observatory/run.sh replay "$OBS_ALLOCATION_DIR/transfer.jsonl"
```

## Track concurrent repairs

The [pending claim combinators](pending.lain) are ordinary Lain source. The [example](pending_test.clj) includes them in the architect's reply with the [coverage combinators](coverage.lain), [two reusable selectors](fixtures/repair-rules.lain) and a [policy for overlapping repairs](fixtures/parallel-repair.lain). They use the protocol 3 board and require no extra host bindings. Include those sources after the goal network, then define `on-wake` as shown below.

| Expression | Result |
| --- | --- |
| `(allocation:submit claims board choice)` | Append a claim for the first role in a selected repair order, including its source Situation. Use a nonempty order for the reopened goal. A claim alone cannot dispatch a worker. |
| `(allocation:collect claims board)` | Return `:pending`, `:passed` and `:failed` vectors in claim order. Each settled entry carries its exact `:outcome`. Unmatched claims remain pending. |
| `(allocation:refuted results board)` | Find the failed claim whose outcome opened this repair. Return `:none` for another failure. |
| `(allocation:remember known passed)` | Return a map of goal to successful claim. Each entry keeps the live rule and the row that verified it. Later entries for that goal take precedence. |

Carry the returned pending vector into the next handler. The other claims have already been settled. A batch can include results from several goals. A retained rule is available to a later selector through `(data:get (data:get winners goal) :rule)`. The policy can also choose to transfer a rule across goals, as in the [single-claim example](fixtures/learn-repair.lain).

```lain
(define results (allocation:collect claims board))
(define pending (data:get results :pending))
(define winners (allocation:remember known (data:get results :passed)))
(define retry (allocation:refuted results board))
```

In the example, `:then` captures the map and remaining claims. A fresh refutation tries a peer on that goal while other workers continue. When there is no new decision or result to remember, `:resample` reuses the parent. The 32-row evidence window, worker CPU limit and solve budget still apply. An expired or never-issued claim needs an explicit retirement policy in long-running handlers.

An author can attach `:learned` to a reply using `(data:put reply :learned passed)` when the vector of successful claims is nonempty. This reports multiple learnings even if the primary `:basis` cites a different failure. The [private projection](worker.clj) emits at most 12 entries and 48,000 printed characters, with each rule subject to the existing source limits. The [adapter](allocated_team.clj) checks that the cited pass includes this goal, author and lease together and rejects duplicate goal and event pairs. It cannot certify that a particular rule caused a pass. The live rule stays in Lain. The single `:retain` field still selects the source history for an explicit later revision.

The graph inspector shows the four intervals inside a timed allocation callback. **Extend world and run policy** covers loading the observation and callback expression into the existing World, including compilation and propagation. **Read result** observes the output cell. **Validate and return decision** projects the private result inside the worker. Transport to the owner is outside these intervals. Timings are excluded from policy inputs and deterministic comparison.

```bash
export OBS_ALLOCATION_DIR="$HOME/reports/lain-pending-example"
./observatory/run.sh test-pending
node observatory/browser-test.cjs "$OBS_ALLOCATION_DIR/failure-first.html"
node observatory/browser-test.cjs "$OBS_ALLOCATION_DIR/pass-first.html"
OBS_DIR="$OBS_ALLOCATION_DIR/replay" ./observatory/run.sh replay "$OBS_ALLOCATION_DIR/pass-first.jsonl"
```

## Wait for progress on covered goals

The [example policy](fixtures/parallel-repair.lain) accepts any offer builder with the same inputs as `allocation:workers`. The [control](pending_test.clj) uses that builder directly. The [second example](coverage_test.clj) wraps it in `allocation:per-goal` to skip callbacks when each ready goal already has an active worker.

```lain
(define on-wake
  (learn-concurrently (data:record) (data:vector)
    (allocation:per-goal allocation:workers)))
```

`(allocation:grouped classify propose)` returns a new builder of the same kind. The classifier receives a roster and returns a group label per author in roster order. The wrapper converts labels into representative names. For authors `["left" "right" "join"]`, the offer field `:coverage ["right" "right" "join"]` lets either of the first two cover the other. The actual representative need not be active. A fresh offer may change the grouping or omit it. The [trusted Lain rules](leases.lain) reject unknown representatives and incomplete columns.

After an accepted reply, the owner can consume the next receipt without asking for an offer if there is at least one active worker, every ready group is covered, and no withdrawal or draining call needs reconciliation. This works even when nothing had arrived at the queue snapshot. It also covers an empty ready set with live work. A skipped decision spends no credit and leaves the previous wake deadline in force. It consumes the receipt marker once. A timer or provider wake then returns to the author even if the ready set is unchanged. The separate `:feedback-first` rule can still prioritize an already queued reply.

Choose groups only when the author is willing to delay starting another alternative. A slow member can occupy its group until the wake deadline. A newly eligible group triggers a new decision. The private inspector records a deferred allocation and shows a separate link to each learned check, lease and source. The [public ledger](allocation_trace.clj) substitutes worker aliases for the representatives and replays the coverage decision without the source.

```bash
export OBS_ALLOCATION_DIR="$HOME/reports/lain-coverage-example"
./observatory/run.sh test-coverage
node observatory/browser-test.cjs "$OBS_ALLOCATION_DIR/failure-first.html"
node observatory/browser-test.cjs "$OBS_ALLOCATION_DIR/pass-first.html"
```

## Remote completions

The [completion client](../../../src/lain_harness/completion.clj) can send an optional UUID in `X-Request-Id`. The [adapter](allocation_remote.clj) generates a fresh identity for each request. By default, a withdrawn request continues reading through the endpoint's terminal reply. This preserves the completion signal even when the endpoint offers no cancellation acknowledgement. It can cost generation time.

An endpoint with an independent, trusted release channel can opt into `:disconnect-on-cancel? true`. The client can then disconnect early. A missing terminal response, including an unexpected socket failure, produces `"unconfirmed"` and a private request ID. The worker remains charged and occupied. Other replies continue to arrive. Deliver the provider's final `{:request-id id :state "released"}` to `confirm!` on the owner thread. Obtain this from the provider, never from authored code, model output or a client-side timeout. A receipt must refer to a currently held request. Read provider state again if a notification arrived before the client reported its loss. An acknowledgement of a stop request alone is insufficient.

The [loopback test](allocation_remote_test.clj) implements a test-only receipt endpoint and sends real HTTP requests to that fixture. The [redirect policy](fixtures/redirect.lain) chooses which workers to keep. The [provider replay](/home/lain/reports/lain-allocation-20261225/remote/view/provider.html#event-4) shows a disconnected client at event 4, progress in the other slot at event 7 and reuse after release at event 8. The private UUID and messages never enter the public events.

## Share provider capacity across solves

Create one [provider pool](allocation_pool.clj) for a physical endpoint and reuse it across every participating solve in the same process. The [team adapter](allocated_team.clj) requires the pool for remote teams. Both the architect and implementation authors use the same provider. The explicit endpoint in the [test](allocated_team_test.clj) belongs to a scripted server on loopback.

```clojure
;; pool aliases observatory.allocation-pool and team aliases observatory.allocated-team.
(def shared (pool/open 2))
(def invoke (team/completions {:pool shared :endpoint endpoint :model model :timeout-ms 30000}))
(def options (assoc context :allocation {} :invoke invoke :capacity 3))
```

In this example the team permits three calls at a time and the provider admits at most two. The policy sees its configured `:ceiling`, the shared `:provider-limit`, other solves' `:outside` reservations and their `:unresolved` subset. Lain derives the current `:capacity` from these observations. The pool atomically reserves a complete order or refuses it as stale before spending any turns. A change in the observed commitments wakes waiting owners. The initial architect also waits when the provider is full.

## Continue after a worker disconnects

The [Lain ledger](leases.lain) distinguishes an unavailable author from a withdrawn one. A lost request costs one turn and continues to occupy its slot. A competing author can still supply the proof. If the architect disconnects before creating a plan, or no remaining worker can supply evidence, the solve stops with `:provider-unconfirmed`. A disconnect creates no failed check or learned contradiction.

The roster's `:unavailable` lists authors that supplied no usable result. Its `:unconfirmed` lists roles whose provider requests still occupy slots after a disconnect. A cancelled request can belong only to the latter. The board's numeric `:unconfirmed` counts these requests. A callback can choose another ready role, which will wait for physical capacity.

Forward a trusted terminal provider notification to `(pool/report! shared receipt)` from any thread. It returns a map whose `:status` is `"queued"` for a live owner, `"released"` for a detached request or `"stale"` for an unknown, duplicate or nonterminal receipt. A live owner joins the client before releasing the slot, even if the notification arrived early. After shutdown, `(pool/unresolved shared)` gives the remaining private IDs. The older `pool/confirm!` covers detached requests only. Keep the receipt channel outside authored code.

The [offline tests](loss_test.clj) use a loopback HTTP fixture. The graph records the request version and role alongside each loss and release. Playback repeats the Lain decisions without contacting the provider. The separate ledger uses aliases and omits messages and provider IDs.

```bash
export OBS_ALLOCATION_DIR="$HOME/reports/lain-loss-example"
./observatory/run.sh test-loss
node observatory/browser-test.cjs "$OBS_ALLOCATION_DIR/loss.html"
```

The pool is process-local. Independent pools, other processes, external clients and restarts need separate coordination. A lost request with no trustworthy release signal can occupy a slot indefinitely. No live Blazux release channel has been verified.

## Stop on a verified goal

Pass `:objective {:owner owner :run run :target target}` in the limits given to `open!`. Bind it once to an existing trusted [OpenSession](../search/live.clj). Choose the named final Boolean relation, including all required verification, as the target. For example, the [SWE proof network](swe/seek.lain) uses the run symbol `swe:active` and the target string `"integrated"`. The session owner remains responsible for submitting verified observations and closing the session.

Call `check-goal!` immediately after publishing a search receipt and before continuing grants. The adapter reads the current cursor directly. The [Lain witness](leases.lain) examines completed answers, re-observes the designated target in its own Situation and requires an exact match to a recorded, ready, true observation, including its supporting assumptions and versions. An author's success claim cannot satisfy this check. On verification the ledger withdraws even protected speculative work, clears unspent grants and refuses later proposals. Charged calls remain occupied until retirement. The one-argument `receive!` then polls without waiting. The two-argument form can wait for cleanup.

The [objective replay](/home/lain/reports/lain-allocation-20261225/remote/view/objective.html) records the verified search revision and premise count. It replays the consequences of the recorded verdict. Verification of private evidence requires access to the actual answer Situation. This API is opt-in. The application must supply a trustworthy root relation and distinguish a local public check from its complete acceptance criterion.

## Inspect an offline run

Run the [checks](allocation_test.clj) from the world-search directory. The optional output directory receives redacted JSON Lines traces and standalone replays. Use a separate private directory for each export. Raw fixture traffic is stored separately under `fixture-traces` unless `LAIN_MODEL_TRACE_DIR` is set.

```bash
export OBS_ALLOCATION_DIR="$HOME/reports/lain-allocation-example"
./observatory/run.sh test-allocation
node observatory/browser-test.cjs "$OBS_ALLOCATION_DIR/index.html"
node observatory/browser-test.cjs "$OBS_ALLOCATION_DIR/provider.html"
node observatory/browser-test.cjs "$OBS_ALLOCATION_DIR/shared.html"
node observatory/browser-test.cjs "$OBS_ALLOCATION_DIR/objective.html"
```

In the [replay](/home/lain/reports/lain-allocation-20261225/view/index.html), event 7 requests a stop. Event 9 confirms exit and starts a replacement. Events 13 and 14 show the policy withholding and then granting a turn to a ready worker. The [projection](allocation_trace.clj) assigns role aliases and records allocation actions, request versions, ordered grants, resource counts, wake delays and selected numeric signals. It excludes program text, arbitrary observations, prompts, payloads and private diagnostics. The [viewer](web/app.js) uses the normal Observatory timeline.

Ledger replay evaluates the accepted offers and receipts through the trusted Lain queries. Rejected proposals are recorded as unchanged state. Reconstructing the private author from retained source is tested separately. The [offline report](../../../docs/2026-12-25-allocation.md) covers the evidence and its limits. The measured Flash comparison retains [the expansion-only rule](flash/slots.lain).
