# SWE goal search

Run from this directory. The archive, endpoint and grader pins are recorded in the [pilot report](../../../../docs/2026-12-24-swe-observatory.md#agent-authored-pilot). The first three Verified issues are fixed before dispatch. The original Heuristic ledgers are read-only.

## Exploratory search in protocol 3

The [SWE entry point](seek.lain) connects its proof to an ordinary [OpenSession](../../docs/execution.md#running-ddb-in-an-open-session). The search stays live while an agent or verifier works. Receipt admission updates only the appropriate checkpoint. An optional editor in the same JVM reads status, pending work count and step count. The bridge subprocess keeps its owner private.

The live entry point now calls [Exploration](explore.py). The archived three-issue comparison used protocol 2. Its timings describe the older controller.

**Closed types.** A continuation consumes a situation and yields suspended work, failure or a checked answer. A strategy experiment is a situation. Both `strategy:fork` and `strategy:revise` return another situation, so retained branches can be revised again. This follows the closure principle of SICP §2.2.4. The split between generating actions and selecting among them follows the checkers example in *Software Design for Flexibility* §2.4.

| Network | Contract and observable behavior |
|---|---|
| [explore:producer](../exploration.lain) | Name, open port and Boolean test → producer. The verifier can accept an immutable result from any actor. |
| `prefer` | Two sequences → first nonempty sequence. Empty is the identity. Left bias matters when both have work. |
| `explore:assess` | Candidate, requirements, observations and current branch → missing checks, verification status and any supported rejection. Checks from two different candidates cannot combine to win. |
| `explore:search` | Board and branch → bounded verification work or the first fully verified candidate in the supplied order. A new requirement reopens verification. |
| [actor:combine](../coordination.lain) | Two event tables → a table. The right table replaces matching keys. The empty table is the identity. |
| `actor:withdraw` | Ordered dependency graph and target → the target and all nodes that lose a required input. |
| `strategy:prefer-by` | Two situations, a cost network and current numeric observations → lower-cost situation. The incumbent wins ties. |
| [strategy:prefer](../strategies.lain) | Two situations and a scalar cost expression → lower-cost situation. Ties retain the incumbent. Its output can become the next parent. |

[seek.lain](seek.lain) starts `(solve-with (goal:arrange both))` over a reproduction goal and a repair goal. The [join is an ordinary Lain network](../../docs/goal-graphs.md#choosing-a-plan-at-the-current-situation). The [SWE policy](frontier.lain) selects ready actors, prioritizes checks, classifies observations, and decides when to reopen work or submit. An inconclusive exit supplies no proof. A failed experiment records the exact diff and check identity in a DDB explanation. The clean-base check identity includes the repository revision, kind and command. A changed experiment can run again. A new accepted guard must pass on the same frozen patch before submission.

The [bridge](bridge.clj) invokes trusted queries from a [prepared immutable checkpoint](../../search/adapter.clj). Only the isolated [planner](../worker.clj) interprets generated source. The [driver](explore.py) keeps model, file and process handles local. The [coordination rules](../coordination.lain) decide which effect to request, whether to wake the actor or remember a late result and how withdrawal propagates. The host still constructs prompts, limits context and maps the action vocabulary to available effects.

An agent can send one action per turn. For example, `{"try":{"indent":"command A","parser":"command B"}}` tests two hypotheses in independent clean copies plus the agent’s frozen diff. Ignored and temporary files are absent. A trial can also edit its copy. The first result can return to the agent immediately, and each diff is a candidate. `share` publishes a finding to the private board, `use` adopts a frozen diff and `split` sends pure Lain to a separate sandbox for optional team expansion. The [revision example](../fixtures/revise.lain) compares two widths, retains a better branch and rejects a tie before returning its jobs. Its costs are simulated.

Use `{"drop":"mapper"}` to withdraw a child and its dependents. Frozen edits and submitted checks remain available. A new split with fresh names can replace the abandoned strategy. A planner receives `strategy:observations`, a record of numeric facts such as `:refutations`, `:actors-left`, `:trials-left`, `:policy-ms` and `:elapsed-ms`. A cost network can use these inputs to compare alternative organizations.

Defining `retain-strategy` as a selected situation exports its history of load, define and rewrite operations. The isolated worker limits this history to 16 actions and fewer than 24,000 characters in EDN. It rebuilds the strategy as `strategy:prior` for later splits by this agent and newly delegated children. A plan may also fork from `strategy:root` for an independent experiment. Other actors and other solves are unaffected.

The Lain policy permits up to three concurrent tool operations and three concurrent model requests, up to eight actors, two levels of delegated names and sixty trial nodes. Each actor retains its two-hour clock through repair. An agent's strategy costs cannot authorize acceptance. An empty timeout submission is distinguishable from a supported join. Only the independent SWE grader can establish a resolution.

## Resuming an agent-authored Lain network

[Controller edition 15](controllers.json) lets a standalone `split` supply `accepted`, `wake-on` and an optional `on-wake` network. From edition 25 a clean check can also precede this split in the same reply. The [Lain policy](resume.lain) can spend the issuer's next eligible turn invoking that network in the isolated world. The [ordinary entry point](seek.lain) stays in OpenSession. No graphical editor is required.

The [first-report example](../fixtures/continue-first.lain) starts a correction with an analyst still running. The [two-report example](../fixtures/continue-work.lain) captures two situations, waits for both reports and uses their publication times to choose a tool or a model for the correction. Pass the corresponding `read` and `apply` commands in the original split. Each label is available once across both groups. Tool operations use the immutable diff from submission. The new group must fit the current limits and use fresh job names.

The network receives up to eight selected events in publication order and the latest numeric observations. Each event supplies `:id`, `:kind`, `:source` and `:ms`. Private text stays outside the planner. Its [reply](../history.lain) names new jobs and the next wake rule. It can also retain a situation and cite a measured pair. An empty wake list waits for settlement. A wake deadline can supply an empty event vector. Each saved handler runs at most once. It can run when all model slots are busy. The [admission rule](awake.lain) rejects a callback paired with a foreground action. If no further split fits, ordinary agent feedback applies.

The [isolated worker](../worker.clj) can keep one declaration per process. A match requires the same source, original strategy history and original observations. A miss rebuilds the frame from those inputs before supplying fresh facts. This recovers a pure declaration. It cannot restore a stopped session. [Private replay](policy_replay.py) recompiles the source in a fresh sandbox, checks the admitted jobs and preserves the parent's last retained strategy unless the reply replaces it. The usual verifier alone can close a proof goal.

Run `python3 -B controls.py --continuations /tmp/continuations.html` with an unused output path for the four scripted examples on simulated repositories. In **Early result**, select **Run continuation**, then **Original plan** or **Wake signal**. In **Tool first** and **Analyst first**, select **Compare arrivals**. **Model follow-up** shows the earlier two-request path. See the [combinator contracts](../../docs/combinators.md#resuming-an-agent-authored-lain-network) and [paired timings](../../../../docs/2026-12-24-swe-observatory.md#resuming-an-agent-authored-lain-network).

### Following a repair through two wakes

[Edition 19](chain.lain) teaches agents to use [`strategy:then`](../../docs/combinators.md#responding-to-successive-observations). The [example](../fixtures/chain.lain) starts a tool and an independent analyst. The tool's failure triggers a proposal. A failed verification then triggers a different adjustment. The regression remains accepted and the repair must pass it. The example deliberately supplies a wrong first proposal to exercise selective recovery.

The next network stays in the child world. The [driver](explore.py) keeps the original source, prior strategy, frozen seed, remaining grants and the observation history needed to recreate the closure. There is one live checkpoint per worker. Each new group requires fresh job names and passes the ordinary actor, depth, width and trial limits. The worker accepts at most eight preceding observation packets for reconstruction. The current controller admits at most eight actors including the initial team. [Replay](policy_replay.py) derives the history from prior admissions and the journal. **Continuation 2** links to the immediately preceding plan and its wake signal.

Run `python3 -B controls.py --chains /tmp/chains.html` with an unused path to generate three offline Git controls. **Agent repair** returns to the author after a failed check. **Saved repair** uses the second network. **Spent grant** rejects reuse of a consumed label. These examples use scripted replies. See the [timed pairs](../../../../docs/2026-12-24-swe-observatory.md#reacting-to-a-refutation-with-a-saved-network) for the cost of waiting for another response.

### One solver with a conditional tool graph

Use `try` for independent experiments. Use a [tool plan](../fixtures/solo.lain) when later work depends on the evidence. In edition 25 the [one-author policy](solo.lain) allows up to eight graph actors including the solver, one reasoning author and one simultaneous model request. The [admission rule](granted.lain) requires every new job to use a distinct granted operation. Up to three commands can be supplied in the original split. Each selected command counts toward the trial budget and runs on its own copy of the frozen input. A group that also asks for a model worker launches no children.

The [pairing rule](plan-pairs.lain) lets a solver submit a clean check followed by a foreground plan. For example, this checks the package on the clean tree and searches the solver's frozen tree for call sites.

```json
{"alongside":[{"probe":"python -m pytest -q tests/test_size.py"},{"split":{"source":"(define accepted (schedule:using (job \"uses\" (data:vector) (data:vector \"evidence\") \"Find callers\") \"read\"))","tools":{"read":"git grep -n 'size('"}}}]}
```

The clean check can finish while the plan compiles. The split owns the next turn, so it can install a handler. In the reverse order the check owns the turn and the background planner cannot install a handler. Once a pair starts, a rejected plan leaves the clean check intact. Edition 26 adds [instructions](yield-guide.lain) for `strategy:yield`. Returning this value from a saved handler ends the chain with no new jobs, gives the author fresh evidence and releases any unused grants. Verification still requires the accepted check on the candidate.

Run `python3 -B controls.py --solo /tmp/solo.html` with an unused path to export [scripted Git cases](test_solo.py). Use **Check and plan**, **solo.lain**, **Run continuation** and **Verified edit** to follow the one-reply repair. Compare **Second reply** and **Missing evidence**. **Return to author** links back to the invocation. The [timings](../../../../docs/2026-12-24-swe-observatory.md#one-solver-with-a-conditional-tool-graph) include a direct `try` control and the cost of isolated planning.

### Comparing two policies on one trial

The [range example](../fixtures/contrast.lain) takes one measurement of a singleton. Two isolated Lain policies use that result to predict which edit will satisfy the contract. A narrow adjustment wins a tie. A separate clean check covers a wider range. If it refutes the adjustment, the saved alternative receives the new budget and uses the remaining grant on the original code. Read the [combinators and weather example](../../docs/combinators.md#testing-two-policies-on-one-observation) for the generic interface.

Run `python3 -B controls.py --contrast /tmp/contrast.html` with an unused path to export the three [offline Git controls](test_contrast.py). Open **Reversed bounds**, then **Shared observation** to see the input to both policies. **Backjump** shows the failed edit. **Retained revision** shows the new plan and its source operations. **Verified edit** shows both proof goals. The public projection exposes operation names only. The local controls include the scripted Lain source.

Edition 29 [offers the comparison](contrast-guide.lain) when a request can use both tool experiments and a continuation. A missing measurement or exhausted trial budget gives the turn back to the author. Selection in a child world is provisional. Independent checks still gate verification.

### Learning from a failed edit

[Edition 30](memory-guide.lain) explains how a saved handler can use `strategy:learn` to return a revised situation to the author. A new split receives the portable source in `strategy:prior`. If the next operation is already authorized, [`strategy:learn-with`](../../docs/combinators.md#learning-across-author-replies) lets a Lain continuation dispatch it immediately under the current budget. The [example](../fixtures/remember.lain) sets `reuse-grants` to choose between these paths. Both exclude only the failed proposal for the same goal and keep the original regression.

Run `python3 -B controls.py --memory /tmp/strategy-memory.html` with an unused path to export the [scripted Git cases](test_memory.py). Under **Recursive repair**, choose **Learn 2** and follow **Cited observation**, **Backjump receipt** and **Failed check**. The attempt number identifies which edit failed against the same regression. Under **Two revisions**, choose **Inherit 2** and follow **Source of revision** to see how a new split inherited both exclusions. **Verified edit** shows the two proof goals.

The [projection](projection.py) checks observation membership, the retention receipt and inherited actions. The [replayer](policy_replay.py) also checks which observation the original Lain code actually selected. Public graphs expose operation names and event links. The standalone examples include prewritten code. See the [local timing and limitations](../../../../docs/2026-12-25-swe-observatory.md#learning-across-repairs-and-author-replies).

### Learning from competing edits

The [parallel example](../fixtures/combine.lain) starts two edits on the same frozen seed. Each gets an independent verification checkout. A refutation can start a third edit while the other check is still pending. If both failures arrive together, [`strategy:learn-each`](../../docs/combinators.md#learning-from-concurrent-observations) processes both in a single callback. Either original edit can still win until its check fails. The solver continues to use the accepted regression. [Edition 31](feedback-guide.lain) describes the combinator when an agent can install a handler.

Run `python3 -B controls.py --combine /tmp/parallel-edits.html` with an unused path to export [six local cases](test_combine.py). Choose **Two failures** and **Learn 1**, then follow either **Cited observation** to its own failed check and backjump. **Feedback time** measures from each citation to the start of the new trial. Two observations can lead to the same trial, so these rows can overlap. **Pending rival** shows a new trial starting with a verifier still busy. **Endpoint wins** and **Order wins** show the original verifier finishing first. In **Early success** the proof closes before any revision.

**Serial control** uses the same source with `parallel` set to false. Check the two distinct callbacks against the single revision under **Two failures**. The [local timing report](../../../../docs/2026-12-25-swe-observatory.md#learning-from-competing-edits) includes both cases and describes the synchronization used by the tests.

### Continuing a watch

[Edition 32](await-guide.lain) adds an optional path when a competing patch can still win. Set `wait-for-peer` in the [parallel example](../fixtures/combine.lain) to true. If only one patch has failed, [`strategy:await`](../../docs/combinators.md#continuing-a-watch) keeps the other patch under observation without creating another job. The original clean check remains in force. If both patches have already failed, the first callback handles them together.

Run `python3 -B controls.py --watch /tmp/continued-watch.html` with an unused path to export [three offline cases](test_await.py). In **During planning** and **After planning**, choose **Watch result** and follow **View evidence** or **Watch plan**. The first link lands before the watch plan in one case and after it in the other. **Feedback time** shows how much of the selection delay overlapped planning. **Peer succeeds** ends with the original second proposal. The [timing report](../../../../docs/2026-12-25-swe-observatory.md#continuing-an-earlier-watch) also covers a rejected subscription to an unrelated job.

### Queuing a fallback on evidence

Use this when the next operation is already known and authorized. The [example](../fixtures/hedge.lain) starts two independent edits and queues a third in the same Lain plan. Wrap a tool job with [`schedule:hedge`](../../docs/combinators.md#queuing-a-fallback-on-evidence) to specify which sibling observations can release it. A zero wait permits launch on the first failure. A positive wait gives another check time to finish. A supported solution can still end the search before the queued edit launches. If the operation itself depends on what the results say, a [callback](#continuing-a-watch) can compute a new job instead.

Run `python3 -B controls.py --hedge /tmp/queued-edits.html` with an unused path to export [five offline cases](test_hedge.py). Compare **Launch delay** in **Queued repair** and **Callback repair**. Both use a single scripted reply. In **Both fail**, step from **First match** to **Release tool**. Follow either green edge using its **Signal** button. **Timing sample** points to the earlier trial. **Measured wait** shows the timer releasing a correction with verification still pending. **No extra edit** stops with the competing edit verified.

[Edition 33](controllers.json) adds the [Lain scheduler](../gates.lain) and the [conditional guide](hedge-guide.lain). Edition 34 corrects the [team instructions](guide.lain). The [local timing report](../../../../docs/2026-12-25-swe-observatory.md#queuing-a-fallback-on-evidence) uses the single-author path in edition 33.

### Screening competing hypotheses

Run `python3 -B controls.py --diagnostics /tmp/diagnostics.html` with an unused path to export [seven scripted Git cases](test_diagnostics.py). [One Lain plan](../fixtures/diagnostics.lain) starts two independent checks. It holds three explanations in child situations and chooses the repair from the evidence and available slots. [Edition 35](controllers.json) replaces the comparison section of eligible briefings with [instructions for screening](predictions.lain).

In **Two readings**, open **Predictions 1** and **Predictions 2**. Follow the input links to see which check eliminated each explanation. **Decisive reading** proceeds before the other result arrives. **Delegate repair** and **Return for repair** use the same observations with different capacity. Dashed evidence arrows show which results informed a new job. **Different delegate** selects the third hypothesis. **No fit** returns to the author without retaining a diagnosis. **Misleading reading** shows an independent verification failure and revision under **Learn 2**. The [combinator reference](../../docs/combinators.md#screening-competing-hypotheses) describes pending predictions and the continuation cursor.

### Choosing which checks to run

Run `python3 -B controls.py --questions /tmp/questions.html` with an unused path to export [four local Git cases](test_questions.py). **Question 1** shows the worst-case survivor counts for the three offered tools. **Predictions 1** shows the actual elimination. Compare **Question 2** for **Missing endpoint** and **Doubled distance**. The first result changes the choice of tool. **Predictions 2** shows which implementation survived. Follow its evidence arrows to the chosen repair agent, then open **Verified edit**.

The [planner](../fixtures/questions.lain) constructs four explanations in child situations, calculates forecasts and calls a [question selector](../../docs/combinators.md#choosing-the-next-measurement). The dated observations and one-use tool grants stay separate. [Edition 36](questions.lain) introduces the selector in eligible briefings. An initial plan can report up to twelve nonnegative costs in `trial-results`. A resumed plan assigning work can do the same via `:trials`. Keep the costs in offer order. Only the local scripted examples attach names to those scores. Private replay checks the complete reply by evaluating the saved Lain source again.

### Running a callback while agents are busy

The [scheduler](dispatch.lain) uses [two stages](../congestion.lain) for ordinary and crowded queues. Both [call the same assignment reducer](../invoke.lain). A saved network can use the isolated planner while model slots are occupied. The [capacity rule](../capacity.lain) preserves rank, charges only actual requests and leaves excess work in the queue. A handler that loses eligibility or fails the author's timing preference must wait for a model slot like any other request. Grants, actor counts, branch evidence, verification and solver deadlines are unchanged.

Run `python3 -B controls.py --capacity /tmp/capacity.html` with an unused path to compare the previous shared queue with independent callbacks. Both reviewers and a tool start before the first result. Choose **Run continuation** or **Continuation 2** for the time since the triggering evidence and the number of outstanding model requests. See [the timings](../../../../docs/2026-12-24-swe-observatory.md#running-saved-networks-while-model-slots-are-full).

### Choosing who repairs a failed edit

[Edition 20](adaptive.lain) adds [`strategy:then-if-faster`](../../docs/combinators.md#choosing-between-a-saved-network-and-an-agent). The [example](test_chain.py) changes the last expression of [the original plan](../fixtures/chain.lain) to `(strategy:then-if-faster proposal revise 250)`. The next turn can use the captured repair if the last callback and a 250 ms margin cost less than the author's most recent reply. Otherwise the agent receives the failed check, both durations and the unused handler's status. The same grants and proof rules apply.

Run `python3 -B controls.py --adaptive /tmp/adaptive.html` with an unused output path. The local Git controls vary the delay of the author's scripted replies. Select **Compare costs** in each case and follow **Reply timing** or **Previous callback**. **Verified edit** shows the winning branch. The [timing comparison](../../../../docs/2026-12-24-swe-observatory.md#choosing-who-repairs-a-failed-edit) includes issue opening, planning and independent checks.

### Waiting for a trial exit

With [controller 17](controllers.json), a standalone split can wait for an actual command status. For example, replace `(define wake-on (data:vector "trial"))` with

```scheme
(define wake-on (wake:exit 1))
```

To bound the wait use `(wake:bounded 1500 "edge" (wake:exit 1))`. To start a reasoning job on either inspection use `(schedule:listen-for fix (data:vector "sign" "edge") (wake:exit 1))`. Omit those siblings from hard dependencies. The [rule](../notice.lain) ignores older observations, unrelated sources and missing or different status codes. The normal settlement and deadline fallbacks still apply. In particular, a callback can run **without** a match. Check its selected evidence before spending a grant.

The [diagnosis example](../fixtures/diagnose.lain) checks both the source and status in the saved network. Supply three commands under `sign`, `edge` and `apply`. The two inspections run concurrently. A failing endpoint assertion lets the saved network select the third command. A different failure or a clean pair leaves the repair to an agent. The controller also supplies the optional `:exit` field on a trial in `strategy:events`. A single selected trial can supply this history. A tool status is useful for routing only. The independent clean-base and patch checks are still required.

The [child boundary](../worker.clj) accepts integer statuses from −255 through 255, exclusively on trial events. The [driver](explore.py) reads the leading status line from the tool envelope. A later line in the command output cannot set it. Neither the command nor its text enters the isolated planner. [Private replay](policy_replay.py) compares the status with the shared report and the original direct tool response when recorded. The [public view](projection.py) exposes the status, condition and event link. The [combinator laws](../../docs/combinators.md#waiting-for-an-observed-outcome) cover late binding and filtering.

Run `python3 -B controls.py --outcomes /tmp/outcomes.html` with an unused path to build the [five offline Git controls](test_outcomes.py). Choose **First exit**, then **Trial decision** and **View evidence**. Compare **First report** and **Wait for exit** with the same commands and order. **Match first** finishes with a sibling active. **No match** falls back to reasoning. **Sibling condition** puts the matching fact first in a new agent's briefing. See the [timing report](../../../../docs/2026-12-24-swe-observatory.md#waiting-for-a-trial-exit).

### Selecting instructions in Lain

The [current guide](guide.lain) selects instructions after the scheduler admits each request. Compose new rules with [guide:join](../../docs/combinators.md#selecting-instructions-in-lain). The first applicable section of each name wins. Keep new capabilities in the trusted policy. A saved continuation receives observations and resources without a system message. The [renderer](briefings.py) joins the selected text, and keeps the original rendering for earlier [controller editions](controllers.json).

For a prepared correction, the [route example](../fixtures/route-trials.lain) replaces the explicit conditional in [diagnose.lain](../fixtures/diagnose.lain) with a [route](../../docs/combinators.md#choosing-work-after-a-report).

```scheme
(define on-wake (route:resume (route:using matches correction "apply") (data:vector "refutation")))
```

The watch decides when to wake. The view `matches` checks which inspection failed. The trial budget determines whether to bind the label or ask an agent to reason. Existing checks still control verification.

Run `python3 -B controls.py --guides /tmp/guides.html` with an unused path to build four offline examples. Choose **Instructions** to inspect section names and character counts at the first request. In **Agent fallback**, select **Latest instructions** to see how prior results affected the next request. **Run continuation** shows a decision without inference. **Verified edit** shows the independent proofs. Public graphs omit the application instruction library. Private replay reconstructs the dispatched guide and checks its order, text fingerprint and receipt. See the [paired timings](../../../../docs/2026-12-24-swe-observatory.md#selecting-instructions-in-lain).

## Assigning tool jobs in Lain

An agent with room to split can supply a [Lain plan](../fixtures/inspect.lain) and up to three named commands in one reply. A minimal example is

```json
{"split":{"source":"(define accepted (schedule:using (job \"scan\" (data:vector) (data:vector \"evidence\") \"List files\") \"read\"))","tools":{"read":"ls"}}}
```

The [isolated planner](graph.clj) receives the source. It can select a label once, leave it unused or keep a job as a model request. The [effect boundary](explore.py) keeps the command and the author's patch as of submission. Each accepted tool job counts as one actor and one trial. Once its dependencies and any [evidence condition](#queuing-a-fallback-on-evidence) allow it to start, the job needs a free tool slot and runs on a private copy. It can supply `patch`, `draft` or `evidence` including named evidence ports. Its consumer can listen for `trial`. A tool job can use a bounded evidence condition. Priority ranks apply only to model jobs.

The [assignment and dispatch combinators](../../docs/combinators.md#assigning-tool-jobs-in-lain) leave strategy choice in Lain. A [first split](../fixtures/observe-work.lain) compares a tool and an analyst. A [second split](../fixtures/choose-work.lain) uses their publication times to choose who makes the correction. A patch must still pass every check. A failed patch can return its refutation to the author. Withdrawing a running tool interrupts its operation and retires dependents that lose a required input.

[Controller](controllers.json) 11 introduced named jobs. Edition 12 lets a settled parent wait for its child's pending verification. Edition 13 restricts that preparation to eligible boards. Edition 14 returns the [next dispatch stage](conditional.lain) as a continuation so ordinary queries reuse the prepared allocator. [Replay](policy_replay.py) checks the source, grants, seed, dispatch, experiment identity and report. The shared graph distinguishes tool jobs and model jobs. Commands and private findings stay out of the graph.

Run `python3 -B controls.py --inspections /tmp/tools.html` with an unused output path for the two [Git controls](test_promotion.py) and both [arrival orders](test_explore.py). Open the local page and step through the first diagnosis, the receiving agent's briefing and the strategy comparison. These controls use scripted responses.

## Deferring repair during competing verification

The ninth [controller](controllers.json) wraps [normal dispatch](available.lain) in a [Lain screen](../window.lain). The [SWE guard](repair.lain) requires an accepted reproduction and no queued or active clean-base checks. A failed patch can wait for a competing patch if every required check on that competitor has passed or is in progress. At least one must still be running. Other ready work can take the slot. The [tenth controller](preview.lain) also uses a [prepared network](../preview.lain) to choose up to two provisional checks on a single regression.

The driver supplies elapsed milliseconds in `:fact-ms` in the same order as `:inbox :facts`. [Replay](policy_replay.py) checks those times against the publication journal. The [repair rule](../../docs/combinators.md#deferring-a-repair) sets an alarm 1,500 ms from the first refutation. It reconsiders on new evidence or an earlier alarm. The owner can be busy past that time. A passing competitor still needs the ordinary proof. If the competitor fails, the author can use both refutations.

To generate a local comparison, choose an unused output path and run `python3 -B controls.py --repairs /tmp/repair.html`. Two [Git controls](test_promotion.py) compare edition 8 with the current controller. Two [scripted cases](test_explore.py) exercise failure and delayed verification. In **Bounded repair**, use **Defer repair** to inspect the failed patch, the competing check and the original alarm. The [timing report](../../../../docs/2026-12-24-swe-observatory.md#deferring-repair-during-competing-verification) separates first use and warm calls.

## Learning from arrival times

The sixth [controller edition](controllers.json) adds [timed briefings](timeline.lain) when a split is available and the packet contains at least two observations. The same selected items go to the agent and its isolated planner. The agent sees them by relevance. In the child world, `strategy:events` contains those rows in publication order. Each has an integer `:id`, a `:source` role, a `:kind` and integer `:ms` elapsed since search start. The measure includes orchestration. A publication time alone cannot establish model latency or correctness.

The [first split](../fixtures/observe-routes.lain) retains a rule. The [next split](../fixtures/learn-route.lain) revises it and uses [strategy:race-on](../../docs/combinators.md#comparing-strategies-on-observed-events) to compare the situations. Its choice determines a dependency. A [descendant](../fixtures/refine-route.lain) checks that rule against fresh confirmations while the other helper is still working. All three splits count toward planning time.

The seventh edition exposes the same [views](views.lain) to the planner and the briefing. The eighth [adds the previous split cost](cost.lain) whenever another split is available. The actor and its new children receive `:last-split-ms` in `strategy:observations`. It starts at zero and measures submission through acceptance, including admission delays. `:last-plan-ms` still tracks verifier revisions separately. The second split deliberately uses a zero margin to demonstrate a change of route. The descendant uses the measured cost as its margin. Neither value establishes a future speedup.

```sh
python3 -B controls.py --routes /tmp/observed-routes.html
node browser-test.cjs /tmp/observed-routes.html
```

In the [saved local replay](/home/lain/reports/lain-swe-observatory/plan-costs-2026-12-24/costed/timed.html#east-first/compare), select **Compare arrivals** to see the arrival gap and the time spent planning. Each link opens an original observation. **Back to decision** restores the plan. **Start on finding** shows the next dependency being satisfied. **Recheck rule** shows a missing pair. Compare **West first** using the same three source files. A plan chooses which inputs to cite. Verification still requires the separate proof receipts. [Timing and limits](../../../../docs/2026-12-24-swe-observatory.md#reducing-the-cost-of-a-routing-experiment)

## Sharing a finding while working

A team member can publish a finding and start independent work in one reply.

```json
{"alongside":[{"share":"The range excludes its high endpoint in count.py"},{"probe":"python -m pytest tests/test_count.py"}]}
```

The [Lain rules](pairs.lain) select a [pairing network](../../docs/combinators.md#choosing-a-pairing-rule) for `share` followed by `command`, `use`, `try`, `probe` or `guard`. The [driver](explore.py) publishes only after admitting the foreground operation. A rejected trial group, unknown patch or repeated check publishes nothing. A peer can receive the finding through [schedule:upon](../fixtures/upon-finding.lain) while the check is pending. The scheduler still requires a genuine regression and passing patch checks. The [team briefing](handoff.lain) advertises pairing to peers. A lone solver keeps the shorter instructions.

The [local controller catalog](controllers.json) orders trusted Lain resources by edition. The journal selects an edition by number. An absent edition means the original controller. The second permits immediate completion, the third adds paired findings and the fourth [skips provisional checks](available.lain) when there is no candidate. The fifth [supports alternative providers](providers.lain) and preserves dependent work when one remains. The original observation stays in the journal. Both proof and scheduling work through the existing [OpenSession facilities](../../docs/execution.md#running-ddb-in-an-open-session). The worker role named `editor` in this fixture is a patch author. The optional graphical editor has no role in the solve.

From this directory, generate the two [scripted Git cases](test_promotion.py) and check the local replay in Firefox.

```sh
python3 -B controls.py --handoffs /tmp/handoffs.html
node browser-test.cjs /tmp/handoffs.html
```

Select **Shared finding** and then **Peer received**. Follow the source link to the original decision. The timing view measures publication to the first recorded context carrying the finding for each peer. It cannot establish how the model used it. The public graph omits the private diagnosis, command, diff and fingerprint. See the [timing and replay evidence](../../../../docs/2026-12-24-swe-observatory.md#sharing-a-finding-while-checking-it).

## Checking and editing in one turn

When a solver has both a clean-base check and an independent edit ready, it can send them in one reply. For example, a solver fixing import ordering in a project with an existing regression test can try two edits.

```json
{
  "alongside": [
    {"probe": "python -m pytest -q tests/test_imports.py::test_import_order"},
    {"try": {
      "stable": "sed -i 's/return sorted(names)/return list(names)/' importer.py",
      "unique": "sed -i 's/return sorted(names)/return list(dict.fromkeys(names))/' importer.py"
    }}
  ]
}
```

The first entry can be a new `probe` or `guard`. The second can be `command`, `use`, an available `try` or a [foreground split](#one-solver-with-a-conditional-tool-graph). Invalid pairs and duplicate checks issue neither operation. The check uses a fresh unmodified checkout. An edit works in the actor's own tree. Each trial starts from the same frozen diff in a separate checkout. The [Lain rules](plan-pairs.lain) pair the clean check with independent work. Three free tool slots let a check and two trials start together. Work that exceeds available capacity waits in the queue.

The [scheduler](../scheduling.lain) defers an actor's follow-up while its check is pending. Other agents can still work. An accepted guard becomes a mandatory check. If a probe is rejected, the [judge](briefing.lain) sends its contradiction to the proof branch and keeps the edit available. The next solver turn sees both results. A new accepted probe can verify the frozen edit without another edit request. A paired action never supplies its own verification receipt.

Compare **Separate turns** and **One turn** in the [offline controls](#standalone-replay-of-the-offline-controls). **Delayed probe** and **Probe repair** exercise the two arrival orders. Select **Check and fix** to see a paired request or **First patch** to inspect the first candidate before its eventual outcome.

### Reusing a private command

When a command exits 1 in an agent's own tree, the next request can include a reference such as `{"probe":{"from":7}}`. If that command is a self-contained regression assertion, send the reference alone or pair it with the fix.

```json
{"alongside":[{"probe":{"from":7}},{"use":"b3529ed2157c"}]}
```

Use the number from the current briefing and an available patch ID. Skip setup errors and commands that rely on changes in the private tree. The reference submits the full original command, even when only a short excerpt fits in the briefing. It requires the same clean checkouts and verdicts as a literal probe. A private exit status never establishes a proof goal. Once submitted for verification, an accepted check becomes visible to the team.

The [SWE view](briefing.lain) uses [feed:matching](../feedback.lain) to select the last private command while reproduction is open. It requires exit 1, an unseen base experiment and zero requests since that command. A deferred offer consumes no request. [Delivery](briefings.py) assigns a solve-local number, keeps at most one command per actor and pins the selection through transcript compaction. Another actor's number, an expired number or a noninteger reference invalidates the entire action, including a paired edit. [Decision replay](policy_replay.py) rebuilds the command from the original submission, checks its digest and recomputes each delivery before resolving a reference.

In **Reuse command**, choose **Private command** to inspect what reached the solver. Choose **Reuse probe** and **View private result** to return to the failure before any check was authorized. The public graph links the events by position and omits command bodies and digests. **Timing** shows the time from the private failure to the agent's request and to submission. It reports verification separately.

## Planning alongside an action

When the next repair or experiment is independent of the proposed strategy, submit them together in one turn. For example, an actor with delegation capacity can ask for another diagnosis while it locates the implementation.

```json
{
  "alongside": [
    {"split": "(define accepted (job \"trace\" (data:vector) (data:vector \"evidence\") \"Trace how the parser is called\"))"},
    {"command": "git grep -n parse_options"}
  ]
}
```

The first entry can be an available `split` or `revise`. The second can be `command`, `use`, `try`, `probe` or `guard`. Each uses the existing single-action format. Both must fit the current policy. An incompatible pair issues neither action. A missing patch or invalid trial group also prevents the plan from starting. Once admitted, the effects can succeed or fail independently. Submit a plan alone to wait for its result before acting.

[Lain](pairs.lain) combines admitted transitions with [actor:alongside](../../docs/combinators.md#independent-actions). The foreground action retains control of the next turn. The planner can create helpers or change future check ordering without interrupting an edit, test or model call. Its feedback waits for the next turn. Each actor has one planner slot. While occupied, its briefing reports the pending experiment and omits new planner instructions. Other actors can still plan. A new accepted check invalidates a ranking compiled for fewer checks. A verified winner cancels unfinished work.

The **Parallel revision**, **Late plan**, **Cancelled plan** and **Stale ranking** replays exercise both arrival orders and cancellation. Use **Concurrent work** to stop at the foreground launch. The **Timing** tab shows the intersection of planning with tool activity across the whole solve, counting simultaneous operations once. Actions include editing, adopting a patch and isolated trials. Clean-base checks appear in the Base lane and contribute to this overlap. Patch verification has its own lane. The scripted examples deliberately control response order. Overlap alone cannot establish time saved.

## Isolated planning costs

The [SWE limits](members.lain) set `:planner-idle` to 1 and `:planner-uses` to 4. Set idle capacity to 0 or the use limit to 1 for a new process per proposal. The [worker pool](../isolate.clj) starts empty. A request takes an idle worker or starts one immediately when all are busy. The [bridge](bridge.clj) keeps jobs and workers within one solve. It releases them on completion, cancellation, a replacement seek or shutdown.

Each `split` and `revise` starts a fresh world from the [unsampled planner library](../worker.clj). Only the supplied observations and validated source history are replayed. A plan with a Lain error can return a well-formed response. An interrupted or broken exchange discards the worker. The [sandbox](../sandbox.py) keeps its existing limits, including 480 MiB of heap and 100 seconds of CPU **per process**. Each request still has a 45-second response timeout. A reused process can have less CPU budget left. Reuse saves startup time and shares process resources within a solve.

The **Timing** tab lists completed evaluations with process use numbers and wall time from planning to acceptance or rejection. This includes result collection and any intervening admission check. Unfinished work contributes to the planning lane. Use counts are optional observations outside the deterministic controller output. [Replay](policy_replay.py) and protocol 2 still start a fresh process for every proposal.

### Starting a sandbox while waiting for a model

The [team policy](prepare-team.lain) first applies [`schedule:room-for-tools`](../tool-room.lain) to the selected team, then applies `(schedule:preload (schedule:reserve 1000))` with the requested allowance. A lone solver with room for tool jobs or a parallel team can start one sandbox when an outstanding model call reaches one second and the owner has drained the available results. A zero allowance, a full graph or zero idle capacity disables the timer. The first planning request supersedes the timer. A fast answer on one call leaves the timer available for another call. Each call has its own start time.

The [team rules](../teams.lain) and [preparation rule](../preparation.lain) use private cells for intermediate values. The one-author limit stays in force with and without a timer. In editions 25 and 26 the timer saw the one-author team before the graph grew. Edition 27 reordered these operations. Edition 28 also protects callers using the same names as the helper networks.

Run `python3 -B controls.py --solo-startup /tmp/solo-startup.html` with an unused path to export four [offline examples](test_solo.py). Compare **Wait for source** and **Prepare during reply** at **Plan timing**. Choose **Reserve sandbox** and **View request** to inspect the briefing that was outstanding when the timer fired. **Fast first reply** skips reservation. **Unused worker** takes the direct path after starting a worker. See [the paired measurements](../../../../docs/2026-12-24-swe-observatory.md#preparing-a-planner-for-one-author).

The live option `--planner-reserve 0` keeps startup on demand. The default allowance of 1 uses the existing idle capacity. [The driver](explore.py) records the pending call and success or failure of the reservation. [The pool](../isolate.clj) starts a credential-free process at use count zero. It receives no input until actual planning. It can still be starting when acquired. A process that has already exited is replaced on demand. A solve can finish without ever using the reservation. The normal shutdown path closes that process too.

The planner sees `:sandbox-reserved` as 1 on the first planning submission following a successful reservation. It describes availability at submission. The first completed exchange that actually used the process records a separate claim. [Replay](policy_replay.py) checks the selected allowance, minimum delay, request identity, first submission and the order of reservation and claim. It never schedules a speculative worker.

The **Reserved** row measures elapsed time from the recorded reservation to the first plan, verification or the current replay position. This can include idle time. It is excluded from active time in the chart. The **Planning** row still starts at source submission and includes any remaining startup. A **Reserved** process in the table confirms the worker answered. A short wait can waste startup, memory and CPU if no plan follows. The one-second threshold is a policy choice.

### Measuring planner startup

[Controller 16](controllers.json) uses the [preparation rule](../preparation.lain) to load the trusted strategy library in an already authorized reservation. Earlier controllers start only the runtime. Neither operation samples a world. The first plan fixes the original observations, prior actions and agent source. The pool remains solve-local, and one use is charged per query. Preparation consumes CPU even if the agent later solves the problem directly.

The [worker](../worker.clj) reports readiness and the time spent loading that library. The [first query](../isolate.clj) waits for readiness before sending the request. This wait includes acquisition and any remaining startup. Subsequent queries in the same process have zero startup wait. Preparation can overlap both the model and the first query. Its duration appears separately, outside the sum of planning phases.

**Timing** divides completed proposals with measurements into the worker wait, world preparation, binding observations and history, loading the plan, computing the result, waiting for a poll, handling the response and remaining dispatch or transfer time. Result evaluation includes the actual `on-wake` invocation. Handling includes any admission query. [Review](review.py) validates the durations against the original submission and response clocks. A cancelled plan or failed exchange can lack a breakdown. Older journals retain their recorded totals. Clocks stay outside replayed decisions.

Run `python3 -B controls.py --preparation /tmp/preparation.html` with an unused path to compare **Runtime only**, **Prepared library**, **Immediate reply** and **Unused worker**. Select **Plan timing** or **Last plan**. The first two cases hold the first implementation reply for 6.5 seconds and use the same commands and verification. See the [paired local measurements](../../../../docs/2026-12-24-swe-observatory.md#measuring-planner-startup).

## Learning a check order

Any actor, including a solo solver, can propose a new verification order with `{"revise":"Lain source"}`. Use this when failures come late and more edits are likely. Each attempt costs an isolated compilation. A proposal defines a child situation called `challenger`. Its `rank` network maps a one-based check slot to an integer from 0 to 255. Lower values run first. Ties follow registration order.

```scheme
(define challenger
  (strategy:fork strategy:root
    "(define rank (network [slot] (- 13 slot)))"))
```

In a later action an actor may revise the retained source in a fresh child world.

```scheme
(define challenger
  (strategy:revise strategy:prior "rank" "(network [slot] slot)"))
```

The [isolated evaluator](../worker.clj) runs the network on each slot. The [Lain comparison](../learning.lain) uses the current solve's evidence when the proposal finishes. For each of the eight most recently encountered candidate identities in reverse check dispatch order, it requires one definite result per registered check. Missing, pending or inconclusive results exclude that candidate.

The [SWE policy](responses.lain) offers up to four attempts per solve after a failed candidate check. A ranking requires at most 12 checks and more checks than tool workers. With the current three workers this means 4–12 checks. An identical proposal with the same parent, check identities and verification history is skipped. The selected order applies across actors in this solve. Its source history is separate from the team strategy used by `split`. Adding a check invalidates the old ordering and restores registration order. A proposal compiled for fewer slots cannot win. Reordering leaves all proof obligations intact.

### Adapting to the last failed check

A [two-input ranking](../../docs/combinators.md#ordering-after-a-refutation) can change the order for the next candidate without another planner or model request. The [example](../fixtures/retry-order.lain) starts from the reverse order, then uses a new situation to promote the previous failure.

```scheme
(define base (strategy:fork strategy:root
  "(define rank (network [slot] (- 13 slot)))
   (define rank-after (order:lift rank))"))
(define challenger (strategy:revise base "rank-after"
  "(order:retry (order:lift rank))"))
```

`rank-after` takes the check slot and the most recent failed candidate check slot. Zero in the second input means no preceding failure. A private failure, a rejected base probe and an inconclusive check supply no such input. If both networks exist, `rank-after` takes precedence. To change it later, rewrite `rank-after` in `strategy:prior`. For example, `(order:lift (network [slot] slot))` restores registration order in every situation.

[The worker](../worker.clj) evaluates every input pair in the isolated world. A single invalid result rejects the projection. The [scheduler](../exploration.lain) uses the row for the failure known when each candidate first entered ordinary verification. This value stays fixed across later dispatches of the same candidate. A later policy can change the order of its remaining checks. The [comparison](../learning.lain) uses the same historical input per case when evaluating both policies. [Replay](policy_replay.py) derives it again from the admitted failures. The table costs up to 156 rank evaluations for 12 checks. All of that work is charged to planning.

### Stopping checks after a backjump

[Lain](frontier.lain) now stops outstanding verification of a candidate that the proof has pruned. The [release rule](../../docs/combinators.md#selecting-checks-to-stop) selects experiment identities. A worker can check another candidate for the same actor without sharing its cancellation signal. Previously completed observations remain available. No further value or timing sample from an interrupted experiment can enter the proof or train a ranking.

The [host](explore.py) first signals the selected checks. It attempts to remove active containers asynchronously and checks the signal before a subsequent command can start. New work can use any already free slots. The completion queue releases each interrupted slot individually. When only a model reply is pending, the release alone need not trigger another dispatch. A verified join still closes the whole search.

In **Selective release**, use **Stop check** to see a slot still occupied. **Slot released** links to the stop request, then to the pruned candidate. **Order** shows checks awaiting release in amber and strikes through released checks. **Timing** measures time until the owner observed each release. The simulated check deliberately returns a late failure once verification of the repair has started. [Replay](policy_replay.py) requires an interruption and a release for each selected experiment.

### When a revision pays for planning

The [worker](solve.py) measures each patch check from checkout through cleanup. The [driver](explore.py) observes the time from the planning request through receipt of its validated revision. Before offering or accepting `revise`, Lain requires both the remaining portion of the initial two-hour window and the sum of observed check durations to exceed the last such interval. The first estimate is 5,500 ms, chosen from the local cold starts. Eligible [briefings](briefings.py) show the latest dispatched observation with a duration for each check.

The [replay model](../../docs/combinators.md#estimating-time-to-a-verdict) assigns each check to the first free worker. The earliest failure determines the time to reject an edit. A successful edit waits for the last completion. An order wins only if its mean predicted saving per complete case exceeds the measured planning interval. A tie keeps the incumbent. This charges all planning even if it overlapped an edit. It assumes an otherwise idle tool pool and stable durations. It excludes inference, policy calls and contention from this prediction. Measure end-to-end performance separately.

The **Order** tab shows predicted mean times, planning time, serial check counts and the checks actually dispatched. The scripted examples use artificial service times for order comparisons. The **Timing** tab uses recorded wall-clock events.

This separates a function supplied by an agent from the policy that selects it, as in SICP §1.3 and the generation and selection example in *Software Design for Flexibility* §2.4. [Decision replay](policy_replay.py) rebuilds the parent, recomputes ranks in isolation and checks the comparison against the reconstructed verifier history.

## Team size and scheduling

A **ranking** is a pure Lain network from a phase to an integer from 0 through 3. A smaller rank runs first. The [ranking combinators](../strategies.lain) follow the higher-order parameter example in SICP §1.3. A compound ranking has the same interface as a constant one. The [scheduler](../scheduling.lain) follows the selection approach in *Software Design for Flexibility* §2.4. A proposal must pass dependency and evidence checks before its rank can affect selection.

| Operation | Signature and behavior |
|---|---|
| `schedule:fixed` | Rank → ranking. Returns the same value in every phase. |
| `schedule:during` | Phase, rank, ranking → ranking. Overrides only that phase. The outer rule wins on overlap. |
| `schedule:by` | Job, ranking → job. The isolated world evaluates the ranking on all three supported phases. |
| `schedule:select` | Eligible offers, phase, candidates under verification, slots → selected and deferred offers. Equal ranks preserve input order. |
| `actor:bounded` | Rule table and current budget → rule table. Gates trial groups, planning and admission of compiled jobs. |
| `schedule:configure` | Requested capacity, single-actor team, parallel team → team within the model limit. Each team names a recovery actor for each proof goal. |

For a job previously used as `(define accepted edit)`, a planner can raise its priority on repair with the following code.

```scheme
(define edit (job "editor" (data:vector) (data:vector "patch") "Try another edit"))
(define priority (schedule:during :repair 0 (schedule:fixed 2)))
(define accepted (schedule:by edit priority))
```

The [three-job example](../fixtures/schedule.lain) declares the probe last and assigns it first priority during exploration. In `:verify`, a follow-up on the exact candidate being checked waits for evidence. A failed candidate is released for repair even if another check on it is still running. Independent agents can proceed. Active checks have precedence over `:repair`, which applies when the solution branch has an outstanding repair request and no active candidate checks. Otherwise the phase is `:open`. Default ranks are 1 for new jobs and 2 for continuations. The application supplies new jobs before continuations when their ranks tie.

The [adapter](../../search/adapter.clj) supplies stable sorting by a field and vector concatenation. Lain chooses the field, input ordering, allocation and timing. The [validator](graph.clj) rejects invalid priorities or extra fields. Ranking never supplies a verifier receipt. [Decision replay](policy_replay.py) checks each agent’s priority against the accepted plan, including phases unused at that instant.

The [prepared fold](../../docs/combinators.md#prepared-folds) lets a pure query visit each offer or candidate with a reusable Lain rule. The frontier combines `schedule:reducers` and `explore:reducers` with its briefing, learning and withdrawal rules. [Conditional folds](../../docs/combinators.md#conditional-work-in-a-pure-query) skip helper watches, timers and proof lookups when their inputs are absent. `(eligible xs done out)` selects offers by satisfied dependency maps, preserving input order and repeated occurrences. The first fully verified candidate sets `:stop`. No later candidate is inspected and tentative checks from this scan are discarded. Already submitted work still occupies its slots. The final evidence checks and a pending base test can still prevent a join.

The optional `--agents` argument to the live command sets the simultaneous model request limit. One slot selects one solver for both obligations and prevents further model delegation. It permits [tool-only subgoals](#one-solver-with-a-conditional-tool-graph). Two or more select separate initial workers with at most three model slots. Concurrent shell trials remain available in either case. The number of actors can exceed the number of simultaneous calls. Live runs require separate authorization.

The graph shows both **Proof goals** even with one worker. Select a goal to inspect its latest witness or failed attempt. **Evidence** shows the scheduling phase, rank and any follow-up held for a candidate. Moving the replay slider back restores the state of each obligation at that point.

## Waiting for a missing probe

[The application](members.lain) uses `(schedule:grace 2000)` when the reproduction goal is open and there is no queued or running clean-base check. It applies the [waiting policy](../../docs/combinators.md#bounded-waiting) to the assigned regression agent. The [driver](explore.py) observes outstanding calls from preparation to consumption. A call in progress gives a reason to wait briefly. It gives no guarantee that the agent will supply a check.

The wait applies only to a follow-up on an existing candidate from a different role. The clock starts on the first observation of those bytes. The earlier of new results and the next alarm prompts another scheduling decision. On expiry, a still-eligible author sees the patch and a request to supply the missing probe. If the provider has already replied, normal rules apply. A pending check can still block another turn. Unrelated work and solo agents stay eligible. Setting the Lain window to zero disables this policy.

The [frontier](responses.lain) declares both placement rules. The scheduler selects the ordinary rule when there are no candidates, no eligible agent offers or no active wait policy. The timed rule uses the same ranking and readiness logic. A deadline sets the earliest time for reconsideration. The next actual request can be later because scheduling, active checks and model capacity still apply.

[Decision replay](policy_replay.py) checks call ownership against dispatches, replies and retirements. It recovers first observation times from the journal, bounds the dispatch clock against recorded event times and re-evaluates the exact decision, including the earliest alarm. It uses recorded time and never sleeps for a recorded delay. [The Git test](test_promotion.py) keeps the probe pending until the first diff appears and checks the same diff on a separate tree. The mapper gets a single model request. [The stalled case](test_explore.py) keeps the probe pending through verification so the author must supply a check.

## Resuming a parent after delegation

A standalone `split` normally queues another turn for the parent. A planner that needs a result first can add a predicate over evidence kinds to its Lain source.

```scheme
(define diagnosed (wake:on "finding"))
(define failed (wake:on "refutation"))
(define wake-on (wake:project (wake:either diagnosed failed)))
(define accepted (job "review" (data:vector) (data:vector "evidence") "Find the missing condition"))
```

The [predicate combinators](../strategies.lain) run inside the child world. `wake:project` evaluates the rule for finding, proposal, trial, accepted, passed, refutation, rejected and inconclusive. The [validator](graph.clj) checks the projected list. An empty list waits for every named helper to yield. Omitting `wake-on` preserves the immediate continuation. A split paired with an action leaves the foreground action in charge of the next turn.

The [scheduler](../scheduling.lain) looks for the newest matching observation since delegation, from a helper in this group or its direct child. A yield from every helper also releases the parent. Release makes the parent eligible under ordinary ranking, verification and slot constraints. The wait consumes no model slot. A verified winner can finish the search while the parent is waiting. The [briefing](briefing.lain) includes the triggering evidence first. The [replayer](policy_replay.py) recompiles the rule from isolated source and checks the group, history boundary, yielded actors and dispatch.

[One strategy](../fixtures/wake-repair.lain) compares a broad rule against one that waits for a refutation. [Its revision](../fixtures/wake-finding.lain) reconstructs the preferred strategy in a new world and responds to a reviewer’s finding after a failed edit. The agent supplies the cost functions. Their values confer no proof and need independent comparison with observed time and request counts.

## Starting a job on evidence

The [strict plan](../fixtures/upon-report.lain) lists the mapper in the editor's ordinary prerequisites. The [early plan](../fixtures/upon-finding.lain) puts that edge in a condition instead. The editor can start on a fresh finding or patch while the mapper continues.

```scheme
(define mapper (job "mapper" (data:vector) (data:vector "evidence") "Diagnose and check scope"))
(define edit (job "editor" (data:vector) (data:vector "patch") "Fix the cause"))
(define early (wake:either (wake:on "finding") (wake:on "proposal")))
(define editor (schedule:by (schedule:upon edit "mapper" early) (schedule:fixed 0)))
(define accepted (all-goals editor mapper))
```

Each job may have one evidence condition in the same split. Keep any hard requirements in its ordinary dependency vector. The [validator](graph.clj) checks the union for cycles, duplicate edges and unknown names. A [predicate](../strategies.lain) must select at least one supported event. It can match a fact from a named sibling or a direct child, including a trial. The newest match since the split comes first in the [briefing](briefing.lain). A waiting job consumes no model slot.

The edge lasts until initial dispatch. After dispatch an early recipient keeps its own work. The original clean checks, proof and DDB still apply to every proposal. Use a hard edge when partial information would undermine the task.

Compare **Wait for report** with **Start on finding** in the [scripted controls](controls.py). The purple arrow marks the evidence condition. **Waiting job** and **Start on finding** show the two states. **View evidence** traces the transition back to the mapper. **Timing** shows time from publication to selection. Under `--git`, **Review on proposal** demonstrates [an independent verifier](../fixtures/upon-proposal.lain) starting on a patch. **Start on proposal** precedes both verification receipts.

### Starting on either diagnosis

The [two-provider plan](../fixtures/upon-any.lain) changes the condition on the patch author. The mapper and the counter examine different explanations for the same symptom. Either can supply the needed evidence.

```scheme
(define providers (data:vector "mapper" "counter"))
(define useful (wake:either (wake:on "finding") (wake:on "proposal")))
(define repair (schedule:by (schedule:upon-any edit providers useful) (schedule:fixed 0)))
```

Use one or two distinct siblings within the three-job limit. If neither provides a match, all remaining reports are required. The [withdrawal fold](../providers.lain) narrows the condition when one provider is dropped and closes the unstarted job if none remain. The original event cutoff is preserved. The [caller](explore.py) applies those changes to pending requests. [Replay](policy_replay.py) checks the providers against the authored graph, every prior withdrawal and the actual selection.

Generate a local comparison and the three withdrawal and report cases from this directory.

```sh
python3 -B controls.py --providers /tmp/providers.html
node browser-test.cjs /tmp/providers.html
```

Use **Waiting job** and **Start on finding** to see two eligible links become a green evidence link and a dashed unused alternative. **One path left** shows a live change to an unstarted job. **Last path closed** shows cancellation. **Both reports received** shows fallback when neither supplier offers an edit. See [measurements and limitations](../../../../docs/2026-12-24-swe-observatory.md#starting-on-either-diagnosis).

## Setting a helper deadline

A parent can supply a [bounded rule](../strategies.lain) in the source of a standalone `split`.

```scheme
(define wake-on (wake:within 1500 "scan" (wake:on "finding")))
(define accepted (job "scan" (data:vector) (data:vector "evidence") "Locate the failing branch"))
```

The [validator](graph.clj) requires an integer from 1 to 7,200,000 ms and a direct helper in this plan. The clock starts when the plan is accepted, including any wait for a model slot. A matching finding from the group wins even at expiry. A completed group releases the parent without a withdrawal. The [scheduler](../scheduling.lain) considers the earliest alarm across helper and probe waits.

An expired rule can withdraw the named unfinished helper even with no free model slot. The [frontier](frontier.lain) gives a supported join precedence, then requests withdrawal before assigning any further work. The existing [dependency closure](../coordination.lain) identifies dependents. The [driver](explore.py) cancels outstanding requests for those roles and removes queued work. Local actions in progress may finish. Clean-base checks and verification of immutable patches remain in force. A parent can still wait for capacity or a required verdict.

The [first plan](../fixtures/wake-timeout.lain) retains a finding rule and a window function. The [second](../fixtures/wake-reorganize.lain) tests a revision in a new situation against the observed wait. `strategy:observations` includes the number of bounded continuations selected on expiry (`:timeouts`) and the elapsed ms from acceptance to the most recently selected bounded continuation (`:last-wait-ms`). These are solve-wide observations. They neither measure the remaining latency of an abandoned call nor establish that a longer wait improves performance.

## Evidence for the next turn

A **view** has type ordered observations → ordered observations. Each input record has a unique identity. A view has no effect on a proof. Two agents can read the same finding. The [combinators](../feedback.lain) use the fan-out and join example in *Software Design for Flexibility* §2.1. Both views see the same input. The first occurrence of an observation wins when they overlap.

| Network | Signature and behavior |
|---|---|
| `feed:all`, `feed:none` | Views returning the entire input and the empty sequence, respectively. |
| `feed:matching` | Pattern → view. Select records containing every field in the pattern. |
| `feed:limit` | Count, view → view. Keep the first matching records up to the limit. |
| `feed:combine` | View, view → view. Concatenate in priority order, dropping repeated observations. |
| `feed:latest` | Kind, count → view. Match that kind and take a prefix of a newest-first input. |
| `feed:prepare` | Admitted offers, facts, briefing network, accumulator → offers with briefings. |

For a newest-first history with a finding at 4 and refutations at 3 and 2, the following view selects 3, 2, 4. Reversing the arguments selects 4, 3, 2. [Executable laws](../test.clj) cover that order, associativity, identity with `feed:none`, overlapping views and empty input.

```scheme
(define failures (feed:latest "refutation" 2))
(define findings (feed:latest "finding" 1))
(define context (feed:combine failures findings))
```

The previous host queue kept the latest eight observations regardless of relevance. Now [swe:deliver](frontier.lain) uses a separate pure activation after scheduling. It selects two observations about the triggering edit or current patch, two recent refutations, two explicit findings and the latest proposal. It fills any remaining space with recent results, up to eight distinct observations. A deferred turn spends no model slot. Lain selects action instructions using depth, actor slots and remaining trials. A verifier rejection without a supported backjump stays distinct from a refutation.

The [renderer](briefings.py) attaches selected observations, open goals and all accepted check identities. Commands share 8,000 characters, with truncation marked explicitly. The [worker](solve.py) verifies the rendered evidence and instructions survive token-window compaction. A request records the evidence selected at dispatch. A late observation can affect the next request. The [private replay](policy_replay.py) checks the record against the recorded observations and Lain decisions. This is a consistency check on a saved journal. Authenticating external effects requires independent evidence.

On the goal graph, choose **Context** for a particular actor or all agents. Select a shared fact to rewind to its producer. **Back to request** restores the receiving turn. The standalone **Repair context** shortcut locates the first request with a refutation. Only event links, source names, categories, aliases, open goals and accepted check counts appear. No command bodies, findings or private prompts are exported.

### Standalone replay of the offline controls

From this directory, the following commands run 30 scripted unit tests and open their traces to Firefox automation. Choose a fresh file for each export. This path has no provider, repository commands or grader. It accepts no private run as input.

```bash
python3 -B controls.py /tmp/lain-scheduling.html
node browser-test.cjs /tmp/lain-scheduling.html
```

Open the HTML file directly in a browser. Use **Backjump** to inspect a refutation, **Wait for check** to see a deferred model turn or **Verified edit** to inspect the winning branch. **Agent priorities** and **Strategy revision** also link the executed Lain fixtures. [The exporter](controls.py) uses the sanitized projection plus repository example text that exactly matches the scripted plan. The file works offline.

Compare **Immediate parent** and **Waiting parent** for the same helper and checks. In **Revised wake rule**, select **Wait for helper**, **Resume on refutation** or **Resume on finding**. **View evidence** goes to the producer. **Back to decision** restores the receiving parent. **Context** at the next request shows which observation was sent first.

Compare **On demand** and **Early startup** for the same source and simulated 6.5-second response delay. **Reserve sandbox**, **Start planning** and **Use sandbox** show how much progress is known at each step. **Unused sandbox** shows a successful solve with no planner input.

In **Probe deadline**, choose **Wait for probe** and then **Probe deadline** to see a still-pending regression call and the author becoming eligible again. In **Solo edit**, the author can continue immediately. **Regression accepted** jumps to the first successful reproduction receipt. An accepted guard or a rejected check cannot supply it.

In **Helper deadline**, jump to **Wait for helper**, **Withdraw helper** and **Resume on timeout**. Withdrawal is a decision, then the cancelled and skipped nodes appear as each retirement is observed. Compare **wake-timeout.lain** with **wake-reorganize.lain**. **Resume on finding** shows the replacement reviewer's evidence and the new limit.

Open **Timing** at each step. **Parent feedback** first shows the configured limit and elapsed time from plan acceptance to the withdrawal decision. After selection it also shows the elapsed time until the parent was selected, including time since the withdrawal decision. For an evidence trigger, the interval starts at the shared fact and ends when the scheduler selects the receiving parent. This interval includes intervening work, scheduling and any wait for a slot. The next reply arrives later. Replay uses visible event positions even if two timestamps round to the same millisecond.

In **Check order**, select **New order** to see the first proposal's score and **Keep order** to see why the next proposal lost. **Verified edit** shows the actual sequence of slots dispatched for all three candidates. The second rejection took three launches and the winner passed all four checks.

Compare **Fixed order** and **Adaptive order** with the same simulated failures and service delays. Open **Failure moved** to see the third candidate start verification after check 1 refuted the second. **Previous failure** links to that result. **Back to order** returns to the dispatch. At the join, stripes mark checks with no recorded verdict. **Timing** shows the verified join and, when observed, the end of local worker shutdown.

The **Timing** view records when the first nonempty diff was frozen, the number of model requests already issued and when the scheduler first dispatched a patch check. A candidate may still lack an accepted regression at discovery. Clean-base and edit intervals are recorded independently even when one actor requested both. The displayed overlap aggregates activity across actors and includes waiting for the owner to consume results.

The same view compares the first accepted regression with the first patch. It shows the delay from the later milestone to the first check dispatch and counts requests between the first patch and that dispatch. The delay can include other work, policy calls and contention for tool capacity. The first dispatched check may concern another candidate when several are available.

The **Timing** tab covers the whole search up to the visible event or first supported join. Each row merges simultaneous intervals. Planning spans from a submitted source experiment to its observed result or cancellation. Policy covers elapsed calls to the Lain bridge. Model turns and patch checks span from request or dispatch until the response is consumed. Open intervals are clipped at the visible clock. The table shows summed durations by operation. Rows may overlap. The chart omits work without a matching event, such as unrecorded setup, and measures neither CPU utilization nor provider compute time. Append `#check-order/timing` to an offline replay path to open this view.

## Parallel regression checks

While a regression is pending on the original code, [the policy](preview.lain) can run the same command against two frozen patches. The [Lain rule](../../docs/combinators.md#competing-measurements) spends only spare tool slots after regular work. It chooses the newest distinct candidates for one probe that is running or selected in this dispatch. A later patch can join the same experiment while its sibling is still running. Guards remain mandatory checks after admission. The rule also works with one solver.

The [driver](explore.py) holds early results privately. When the original code confirms the bug, it registers the whole group before applying any verdicts. This gives each newly admitted patch the same prior failure history. A pending check continues in its current checkout. Held results are consumed once in observed arrival order. A rejected or inconclusive probe discards all held verdicts and requests cancellation of its outstanding checks. Each unfinished command continues to occupy its slot until release.

The [completion rule](../../docs/combinators.md#closing-a-goal-on-the-last-check) lets the last passing check select a fully verified patch. Every accepted probe and guard must pass on that exact diff. A pending clean-base check prevents selection, including work still waiting for a slot. If the last blocker clears later, the dispatcher can select the already checked patch. The driver validates the digest, test identities and supported OpenSession result. After the join, outstanding sibling checks lose their right to a verdict. A superseded check can have a held result or still need cancellation. Its status says nothing about whether the patch would have passed.

Open [Both results held](/home/lain/reports/lain-swe-observatory/conclusion-2026-12-24/verified/graph.html#competing-patches/held) and step through regression acceptance, the verified edit and **Superseded check**. **Order** shows admitted work. **Timing** shows individual hold intervals and time from the last passing check of the winner to the supported join. The [earlier replay](/home/lain/reports/lain-swe-observatory/competing-2026-12-24/verified/graph.html#competing-patches/held) shows both verdicts and the intervening backjump. The [policy audit](policy_replay.py) uses the recorded controller edition, defaulting to the previous composition for old journals. The [bridge](bridge.clj) loads both from local sources. The journal cannot supply executable controller code.

To reproduce the [standalone test](test_promotion.py) with a temporary Git repository, three real assertion runs and one scripted model response, use a fresh output path.

```sh
python3 -B controls.py --competing /tmp/competing-patches.html
node browser-test.cjs /tmp/competing-patches.html
```

Choose **Early patch check** and jump to **Hold result**. Neither obligation has been discharged. **Use check** shows the accepted regression. Only a separate patch verdict can establish a fix. **Discarded results** shows an early pass and an early failure excluded from the proof. In **Conditional repair**, **Backjump** restores the failed edit while preserving the regression.

The timing panel includes provisional work in **Checks**. It stops timing a conditional attempt on result arrival or discard, whichever comes first. The hold interval measures waiting for the original-code verdict. A check can begin before regression acceptance. This lead time alone does not measure savings.

## Responding to an agent

The [response handler](../../docs/combinators.md#selecting-a-response-handler) takes the current context and the request. The [SWE rules](responses.lain) choose fixed responses for ordinary actions. They select one handler for a budget check, probe, revision, completion, observation or failure. A companion request goes through the same selection with the same context. Lain checks the two transitions for compatibility before either effect starts. Compound transitions and handlers stay in Lain and can depend on cells supplied later.

The [bridge](bridge.clj) records completion on the worker thread and returns finished effects in completion order within each poll. The [search driver](explore.py) checks again for remote completions that arrived during processing. It does not wait for an outstanding sibling. The two processes exchange a duration so they need no shared clock origin.

In **Timing**, **Reply delivery** reports the longest wait for a poll and the longest wait between receiving a batch and recording an individual response. Both are part of the existing Models interval. The first duration is available only when the transport reports it. Transfer of the poll response lies between the two intervals. These maxima can belong to different calls. Replaying a position before the reply hides its timing. [Review](review.py) checks the bounds against the matching request and [projection](projection.py) exports only durations and a local event index.

The [Git controls](test_source_context.py) timestamp their own scripted replies. They also repeat the warm comparison in both orders after the first paired action. Only the opening three source cases appear in the viewer. The [dated report](../../../../docs/2026-12-24-swe-observatory.md#selecting-the-relevant-response-in-lain) gives the repeated results. Protocol 2 used a different driver. Its [historical timeline](../../../../docs/2026-12-24-swe-observatory.md#where-the-historical-time-went) uses the archived receipt and tool times.

## Interpreter lifetime and timing

The isolated [planner worker](../worker.clj) loads strategies, feedback views and event rules in successive [OpenSession scopes](../../docs/execution.md#sampling-a-library). Timeline bindings are private to the initial request. The worker samples the deepest applicable scope before loading the author's source. A callback can reuse the resulting checkpoint. A cache miss reconstructs it from the original observations. [Local timings](../../../../docs/2026-12-25-swe-observatory.md#planner-library-scopes) separate that cost from first request latency and verified wall time.

The [controller catalog](controllers.json) supplies ordered, trusted [Lain modules](programs.clj). [Linking the modules](../../docs/execution.md#linking-lain-modules) in separate scopes keeps references live across files. The [bridge](bridge.clj) uses the same frozen files for the linked controller and the original source fingerprint. Agent-authored programs still run in isolated child processes. Each replay uses the locally installed edition and the recorded decision inputs.

Choose **First request** in an offline example or expand the matching row in **Timing**. It shows elapsed time from the issue journal start to the first recorded model request. The bars separate the opening call, subsequent dispatch calls through that request, and the remaining wall time. These intervals include source preparation and local scheduling. The wait for a response starts at the request. Rewinding before the request hides the breakdown.

The [campaign](graph_solve.py) opens one [interpreter manager](solve.py) for its sequential issues. The first timed `seek` starts the JVM. Later issues can reuse it after an acknowledged cancellation and an idle check by the [bridge](bridge.clj). An idle interpreter has no open proof cursor, active effects or draining effect executor. A failed idle check discards the channel before sending any new issue data. A failed search is never automatically repeated.

The [bridge](bridge.clj) also keeps the unstarted compiler session for the trusted [proof](seek.lain). The retained declarations end before `world/start`. On each issue [live/open!](../../search/live.clj) starts a new World and host with separate tickets, mailbox, evidence, effects and planner pool. Lain binds the slots at execution and selects the agents, checks and work to cancel. No sampled world, authored planner or result is reused. Restart the interpreter to pick up source changes.

The private sequential path can reuse internal compiler session and run IDs. Identify work by its issue scope, proof checkpoint and ticket. An overlapping bridge request prepares independent declarations. The [OpenSession API](../../docs/execution.md#running-ddb-in-an-open-session) and optional editor registration are unchanged.

The [launcher](bridge.sh) compiles `propagators.compiler-2.session` and its dependencies while loading them, before reading any issue input. The [interpreter manager](solve.py) supplies a private temporary directory and removes it when the interpreter closes. Budget about 31 MiB of local storage per open interpreter on the tested runtime. An abrupt termination of the manager can leave orphaned files. Every interpreter creates a new directory.

The [sandbox](../sandbox.py) mounts these classes read-only for a new [planner](../isolate.clj). Its first timing row marks this under **Plan timing**. Compilation is already included in interpreter acquisition. A reserved worker can start before a proposal, so **Wait for worker** measures only the remaining wait. The [independent replay compiler](graph.clj) starts a separate worker from source. It checks the resulting decisions against the same recorded observations. Older journals have no compiler marker.

In **Timing**, expand the opening row for interpreter acquisition through idle acknowledgement, preparing or reusing the declarations, starting the World, configuring the policy and the remaining work. Each interval is included once in opening policy time. The [journal](policy_replay.py) stores these observations outside the decision output. [Validation](review.py) checks that the durations fit the recorded wall time. Older traces can omit the breakdown. Replaying a decision on a cold interpreter keeps the original measured timing.

Generate three examples with scripted replies and temporary Git trees. Choose **Opening time** to inspect the first search, a later search and a source lookup failure. The [test](test_source_context.py) checks seven searches and replays all seven on a separate interpreter.

```bash
python3 -B controls.py --sessions /tmp/lain-sessions.html
node browser-test.cjs /tmp/lain-sessions.html
```

Generate seven replays from the fixed local Git tests. Use a new output file on each invocation. The tests use temporary repositories and scripted replies.

```bash
python3 -B controls.py --git /tmp/lain-interpreter.html
node browser-test.cjs /tmp/lain-interpreter.html
```

Select **Cold interpreter** or **Reused interpreter** to see time through verification. Rewind to the first event for the interpreter cost alone. **First patch**, **Wait for probe** and **Verified edit** show when each branch can proceed.

Select **One turn** for the same edit submitted alongside a regression by a solo solver. **Check and fix** shows the independent actions. **Check in parallel** shows the patch check while the original is still being tested. In **Evidence**, **View base evidence** jumps to the accepted regression. **Back to check** returns to the dependent result.

## Opening source context

Select **Two readers** in the Git viewer. **Source lookup** shows elapsed time and the number of files and matches before anyone receives a prompt. **Opening context** shows the excerpt numbers in each request. The regression author gets the test first. The repair author gets the implementation first. Select a receipt to visit the lookup, then return to the request. Compare **Source ready** with **Read unavailable** to see a solo solver submit an edit and check immediately or first inspect its checkout. Both must pass the same independent verification.

The [source reader](source_context.py) takes the public issue text, pinned tree and limits supplied by [Lain](responses.lain). It finds quoted identifiers, calls, dotted names, identifiers with underscores or mixed case, and explicit file and line references. It reads regular Git blobs with `ls-tree` and `cat-file --batch`. It never follows symlinks or reads the working copy. A missing tree, failed Git command or timeout produces an empty observation. Binary content cannot supply excerpts.

The current `swe:reading` policy admits up to 8,000 Python or stub files, 48 MiB total, 512 KiB per blob and a shared three seconds for Git subprocesses. Matching and dispatch have separate costs. Use up to 16 identifiers of three or more characters and eight locations. Ignore identifiers on more than 16 matching lines. An excerpt contains at most three lines above and 15 below its anchor, with 120 characters per line before numbering.

[Observation views](../../docs/combinators.md#ordering-an-observation-view) in `swe:read` rank the measurements once for the opening dispatch. Explicit locations precede declarations and compound identifiers. If none qualify, ordinary matches are eligible. Within each group, distinct identifier hits precede vocabulary overlap. Keep one location per file, take one from the preferred category and one from the other when available, then fill up to three. The two ordered lists share the same source observations.

[The scheduler](explore.py) passes only measurements to the selection query. [Briefing construction](briefings.py) resolves the selected indices and marks the text as untrusted. The library expires after this dispatch. Later requests can retain ordinary conversation history. The excerpts grant no proof support. [Private replay](policy_replay.py) checks the source receipt, dispatch inputs and briefing choices. Keep raw journals private. [Projection](projection.py) exports counts, elapsed time, limit and availability flags and ordered indices. Paths, source bodies and digests stay private. [The tests](test_source_context.py) cover changed source, reordered measurements, invalid references, clean versus dirty files and missing source.

## Historical protocol 2 graph contract

A goal expression produces either one job or a nested vector of goal expressions. The closed composition follows SICP §2.2.4, where a composite object can be passed to the same combinator as a leaf. Execution has a separate type, a continuation from a situation to suspended work, failure or a checked answer.

| Operation | Input and output |
|---|---|
| `job` | Identifier, prerequisites, a vector containing one owned port and a brief → goal |
| `all-goals` | Two goals → goal. Nesting preserves leaf order, identifiers and declared dependencies |
| `decompose` | Agent and target → continuation for an executable plan |
| `delegate` | Agent and target → continuation for a checked job |
| `all` and `then` | Combine continuations within a topological wave and sequence the waves |
| `recover` with `agent:retry` | Isolate a rejected receipt, backjump to its checkpoint and issue one fresh repair ticket |

The fixed pilot used `(then (both probe patch) (verify (cell:reference integrated)))`. The protocol 2 [architect](architect.lain) writes the decomposition for each issue. The [isolated evaluator](../worker.clj) supplies `job` and `all-goals` to arbitrary pure Lain definitions. The [validator](graph.clj) passes unique identifiers and dependencies through [tasks/jobs](../tasks.clj). The [controller generator](../controller.clj) emits a trusted continuation for those jobs. A graph may contain three to six root jobs and must have parallel work, a regression probe and a unique final patch depending on all other jobs. A worker can request one child plan with one to three checks or investigations. Delegation can nest two levels below the root graph. A nested group in source does not on its own create a dependency.

```scheme
(define failing (job "regression" (data:vector) (data:vector "probe") "Reproduce the reported failure"))
(define stable (job "neighbor" (data:vector) (data:vector "guard") "Check an adjacent behavior"))
(define fix (job "repair" (data:vector "regression" "neighbor")
                 (data:vector "patch") "Implement and test the change"))
(define accepted (all-goals (all-goals failing stable) fix))
```

The [driver](graph_solve.py) gives each job its own working copy and passes checked prerequisite artifacts to its dependents. A probe must return 1 on a clean checkout. A guard must return 0. Evidence jobs must return 0 with output. An optional draft supplies a nonempty diff applied inside the patch agent's isolated checkout. Every behavioral probe and guard must return 0 on a clean checkout with the frozen patch. The Lain join requires one supported receipt per job. Only the pinned upstream grader decides resolution. A failed patch check repairs the patch branch. A bad public specification can still mislead the search.

The driver batches outstanding model calls, consumes each batch in ticket order and runs tools serially. Nested requests block their parent and can delay unrelated work in that batch. The per-agent deadline persists through repairs. A timeout freezes an available patch or draft, or submits an empty patch if there is none. Timeouts must be distinguished from verified joins. A stopped trial remains visible in the report.

## Run and inspect

```bash
python3 -B -m unittest -v test_explore test_graph test_solve test_score test_checkout test_promotion test_sessions test_source_context
python3 -B solve.py preflight
python3 -B solve.py live
```

Only `live` starts the three fresh tasks. It requires separate authorization. It prints a new private run directory. Use that directory as RUN below. Keep the same files for the whole trial. The controls include simultaneous ready jobs, a cycle, a child investigation, a rejected probe and a rejected integration. Dispatching a dependent early, repeating an accepted sibling, or losing a premise fails the control. Swapping the order of ready peers leaves the required membership unchanged.

The [local Git test](test_promotion.py) withholds a regression until a mapper has produced a real diff in each of two temporary repositories. A third repository gets the same solution in a single paired action. A fourth tests the assertion in the solver's tree and submits it by reference alongside the fix. Git exports and applies each tracked edit. The same Python assertions run on separate original and patched copies. Both checkouts must exist before either can finish. Each search must get distinct tickets and checkpoints and replay the same verified patch. Only the mapper searches need a planner and each gets a fresh process. [Session tests](test_sessions.py) cover cancellation, unavailable channels and per-issue state. These tests use scripted messages and fixed operations without providers, Docker or grading.

```bash
python3 -B score.py --run "$RUN" --audit
python3 -B score.py --run "$RUN" --out "$RUN/dashboard/index.html"
node browser-test.cjs "$RUN/dashboard/index.html"
python3 -B observe.py "$RUN"
```

Open [the loopback dashboard](http://127.0.0.1:8743/#goal). A private site can read the feed from a browser on the same host when the observer is launched with `--site https://your-site.example` and **Follow local run** is selected. Other browsers receive published snapshots. The local observer refreshes every three seconds, and a following browser checks every four seconds. Use **Latest** to return from graph replay. Move the request timeline to its end to resume updates. The observer stops one minute after terminal state.

The [projection](projection.py) exports validated node names, dependencies, port types, event metadata, return codes, timestamps and the controller generated from the accepted plan. Worker text, tool arguments, console output, original planner source and model traces stay in the private run directory. **Lain source** displays the executed controller. **Evidence** relates checks to frozen candidates, shows restored worlds and lists actor transitions. Policy time covers elapsed bridge calls. Token counts come from consumed responses. The comparison totals can include additional provider responses. A verified join and the later freeze have separate timestamps. Concurrent isolated planner intervals count once and overlap with other work.

For a local, in-memory view of agent-authored Lain, start `python3 -B observe.py "$RUN" --private-source`. This disables export, refuses `--site` and restricts reads to loopback. Treat the displayed source and trial results as private, untrusted data.

For a completed protocol 3 task with a decision journal, use `python3 -B policy_replay.py "$RUN/runs/$IID-lain"`. The [replayer](policy_replay.py) feeds recorded observations to fresh Lain cursors and re-evaluates submitted plans in isolation. It checks the supported join and patch identity without invoking the model, repository commands or grader. Protocol 2 has a visual timeline only. The archived replay tab is a separate patch-validation timing control.
