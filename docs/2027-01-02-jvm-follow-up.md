# Can the model become the implementation?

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
the 19 independent cases ran for E. A zero score would misstate this result.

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
