# Can the model become the implementation?

**Closed January 2, 19:49 CET.** Both trials ended before submission.
[The final audit](#final-jvm-results) separates two working models from the
missing application grades. F demonstrated why an incoming record needs
room in memory. E's [separate draft check](#independent-replay-of-es-unsubmitted-drafts)
showed how sorting one view could change another.

**January 2, 19:17 CET.** [The independent draft replay](#independent-replay-of-es-unsubmitted-drafts)
scored 11/19 for the last sample-tested draft and 0/19 for each later
draft. Two changes by the evaluator brought a separate copy to 19/19.
The timed E attempt remains ungraded. F is isolated from this work.

**January 2, 19:10 CET.** [F started independently](#f-started-independently)
after E's sandbox and model server stopped. E remains ungraded. The
first six F receipts reconciled. F has no result at this checkpoint.

**January 2, 19:04 CET.** [E timed out](#e-timed-out-before-export).
No application was submitted, so there is no independent grade for E.
The automatic handoff stopped on one unresolved provider charge. F had
not started at that checkpoint.

**January 2, 17:03 CET. E running, F waiting.** The controller admitted
the Clojure condition at 17:02:29 CET after the [preflight checks](#preflight-evidence).
One real Autolith session made six requests in the first 35 seconds.
Five had settled with 49,396 total tokens, including 947 generated tokens.
Request and response digests, provider usage, sampling settings and eight
tool feedback IDs reconciled. The sixth call was still open. One native
file read of the mounted contract failed. The agent subsequently read
the working copy and accessed the example files through the shell.

An hourly observer, a watch for F's admission and a terminal watch were
registered. E and F have separate two-hour solve budgets. Only the first
condition has started. Neither has a grade at this checkpoint.

**January 2, 16:45:17 CET.** [Go D concluded](2027-01-02-model-first.md#final-january-results). The observer confirmed shutdown and published the resource handoff. No JVM solve had begun at the handoff. Freeze a versioned command contract and test exact options and omission behavior in both conditions.

**January 2, 2027, 16:07 CET. Queued.** The local scheduler accepted a
one-time handoff after [Go run D](2027-01-02-model-first.md#d-at-forty-minutes).
No JVM solve has started. E and F have distinct identities from the four
Go runs. The December campaign stays closed.

In C a small Lain model admitted 64 examples of peak occupancy exceeding
the chosen limit. Requiring the peak to equal the smaller of the input
size and the limit excludes those examples by definition. Does an actual
program satisfy the bound while preserving output? Can we keep the model
executable as the program takes shape?

## Two fresh implementations

Run one Autolith agent per condition, in sequence. Both start with an
empty solution directory, the same interface, offline tools and public
fixtures. Both write a Lain model, run a deliberately flawed candidate
and record a prediction before implementing the destination.

| Run | Where the application lives | What to verify |
| --- | --- | --- |
| E | Clojure, with the Lain program retained as an executable specification | Run both on the same fixtures. Identify an implementation decision the model informed and a comparison that could disprove it. |
| F | Lain networks, with project-local Clojure extensions for missing primitives and effects | Follow at least one record through the actual Lain transition network. Inspect the primitive boundary to detect an entire algorithm hidden inside a host call. |

Keep external reads, writes and cleanup in committed execution. A
hypothetical transition may describe a requested write without performing
it. Preserve the Lain kernel. No agent receives another arm's outputs,
timings, solution or verifier internals.

## A common problem and an independent check

The unit of work is the bounded-record reporting stage of scc. The Go
task also required changing an existing repository. Its 317-check score
belongs to that task alone. These JVM experiments need a separate score.

1. Before either clock starts, freeze a stream interface for file records,
   limit, spill directory, output modes and destinations. Use the same
   unmodified scc revision and deterministic fixtures to capture ordinary
   output for comparison. Keep the Go reference outside the candidate.
   Publish the schema, command contract, small examples and supported
   scope to both agents. Freeze independent checks and record digests.
2. Exercise an empty input, one record, exactly the limit, one beyond,
   several full batches and a remainder. Include repeated content with
   distinct identities, reordered records, ties and a limit of one.
   Check identity, multiplicity, output bytes, order, sorted replay,
   combined formats and destinations. Cover configuration errors, spill
   artifacts and statistics. Report any feature outside the interface.
3. Observe record acquisition, retention and release independently of the
   program's peak counter. State what is visible to that measurement.
   Separate retained records, index size, JVM heap and process RSS.
   Detect a candidate that emits the right bytes while keeping all records
   and reporting a plausible peak. Also reject a bounded candidate that
   loses or duplicates a record. If the harness misses either, repair the
   harness before timing. If unobserved copies remain possible, qualify
   any memory claim.
4. Save the predicted and observed result for each check with the fixture
   and implementation revision. Record the first mismatch, the resulting
   decision and what earlier evidence survived. Verify the submitted
   implementation in a separate clean process with held-out inputs.

## Controls and handoff

Use the [January pins](2027-01-02-model-first.md#pinned-inputs-and-limits)
for Autolith 0.84.0, local Qwen3.8 Flash Next, Lain and Java 21. Give E
and F the same offline Clojure classpath and Lain extension mechanism.
Record the exact runtime and harness digests. Probe both entry points,
extension loading, observation and the negative controls before admission.

Use a 7,200-second deadline per solo session. Keep temperature 1,
thinking enabled with xhigh effort, 131,072 context tokens and the
January override of up to 32,768 generated tokens per call, 512 calls and
67,108,864 aggregate tokens per arm. The Go trial used a different overall
deadline. Report time to first executable prediction, first implementation,
first independently passing case, submission and grading separately.
Count Lain and host source separately from tests and scaffolding. Include
actual calls, usage, startup, failures, memory evidence and held-out
results. A single pair cannot establish a general language advantage.

The local observer checks D's own service, the serial controller, GPU
service, terminal receipts, sandbox removal and closed balance. It writes
`D-released.json` atomically in the private `~/reports/scc-jan02-jvm`
directory. The Lain scheduler wakes this thread for setup and execution.
Verify that receipt and GPU cleanup again before starting. An interrupted
observer or deadline alone cannot authorize overlapping runs. Preserve
each attempt and never repeat an admitted solve. Check progress hourly
and on termination. Keep prompts, traces, tool payloads and candidate
artifacts private. Publish only aggregate evidence and conclusions.

## Frozen reporting experiment

The [harness](../experiments/world-search/observatory/scc_jvm/README.md)
uses [the same CLI contract](../experiments/world-search/observatory/scc_jvm/public/CONTRACT.md)
for both conditions. Unmodified scc at
`bc2796e01998ebc2d40818323f93113aed2542ea` produced sorted per-file CSV
and arrival-order CSV streaming output for eight input streams. Only the
three-record sample is shown to the agents. The driver supplies records
to the existing formatters and combines their outputs in a defined order.
It covers ties, different paths with equal counts, Unicode, commas and
quotes. Scanning, JSON and tabular modes remain outside this task.

The [independent verifier](../experiments/world-search/observatory/scc_jvm/grade.py)
checks nine valid requests and ten configuration errors. Each valid case
checks exact bytes, output destination, process exit, bounded input and
replay handles, spill files and opt-in diagnostics. The input and replay
API emits events when a handle is acquired or closed. A candidate might
still retain copies or bypass that API. Review the submitted sources for
those possibilities before interpreting a pass as evidence about memory.
The grade does not estimate retained JVM memory, peak RSS or index size.

### Preflight evidence

| Controlled input | Observed outcome |
| --- | --- |
| Clojure reads and closes one handle | Exact sample line and matching open and close events |
| Lain imports a project-local Clojure operator | Output 42 on the tested Java 21 classpath |
| Correct bytes with one live handle at a time | All checks in the control passed |
| Correct bytes and a reported peak of one while retaining 11 handles | The observer saw 11. Both the limit and the reported peak failed. |
| Drop one row while keeping peak at one | Byte check failed |
| Substitute a duplicate for a distinct row | Byte check failed |
| Reject the missing limit before ingestion | Exit, diagnostic, stdout and no-read checks passed |

The byte controls emit prepared reference bytes and vary handle behavior
independently. They test the verifier. They are never supplied to a solver.
The first extension probe printed a contradiction despite exit zero.
Using an explicit addition corrected the probe. Two module name collisions
in the setup scripts and a missing service PATH were corrected before
admission. They consumed no timed attempts.

Two isolated full rehearsals used the real Autolith executable with
scripted responses. Each exercised one shell operation, feedback on the
second request, a Git commit, extraction from HEAD, a closed account and
sandbox removal. The rehearsals made zero live inference calls. Their
synthetic accounting stays separate from E and F.

### Runtime and evidence

The [one-way controller](../experiments/world-search/observatory/scc_jvm/trial.py)
uses fresh 7,200-second assignments with local Autolith 0.84.0, Qwen3.8
Flash Next, Java 21.0.12.1, Clojure 1.12.4, runtime `8e7feef`,
compiler `cd55e52` and infrastructure `6213d41`. It reuses the January
transport with E and F each restricted to one model session. The read-only
task mount remains available across context reductions. Development and
verification have separate filesystems and no external network. The
verifier sees only regular files in the committed solution tree.

The private study directory is `~/reports/scc-jan02-jvm/run`. The input
manifest SHA-256 is
`e1e506cfabb10cd2750352d517839da8ca773160312f979ce5ddbb08338a39e2`.
It pins 35,558 files including the offline kits, contract, controller,
instructions, transport, verifier, test inputs and expected bytes. The
per-condition receipts record admission, tool activity, charges, export,
grade and retirement separately. Use the
[stream auditor](../experiments/world-search/observatory/scc_jvm/audit_jvm.py)
to check request and response digests, model settings, feedback and usage.
The private `controls.json` and `scripted.json` describe setup only.

## E timed out before export

E ran for 7,200 seconds starting at 17:02:29 CET. The supervisor stopped
the worker at the deadline, then spent up to 120 seconds waiting for the
last provider receipt. The project produced no committed export. None of
the 19 independent cases ran during the original E evaluation. A zero score would misstate this result.

### What the agent actually checked

E modeled **ordering**. It explored filename order versus location order,
and stable versus reversed arrival order on a tie. These properties apply
to the sorted CSV mode. The stream mode must preserve arrival order.

| Elapsed | Evidence received by the agent | Limit of that evidence |
| --- | --- | --- |
| 29m 44s | The combined model reported that a World tell required an open cell. | This invocation failed. |
| 31m 14s | A separate hypothetical choice satisfied the first-row constraint with filename order. | One finite fixture distinguished filename from location. |
| 31m 52s | A separate tie fixture selected arrival order. | It distinguished stability from reversal on two records. |
| 37m 13s | A revised model combined both observations into a single choice among three hypotheses. Its launch returned a background job acknowledgement. | We found no joint verdict delivered to the agent. |
| 110m 07s | The application exited zero on a sample CSV invocation. The comparison showed rows one and three joined without a separator and row two missing. | Two later edits have no subsequent application comparison in the journal. |

The first two separate DDB verdicts and the competing predictions establish
a useful local test. An unsuccessful combined run does not establish a
general defect in multiple solvers. The model did not check the peak
number of live handles. Neither the application source nor an exit code
can establish that the model guided the final implementation.

The last completed edit receipts describe 148 lines in the Lain model,
424 in the main Clojure file and 56 in a Clojure formatting helper.
The host draft included argument handling, input, spill, indexing, sorting,
replay and output. These counts describe in-progress files, including
comments and blank lines. They cannot be treated as a verified solution
size. No draft was promoted after the deadline.

### Why the controller stopped

One Autolith session issued 117 requests. The first 116 completed with
6,069,738 prompt and 253,269 generated tokens. All 116 usage receipts
reconciled with the archived streams. The agent received 137 unique tool
feedback IDs and resumed after four context reductions. No provider
refusal was recorded.

The last request was still generating when E stopped. The stream lacked
a terminal usage receipt after the extra two minutes. Its reservation of
56,886 tokens is still outstanding. It is not a measured token count.
The strict [auditor](../experiments/world-search/observatory/scc_jvm/audit_jvm.py)
correctly reports an open balance. The partial audit verifies completed
usage. All 117 archived request and response digests match, including
the incomplete stream. The original controller declined the handoff.

We confirmed sandbox removal, worker exit, no active tool containers,
a clean model-server exit and restoration of the previous idle service.
We retained E's ledger unchanged. A new process and independent account
can run the unstarted F condition without asserting that E's last charge
settled. This also means a provider restart separates the two conditions.
No solve time or additional request was given to E.

Private records include the original controller log, E's terminal,
lifecycle and balance files, the supplementary delivery audit in
`check_e_evidence.py` and `E-supplement.json`, and the physical shutdown
checks in `release-e.py` and `E-physical-release.json`. The latter pins
the original evidence before F. The shutdown marker was archived as
`E-stop-gpu`. No original agent artifacts are published.

## F started independently

F had no earlier admission. At 19:09:27 CET a separate supervisor called
the original [single-condition entry point](../experiments/world-search/observatory/scc_jvm/trial.py)
once for F. It used the original task, kit, verifier and instructions,
a fresh 7,200-second budget and an empty account store. The provider had
zero prior requests after restart. We checked all 35,558 pinned files and
the digests of the preserved E receipts. E received no retry.

We verified distinct container IDs and Autolith sessions. The F sandbox
had no external network. Its ten read-only mounts excluded prior agent
workspaces, their ledgers and the private reference outputs. The initial
request contained F's own instructions and no previous tool results.
At 19:10:04 CET we verified six settled requests, 59,651 total tokens,
834 generated tokens and twelve tool feedback IDs. The seventh request
was open. Sampling and context limits matched E. Those observations
establish admission and tool use only.

The private continuation is recorded in `start_f_only.py`, `launch-f.sh`,
`controller-f.log`, `F-supply`, `F-start.json` and `F-opening.json`.
A fresh observer and continuation checker follow F. The baseline and
hourly samples are under `hourly-f`. Check the F terminal, meter,
submission and independent grade separately. A combined strict audit
stops on E's unresolved charge before reaching F.

## Shared model server during F

At 19:29:33 CET the provider reported three running requests. F had
one request open, its 62nd, with 61 complete. Two other connections
belonged to a separate local relay. At 19:30:05 two requests remained
active, one from F and one from the relay. The private aggregate record
is `F-shared-server.json` in the JVM study directory. No other client's
request or reply content was inspected.

The sessions and workspaces were separate, but the GPU was shared.
Use F's own receipts for its model usage. Provider-wide token totals
include other work. Elapsed time includes any contention, which can
also affect how much work fits in a fixed budget. These samples do
not establish the size of that effect or a transfer of evidence.

## Handoff audit

At 19:11:10 CET all 15 F request IDs and the single agent channel were
distinct from E's. The standalone audit verified 14 completed streams
with 219,508 total tokens, including 2,810 generated tokens. We counted
29 distinct tool results in subsequent completed model requests. The
journal showed 24 completed reads, six completed shell operations and
one failed shell operation. Request 15 was open. No provider refusal
was recorded. The checks found no prior session or reference output in
the launch inputs. This checkpoint establishes live tool feedback only.

The combined audit stopped at E's open balance, as expected. The
supplementary E check reproduced both isolated DDB verdicts, the sample
mismatch and the absence of an export. No independent case result is
available for either condition at this point.

## Independent replay of E’s unsubmitted drafts

After the deadline we replayed ten accepted edits comprising 21 operations
on three files. The line coordinates refer to the revision before each
edit. We followed the recorded revision chain, ignored failed operations
and excluded earlier files the agent had deleted. All 1,225 line
observations available in read and edit responses matched, including
repeated observations. The file lengths at the last sample run matched
the live workspace measurement. The reconstructed application reproduced
the sample mismatch exactly. There is no exported final tree to hash
against, so this is a reconstruction.

Each snapshot ran the original 19 cases with the same input digests,
arguments and expected Go bytes. Every case used a fresh offline sandbox.
No agent ran again. The diagnostic files remained outside both attempts.

| Code evaluated | Valid requests | Invalid requests | Total |
| --- | ---: | ---: | ---: |
| E at its last sample invocation, 408-line main file | 1/9 | 10/10 | 11/19 |
| E after its next edit, 424 lines | 0/9 | 0/10 | 0/19 |
| E after its final edit, 424 lines | 0/9 | 0/10 | 0/19 |
| Evaluator added one closing parenthesis to the last draft | 6/9 | 10/10 | 16/19 |
| Evaluator also sorted a shallow copy of the index | 9/9 | 10/10 | 19/19 |

The first draft passed all observed handle, spill, replay and statistics
checks. All eight nonempty requests had incorrect output bytes. On the
public sample, it joined the first and third expected rows and lost the
second. E's subsequent edits addressed held records, row delimiters and
spill counts. Both resulting drafts failed to load. Clojure reached
end-of-file reading the form at line 375. The verifier correctly rejected
the startup error even on cases expecting a nonzero exit.

Closing the inner binding at line 403 made the final draft executable.
Only the three nonempty combined-output cases failed. CSV sorts by
filename and breaks ties by arrival. Streaming preserves arrival order.
Sorting the shared index in place changed both views. For all three
failures, concatenating the expected CSV with a filename-sorted stream
reproduced the exact output digest. Sorting a copy of the index retained
the original stream order and fixed all three cases. This copies index
references, with additional space proportional to the record count.
The controls measure observed record handles and output on finite inputs.
They do not establish a bound on total heap use.

The unchanged 148-line Lain model ran separately and returned a satisfied
verdict for filename order with stable ties. Its predicted record IDs
were 1, 2, 0, matching the public Go CSV. The two other hypotheses yielded
observations 0 and 11 against a required 10. The model checked sorted
order in isolation. It did not check whether emitting one view changes
the next. The timed agent received no confirmed joint verdict, so this
later result cannot establish that the agent used it to fix the application.

Private evidence lives in the sibling directory
`~/reports/scc-jan02-jvm/e-draft-check`. The reconstruction and checks
are in `recover.py`, `recovery.json`, `diagnose.py`, `controls.py`,
`check-order.py` and `summarize.py`. See `case-comparison.csv`,
`diagnostic-only.patch` and the three independent result directories.
The original terminal, meter, journal and controller digests still match.
Only submitted solutions count toward the timed study.

## Final JVM results

Neither worker exported a candidate. The independent Go fixtures therefore
graded neither application. Both outcomes are **ungraded**. We preserved
every attempt and ran no second solve.

| Observation | E · Clojure application | F · Lain application |
| --- | ---: | ---: |
| Time until the worker stopped | 2 h | 39 min 37.5 s |
| Settled requests / requests made | 116 / 117 | 87 / 87 |
| Confirmed prompt tokens | 6,069,738 | 4,356,598 |
| Confirmed generated tokens | 253,269 | 69,456 |
| Unique tool results in subsequent prompts | 137 | 109 |
| Last observed progress | Draft Clojure application | Lain model and partial host extension |
| Stopping event | Time limit | Failed Autolith turn |

The controller spent a further 120 seconds draining E. The joint audit
stops on E's unresolved 56,886-token reservation. Rechecking E's settled
subset accounted for 6,323,007 tokens. No usage was imputed to the final
request. F's standalone audit passed for all 4,426,054 tokens, with one
agent, zero refusals, no open reservations and no concurrent calls in
its own ledger. A [shared server](#shared-model-server-during-f) makes
provider-wide counters unsuitable for attributing work to F. These
durations cannot rank the implementation languages.

### F made the incoming record visible

At 29m 06s and 29m 54s the model failed to parse. After two edits to
the same line, F ran the model successfully at 30m 44s. Request 74
contained the results. The network tracked four counts per arrival,
covering records seen, records kept, peak occupancy and records spilled.
It counted the incoming record **before** deciding whether to spill it.

| Input size | Limit | Slots kept between arrivals | Peak | Spilled | Within limit |
| ---: | ---: | ---: | ---: | ---: | --- |
| 3 | 2 | 2 | 3 | 1 | No |
| 3 | 2 | 1 | 2 | 2 | Yes |
| 4 | 1 | 1 | 2 | 3 | No |
| 4 | 1 | 0 | 1 | 4 | Yes |

For three arrivals with a limit of two, retaining the first two records
leaves no space to receive the third. Keeping one record allows each
subsequent record to enter and spill while the first stays resident.
The model compared two fixed policies by direct network evaluation.
It did not perform a DDB search. We independently recovered the 81-line
model from accepted edits and reproduced its output in a fresh offline
sandbox, including both negative controls. The journal and reconstruction
agreed on all 130 observed lines across the model and extension edits.

The model unrolled three or four arrivals. It did not consume actual
record handles, write spill files or count live handles during replay.
At 36m 05s F created a three-line session manifest. It then drafted a
Clojure probe extension, reaching 42 lines at 38m 51s. We found no
application entry point or run using the extension. There is no evidence
that the spill rule governed real input or that the implementation
preserved ordering. The verifier's own [preflight](#preflight-evidence)
caught a false peak, a missing row and a duplicate row. None of those
checks ran against a submitted F application.

### Why F stopped

F returned to tool calls after reducing a 101,750-token prompt to
18,573 tokens. Its last request had a 94,308-token prompt and a
32,768-token output allowance. The provider reported 2,054 generated
tokens, a normal stop, usage and a complete stream. This was the only
one of F's 87 responses with neither visible text nor a tool call.
Autolith returned ACP error `-32603`. The worker exited before handoff.
The controller's successful exit records cleanup, not a successful solve.

[Go run C](2027-01-02-model-first.md#c-stopped-before-submission)
showed the same sequence. In the pinned Autolith version, the
[turn handler](https://github.com/lambda-symbolics/autolith/blob/051753b50dcab67508f616c9572e5e54aa3d4f22/src/agent/runtime.lisp#L2170-L2177)
raises `empty_completion` when no task can wake the agent. The
[ACP adapter](https://github.com/lambda-symbolics/autolith/blob/051753b50dcab67508f616c9572e5e54aa3d4f22/client/acp/runtime.lisp#L151-L157)
maps failed turns to a generic error. The observed sequence fits that
path. The receipts cannot explain why the provider returned no action.
A separate fault-injection experiment can test recovery without changing
either benchmark outcome.

Both task containers were removed. The F model server exited cleanly
with no out-of-memory kill. The previous idle Ollama model was restored.
The private study directory retains the two terminal receipts, model
ledgers, controller logs and control results. Its sibling
`f-draft-check` holds the independent reconstruction and replay checks.
