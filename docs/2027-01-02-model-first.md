# Let the executable model direct the work

**Closed January 2.** [Final results](#final-january-results) cover all four runs. A passed. D detected a transient overflow in its model but submitted an incompatible CLI. A later [CLI-only diagnostic](#independent-cli-diagnostic) reached 313/317 and exposed a gap in replay accounting. The JVM follow-up is separate.

**January 2, 2027 · Independent SCC pilot.** The [December campaign](2026-12-28-scc-pair.md)
remains closed. This comparison uses fresh sessions and a separate controller.
[Execution record](#execution-record) covers the actual protocol and evidence.

Can agents build a partial executable model of the problem in Lain, use
its unresolved choices to divide the investigation, and refine verified
relationships into destination code? The model stays available for
comparison after implementation. An independent observation can refute the
model as well as the implementation.

The [previous orchestration](2026-12-28-ddb-evidence.md) asked an architect
to supply a roster and checks before work could begin. A rejected opening
could leave every worker idle. Start with one observable goal instead.
An agent can add a missing dependency without renaming the goal or assigning
it permanently to a worker.

## Proposed first problem

DeepSWE pair 1, `scc-bounded-memory-spilling`, from the [frozen task
selection](2026-12-25-deepswe.md). The archived Autolith run passed 286
regressions and 31 new checks. The DDB arm was ungraded. This is a known
task with a historical baseline, so a new run would measure orchestration
on a revisited problem. Keep prior patches, verifier internals, solution
transcripts and grading artifacts outside every participant's workspace.

The Go tool scc needs an opt-in limit on resident per-file records during
multi-format reporting. At a limit of one, several files must force a spill.
Check exact JSON, JSON2, CSV and streaming CSV bytes against ordinary
output, tabular and wide totals, sorted streaming rows, output destinations,
and concatenation order. Check that the spill directory is created,
excluded from scanning and contains a nonempty regular file through exit.
Verify configuration errors and the single statistics line on stderr.
Measure peak live records independently of the reported statistic.

## From model to implementation

1. Give the parent only the clean task brief and repository. Locate where
   records accumulate. Collect ordinary outputs before changing Go. Bind
   observations to the input fixture, revision, flags and destination.
2. Model a tiny stream of distinct records in Lain. Track resident records,
   spilled records, the emission sequence and the high-water mark. Preserve
   multiplicity. Test an empty stream, exactly the limit and one beyond it.
   Unobserved behavior remains pending.
3. Represent competing strategies as hypothetical networks. Ask which
   satisfy preservation, ordering and residency simultaneously. Use the
   first contradictory fixture to identify which assumptions to revisit.
   A negative control should preserve every byte while retaining too many
   records. An output-only check must miss it.
4. Let the unresolved graph suggest work. Independent observations can run
   together. An investigation of sorted replay depends on record identity.
   If a new counterexample invalidates ordering, keep unrelated evidence
   about directory exclusion when its dependencies are unchanged. Each
   child receives local goal bindings and can request parent evidence with
   its source and revision. Record what actually survived.
5. Refine the chosen model into Go in an isolated worktree. Compare the
   model, unmodified binary and candidate on shared fixtures. Check the
   real CLI, filesystem and live-record bound separately. The model cannot
   certify its own interpretation of the brief. Export a reviewed candidate
   through the existing collector and grade independently.

## What we can reuse

The [Lain choice experiment](https://github.com/Semi-0/lain-runtime-clojure/blob/8e7feef074ccb604ace4e2698ccbdb7af28e485b/dev/workers/partition.md)
attached a budget to a choice in a research harness. The policy ranked
splits before dispatch. Fixed partitions won all nine eight-worker
comparisons. On the largest impossible case, preparation took about 22 ms
and execution about 4 ms. First propagate cheap constraints, then decide
whether there is enough independent uncertainty to warrant a child.
Candidate volume alone is a weak proxy for cost.

The [installed Autolith 0.84.0 child tools](https://github.com/lambda-symbolics/autolith/blob/051753b50dcab67508f616c9572e5e54aa3d4f22/src/task/tools.lisp)
include `child.spawn`. Let Lain propose bounded work and let the existing
effect boundary request children, observe receipts and return evidence.
A proposal is not evidence that a worker started. Verify isolation, child
tool access and cancellation before a live trial. Keep external effects
out of hypothetical evaluation. There is no verified bridge yet from the
choice harness to live Autolith dispatch. Do not change the kernel.

## Comparison after review

First replay scripted observations with a changed requirement and an
unrelated successful check. Require a trace of a changed assignment,
a contradiction with relevant premises, selective recovery and retained
independent evidence. Then compare direct implementation, prose planning,
an executable model with one agent, and a model with adaptive delegation.
Hold the model, clean base, task, aggregate inference budget, verification
access and wall deadline fixed. Include a fixed-delegation control before
crediting adaptive choices. Record actual child starts and overlap, model
calls, tokens, time to first verified result, wasted work, workspace
isolation, patch export and official grade separately. A timeout or invalid
planner message is not a refutation of an implementation.

The first decision is whether the model should cover just the bounded
record lifecycle and observable ordering or also encode the formatting
rules. Start with the lifecycle and keep real output bytes as an external
oracle. This makes disagreement observable without writing a second scc.

## Execution record

At 10:37:01 CET the first live run started with B, C and D queued in
that order. The four conditions use the same local Qwen server one at a
time. Only the agents inside a team may share its inference slots. Each
condition receives a new clean project, isolated scratch space and the same
frozen task. The separate grader sees the submitted Git diff. Historical
agent workspaces, grades and proposed patches stay outside the task.

| Run | Lain available | Assignment |
| --- | --- | --- |
| A | No | One Autolith agent implements the task directly. |
| B | No | A parent assigns three fixed investigations before implementation. |
| C | Standard runtime | One agent tests a small model and a negative control before implementation. |
| D | Runtime and experimental choice harness | The parent runs a finite choice model, records an allocation and can dispatch up to three children based on its observations. |

The initial proposal suggested a prose comparison. B instead controls for
fixed delegation. Children get their own conversations in the same
sandbox. The prompt directs them to read the project and run experiments
in separate scratch directories. The parent integrates and commits.
This division of write access is an instruction, not a filesystem
guarantee. Lain computes finite alternatives. The parent interprets them
and issues native child requests. An answer row, a proposed partition and
an actual worker start are three separate observations. D includes both a
different model interface and a different delegation policy. This design
cannot attribute any improvement solely to adaptive partitioning.

### Pinned inputs and limits

- Pair 1, scc revision `bc2796e01998ebc2d40818323f93113aed2542ea`.
  The frozen catalog matched the December one before dispatch. The
  strategy prompt is recorded separately from the common task hash.
- Autolith 0.84.0, revision `051753b50dcab67508f616c9572e5e54aa3d4f22`.
  The historical Autolith 0.77.3 result is a separate observation.
- Local Qwen3.8 Flash Next, four slots, temperature 1, thinking enabled
  with xhigh effort. Each arm shares 512 calls and 67,108,864 aggregate
  tokens. Each call has a 131,072-token context and up to 32,768 generated
  tokens. The archived server's 0.80 GPU reservation failed its memory
  admission check. The new server uses 0.75 with the same explicit 4 GiB
  KV cache. The first request incurred kernel compilation. Keep wall time
  inclusive and show first response latency separately.
- Three hours per attempt including collection, a two-hour observation if
  still running and up to 30 minutes for independent grading. A child
  can start new requests for up to two hours from its first request,
  subject to the same overall solve deadline. A grant already in flight
  can finish after the child's admission cutoff. An infrastructure
  interruption stops the queue. No solve retries or cross-run feedback.
- The offline kits use runtime `8e7feef`, infrastructure `6213d41`,
  compiler `cd55e52` and Java 21. They use the existing research harness
  for one closed finite question per choice file. No kernel changes.

### Controls and observations

The two offline kits passed 11 checks. The first sandbox probe used the
wrong image layer. The corrected probe selected the same solver layer as
the controller. The offline JVM needed a resolvable local hostname, so
all four task containers use localhost with networking disabled. Inside
the sandbox a scripted parent launched three real Autolith child sessions.
Each child ran a distinct shell check and received its output. The live
tokenizer accepted their requests. The scripted replies spent no inference
calls. The CLI controls returned the expected hypothetical answer 15
and four ordered pairs summing to five. These controls cover dispatch,
tool feedback and finite choice. They leave cancellation under load and
selective recovery after a changed requirement unverified.

At 10:39:06 CET A had settled 18 calls and used 467,237 tokens.
The provider accepted all 19 requests so far. The first response stream
started after 3.21 seconds. The per-request hashes, sampling fields and
delivery of tool results were checked on the actual transport.
Two native content searches failed when the helper attempted to
create an index under a read-only cache. Shell and file reads worked.
Keep the mount policy fixed and count these failures per condition.
No grade was available at this checkpoint.

### First live context compaction

At 10:55:39 CET, A had settled 37 calls for 1,389,966 tokens. One more
request was active. All 37 provider usage receipts matched the metered
counts, request hashes and terminal response streams. The provider had
refused no requests. The task was still in the solve phase.

Call 27 requested a structured checkpoint. It consumed 97,254 prompt
tokens and 1,609 generated tokens over 73.55 seconds from reservation to
settlement. Call 28 used 20,599 prompt tokens, a reduction of 78.82%
relative to the checkpoint request. Its input contained the checkpoint's
intent and next step verbatim. It returned to tool use in the same agent
session. Subsequent requests included results from four successful shell
calls and five successful file reads. This verifies continuation through
one compaction. How much relevant detail survives repeated compaction
remains open. The reduction concerns input length for one request and
does not measure total campaign cost.

The four failed tool operations at this observation comprised the two
cache failures above and two reads of nonexistent paths. The latter
were requests for files the agent guessed might exist. The controller
and sandbox were left unchanged. The private evidence receipt is
`A-first-continuation-audit.json` in the run directory.

### Solo baseline and fixed delegation

At 12:00:37 CET A finished with official reward 1. Its independent
verifier passed 31 new checks and 286 regression checks, with none
skipped or absent. Submission took 4,989.91 seconds from launch and
the controller closed at 5,015.33 seconds. The 117 settled calls used
6,459,623 prompt tokens and 174,694 generated tokens. All 117 have
complete provider streams. The run closed with no outstanding requests.

B started at 12:00:39 CET with the server idle. Three native child
dispatches correspond to three additional model sessions. They first
requested inference about 189, 189 and 254 seconds after the meter
opened. Each session received tool feedback. At 12:13:14 CET the
hourly observer counted 64 settled calls, 1,665,754 tokens and four
requests in flight. All settled calls had complete streams. No provider
refusals were recorded. C and D remained queued.

The shared server reported 98.9% KV cache occupancy at 12:13:51 CET.
One of the four requests sometimes waited while the others ran. Total
generation grew from 193,207 to 193,844 tokens between 12:13:14 and
12:14:09. The server-wide preemption counter read 36 at both 12:13:51
and 12:14:09, then 84 at 12:14:26. The [hourly check](#evidence-locations)
also found one more settled call and 44 generated tokens in the eight
seconds ending at 12:14:44. All 65 completed calls had matching streams.
These are aggregate samples. They do not establish equal
progress per child or a cause for any difference in solve time. Compare
the cost of serving simultaneous long prompts alongside the cost of
delegation. The controller and resource limits stayed unchanged.

### Fixed team result and receipt audit

At 14:26:37 CET on January 2 the controller stopped during its check
**after B had been graded**. Both submitted patch hashes match the
independent grader's records and the exact bytes exported from the
corresponding task. Both sessions ended their turns and closed their
meters. The official outcomes stand.

| Measure | A, direct | B, fixed team |
| --- | ---: | ---: |
| Official reward | 1 | 0 |
| New checks passed | 31/31 | 31/31 |
| Regression checks passed | 286/286 | 283/286 |
| Actual model sessions | 1 | 4 |
| Settled calls | 117 | 187 |
| Prompt tokens | 6,459,623 | 9,492,449 |
| Generated tokens | 174,694 | 291,749 |
| First response stream, seconds | 3.21 | 2.53 |
| Seconds to submit | 4,989.91 | 8,731.75 |
| Seconds through grading and cleanup | 5,015.33 | 8,757.78 |
| Parent tool operations completed / failed | 105 / 14 | 101 / 24 |

The fixed team's exported Go patch supplied a default maximum of 1,000
files and created a temporary directory when the directory argument was
empty. In bounded mode the grader required a configuration error for
either omission. A checked for an empty directory and a nonpositive
maximum, with zero as the default. Each failing subtest also contributed to
the failure of their shared parent test. These are two behavioral cases
and three failed checks. The grader classifies these checks in the
regression set even though the detailed test records live in the
supplementary report. No checks were skipped or absent. On this task
B took 74.6% longer and used 47.5% more total tokens. A later [CLI diagnostic for B](#b-after-correcting-two-cli-omissions)
checked the two omissions in isolation. Both arms operated
without Lain. Their difference alone says nothing about model-first work.

**Who actually worked?** B's parent issued three successful native
dispatches. Separate provider sessions received tool feedback. Their
first requests began 189.34, 189.36 and 253.93 seconds into metering.
They settled 24, 53 and 20 calls respectively, alongside 90 parent
calls. At least two reservations overlapped for 4,781.35 seconds,
including 2,143.37 seconds with four in flight. These intervals include
waiting and draining a canceled request. They measure outstanding work,
not simultaneous execution of four GPU kernels.

**What reached the parent?** The parent's later provider requests
contained all three completion notices. One explicit child report on
CSV and streaming order was present in the parent input at about 5,047
seconds. We matched its entire sequence of words after normalizing case
and punctuation. It preceded the first recorded parent `resource.edit`.
The other two children each encountered a slot refusal and a canceled
call. Their completion notices alone do not demonstrate delivery of a
substantive answer. The evidence does not establish that the received
report changed a decision, that missing handoffs caused the grade, or that
the parent checked every invalid configuration. A stronger control would
require each delegated goal to return a specific executable check, then
verify that the parent used the result or explicitly reopened the goal.

**Why did the controller stop?** The original audit required equality
between all trace IDs and settled model call IDs. Two admission attempts
encountered four occupied slots. Each left a local request trace with
zero response bytes and no provider reservation. Separately, two requests
canceled after dispatch still drained, returned terminal usage and were
charged. Counting all 189 local traces as successful calls would overstate
usage. Dropping the canceled calls would understate it.

The independent check matched each request digest, response digest,
sampling settings, feedback IDs and provider usage to its own ledger. All
117 A calls and 187 accepted B calls have complete streams. B's two
refusals had no provider bytes. The meter closed with no active, held,
unresolved or preparing work. Shared supply had no outstanding calls,
attached owners or unremoved tools. The original controller log, attention
receipt, frozen sources and both sandboxes' retained evidence remain
unchanged. A supplemental end receipt identifies B's reconciliation.

**Recovery protocol.** The Qwen server exited without an out-of-memory
kill and the idle Ollama model was restored. With Ollama idle, the same
Qwen container was started again for the two untouched assignments. The
private continuation checks the frozen manifest, matching task catalog,
supply state and prior grades before selecting only C and D. It accepts a
local slot refusal only with a matching empty trace, no reservation and no
charge. It preserves the original task owner, solver, grade, limits,
strategy prompts and order. The server restart breaks a continuous warm
cache across B and C. Report startup separately and avoid interpreting
small timing differences as strategy effects.

### Pre-admission interruption in C

The first continuation on January 2 at 14:33:12 CET imported the controller
under the Python name `campaign`. A separate Wired adapter uses that
name for its own benchmark helper. Constructing the mount list raised
`ImportError` before sandbox admission. The controller recorded 1.39
seconds of setup. The only meter events were open and close, with zero
calls, zero tokens and no held resources. There was no agent session,
workspace admission, patch, handoff or grade. This is a setup failure,
separate from any timed solve.

The setup directory, lifecycle, progress snapshots and logs were retained
under `setup-interruption-143312`. The GPU server exited and the previous
idle model was restored. The revised launcher imports the frozen controller
under an independent name. A preflight loaded both real Lain mount lists
using a temporary local socket before relaunching the service. No solver
or frozen input changed. At 14:35 CET Qwen was loading. C and D had yet
to start inference.

### Solo Lain condition

The first admitted C session started at 14:38:15 CET. The local model
server reported zero successful requests since restart and no busy slots
at launch. The task owner recorded the read-only runtime kit at
`/opt/lain` and an admitted sandbox. A shell operation accessing the kit
completed. At 14:38:40 the first three settled calls accounted for
19,999 prompt tokens and 478 generated tokens. All three request and
response digests, provider usage, sampling settings and four distinct
feedback IDs reconciled. One request was in flight with no refusals or
unresolved reservations. The initial stream started after 2.56 seconds.

Model invocation, a prediction, a distinguishing negative control and
a change to an implementation decision each need independent evidence.
A mounted runtime and successful file access alone cannot establish
any of them. There was no C grade at this observation. D remains queued
behind C. The resumed controller has its own hourly observer and a
completion watch. The GPU guard remains active for the remaining work.

**Watch identity, 14:39:56 CET.** The completion notification for
`controller-cd.log` belongs to the archived setup interruption. Its
watchdog unit matches the preserved setup receipt. The separate active
watch matches the admitted C session in `controller-fresh.log`. At this
check C had 11 settled model calls and 11 terminal streams, 215,588
prompt tokens and 2,110 generated tokens, one request in flight and
zero refusals or unresolved reservations. The tool journal showed
access to the kit. Execution of a Lain model and its negative control
remained unverified. D had no start receipt. The earlier GPU cleanup
restored the idle provider. Final cleanup is due after the active work.

### C stopped before submission

At 15:22:44 CET on January 2 the solo Lain condition ended during the
solve phase, 2,668.86 seconds after launch. **C is ungraded.** There was
one admitted model session, no child, no overlap between requests, no
answer handoff, no exported patch and no independent verdict. This
attempt is preserved and will not be rerun.

The request ledger reconciled all 49 calls, with 2,584,231 prompt and
88,533 generated tokens. All 49 terminal streams had matching hashes
and provider usage. There were 62 distinct feedback IDs, no refused
requests and no remaining leases. Two context reductions returned to
tool use. The second reduced a prompt from 96,528 to 17,976 tokens.
Three further tool calls completed after that reduction. The last
provider response reported a normal stop with 195 generated tokens
against a 32,768-token grant and a 25,617-token prompt. It contained
no visible answer or tool call. Autolith then returned ACP error
`-32603` and the worker exited with code 1. The collector aborted.
The three-hour deadline still had over two hours left. The records
establish this sequence, but do not identify the provider or client
mechanism that caused the empty turn.

#### What the model actually checked

Seven shell requests invoked the Lain CLI. Six received a completed
shell-tool status, including a bundled example and a probe. One failed.
Some calls submitted background jobs. A successful launch does not by
itself establish what the job returned. A later model request at about
1,052 seconds contained a completed job's output covering four small
programs. A separate finite enumeration checked the returned arrays.

Write `n = f × k + l` for `n` records split into `f` full batches of size
`k` and a final nonempty batch of size `l`, with `1 ≤ l ≤ k`. Let `m`
represent peak resident records. The checks test arithmetic assumptions
about a candidate design. No measurement of actual live Go records is
implied.

| Question | Evidence delivered to C |
| --- | --- |
| Can seven records fit this decomposition at a limit of two? | The solver returned true. That Boolean alone does not identify a unique implementation. |
| Does the weak peak rule exclude every overflow? | No. For `n = 1…8`, `k = 1…3`, `f = 0…8`, `l = 1…3` and `m = 1…8`, the constraints `m ≤ n` and `m × f ≥ k × f` admitted 64 assignments with `m > k`. The latter inequality supplies a lower bound. |
| Can zero full batches suffice when `n > k`? | No matching assignments for `n = 2…8`, `k = 1…3`, `f = 0` and `l = 1…3`. |
| What if a candidate retains everything? | The negative control `m = n` admitted all 12 over-limit triples for `n = 2…6`, `k = 1…3` and `n > k`. |

The independently enumerated sets matched the 64 and 12 distinct rows
and the empty result exactly. The later scratch model tried the stronger
equality `m = min(n, k)`. That equality rules out all 64 counterexamples
by construction. We cannot confirm a distinct result for this stronger
model from the short background preview. The rejected alternatives say
something useful about the specification. They do not prove that the
program preserves the output bytes or the memory bound.

The journal shows a Go build and a version check. We found no behavioral
comparison between actual spill behavior and the model. The successful
arithmetic negative control is narrower than the proposed control that
preserves the output while retaining too many records. No verified change
to the destination implementation can be credited. For a future study,
save a small structured result for each prediction, the corresponding
observed Go behavior and the exact implementation decision it changed.

#### What survives the transition to code?

A's first submitted edit at 35m 28s already appended incoming records,
flushed at the limit and handled the last batch. The edit failed. The
successful write at 40m 11s contained the same buffering logic. The
final patch added 995 lines and removed four across four Go files.

C's five small programs and one refinement contained 76 nonblank,
noncomment lines (2,535 bytes including comments and whitespace).
This count excludes earlier drafts and probes. The four programs with
independently checked results contained 47 such lines. The weak-bound
test alone occupied 15. At 28m 43s C launched the stronger model. Its
next 14 tool operations were reads of Go files. Eleven requested ranges
already covered by earlier reads. They included output buffering, CSV
sorting, file records, command flags and reporting. Repeated reads do
not tell us whether C was stuck. No Go edit followed.

These timestamps compare observable actions of different kinds. They
cannot establish when either agent first understood the algorithm.
The [next experiment](2027-01-02-jvm-follow-up.md) measures the time
from executable prediction to implementation on a shared JVM task.

### Independent D handoff

The C sandbox was removed, the meter closed, and all shared resources
settled. The Qwen server exited with status 0 and no OOM kill. The idle
Ollama model was restored. The continuation verified the original
manifest, task catalog, prior receipts and read-only mount for the
remaining assignment. It accepts only an unused D directory with no
start or end receipt. C retains its original interrupted status. The
January study supplies no earlier observations to D. At 15:26 CET the
same provider was loading for D under the original resource guard.

D began its first timed attempt at 15:27:24 CET. The sandbox admitted
the parent with the read-only Lain kit. At 60 seconds nine settled
requests matched nine closed streams and 151,103 charged tokens, with
one active request and no unresolved reservations. The first request
with tool feedback passed request, response and feedback checks. Only
the parent had run. There was no worker overlap, evidence transfer or
grade at this checkpoint. The early tool journal again recorded search
cache errors. File reads and shell commands also succeeded. Check the
later model and dispatch receipts before attributing any effect to Lain.
The hourly observer and completion watch follow D's own service.

### D at forty minutes

At 16:07 CET D was still running. The parent invoked the finite Lain
choice harness at 20m 18s. Its two answer rows appeared in a subsequent
parent request at 20m 20s. The parent then wrote an allocation note at
21m 39s. Two native child sessions made model requests at 23m 38s and
24m 37s. One investigated replay and output formatting. The other
investigated excluding the spill directory from the scan. Each session
passed the first request, response and feedback checks.

By the checkpoint, 99 calls had settled across three sessions (64, 8
and 27). The 99 closed streams represented 4,563,681 tokens. Two
requests overlapped for 708.51 seconds in total. No provider refusal
was recorded. The second child's report was present in the parent's
input at 37m 41s. Delivery of the first child's findings remained
unconfirmed. The recorded parent edits were scratch work. No patch
or grade was available at this checkpoint.

A choice result before dispatch establishes the order of events.
Confirming that a different result would change the allocation, or
that a child changed a particular implementation decision, requires
further evidence.

**16:09 CET.** D attempted a first edit to `bounded.go` at 41m 32s.
The proposed file included buffering, spill and replay logic. The edit
tool reported failure. Two further model calls settled and the session
remained active. An attempted edit is distinct from a written file,
a submitted patch and an independent grade.

### Final January results

D finished on January 2 at 16:44:51 CET. All four assignments are
closed. A was the only official pass. C stopped before submission and
has no score. The four arms used one problem and one trial each.

| Run | New checks | Regression checks | Official reward | Calls charged | Total tokens | Elapsed |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| A · Direct | 31/31 | 286/286 | 1 | 117 | 6,634,317 | 1h 23m 35s |
| B · Fixed team | 31/31 | 283/286 | 0 | 187 | 9,784,198 | 2h 25m 58s |
| C · Solo Lain | Ungraded | Ungraded | — | 49 | 2,672,764 | 44m 29s |
| D · Lain-guided team | 0/31 | 284/286 | 0 | 169 | 8,810,274 | 1h 17m 27s |

Elapsed time includes collection, grading and cleanup when available.
D submitted after 4,621.62 seconds. Its total elapsed time was 7.3%
shorter than A's, with 32.8% more tokens. Only A delivered a passing
patch, so this is not evidence of faster time to a correct solution.
The independent verifier ran all 317 checks on each submitted patch.
No check was skipped. No timed solve was repeated.

#### The control that worked

D executed a six-record model that tracked the number of spills, current
occupancy and peak occupancy. A spill here clears a full or overflowing
window during ingestion. The model did not count a final drain. At
15m 56s all four observations were visible to the parent. An independent
replay of the recurrence reproduced them exactly.

| Transition on each incoming record | Limit | Spills | Peak records | Within bound |
| --- | ---: | ---: | ---: | --- |
| Spill a full window before adding | 1 | 5 | 1 | Yes |
| Spill a full window before adding | 4 | 1 | 4 | Yes |
| Add first and spill only after exceeding the limit | 1 | 3 | 2 | No |
| Add first and spill only after exceeding the limit | 4 | 1 | 5 | No |

At a limit of four the two strategies spill equally often. Checking
only spill count would miss the extra live record. The submitted Go
journal checks the window and spills before appending. This agrees with
the model's prediction. We cannot infer causation from agreement, and
the simulation did not independently verify byte preservation or actual
Go memory use. Flushing as soon as the window reaches the limit is a
third possible policy. The negative control specifically delays the
flush until overflow.

#### Search and worker evidence

A second Lain program considered three storage choices, two output
choices and two timing choices. Its constraints excluded the second
storage option, required output option two and timing option one, and
bounded their product by six. Enumerating all 12 combinations independently
reproduced the two returned rows, (1, 2, 1) and (3, 2, 1). The filters
encoded assumptions supplied by the agent. The finite search did not
discover CLI requirements or verify executable alternatives by itself.

The parent received these results before writing its allocation note
and starting both children. The parent made 134 calls, the replay worker
eight and the directory-exclusion worker 27. The last response to the
replay worker ended without visible content or a tool call. No report
from that worker was verified in the parent's inputs. Two send attempts
were observed from the directory worker. One substantive report matched a
later parent input at 37m 41s. A match proves delivery. Adoption of a
particular recommendation remains unverified.

Recomputing reservation intervals gave a peak of two simultaneous model
requests and 708.51 seconds with overlap. The replay worker's final charge
preceded the directory worker's first request. The overlap was between
parent and child. There was no simultaneous inference by both children.

#### Where the submission failed

After the first failed edit at 41m 32s, the parent successfully wrote
`bounded.go` at 53m 53s. It edited the CLI, ran its own builds and tests,
and submitted a patch with 931 additions and 27 deletions, including
310 lines of new tests. The independent grade was **284/317**.

- In 29 new checks, option parsing rejected
  `--bounded-memory-max-in-memory-files`. D registered
  `--bounded-memory-max-files` and used that spelling in its own checks.
  The other two failed new checks were parent tests. These results leave
  the underlying behavior on those fixtures unresolved. See the later
  [independent check](#independent-cli-diagnostic).
- The missing-maximum configuration case and its parent failed in the
  regression group. D supplied a default of 100 where omission was
  supposed to be an error.
- The submitted CLI also omitted `--bounded-memory-stats` and the bounded
  reporting path printed statistics directly. The earlier parsing failure
  prevents isolating the effect of this discrepancy from the grade.

Both required option names appeared in the original task. In the
recorded parent messages and tool arguments, both disappeared after the
first large context reduction. The correct maximum name reappeared in
the allocation note. By the request at 37m 41s, after another reduction,
neither exact name remained visible. The shorter spelling appeared in
the next recorded edit. This chronology suggests a testable risk during
context reduction. It does not show why the agent chose that spelling.

Before the next trial, keep the exact external interface accessible in a
small versioned file. Check the original invocation, missing options and
opt-in output against the built program. Use a separate fixture for each
requirement so a CLI error cannot be mistaken for an algorithmic failure.
Treat the distribution of work, behavior of the model, and successful
delivery of an implementation as separate outcomes.

#### Closing the study

The controller's end receipts and final summary agree on every terminal
and metric field. D's per-arm receipt also carries its publication time.
The submitted patch digests match the independent grades for A, B and D.
C remains interrupted with no handoff. For D the ledger matched all 169
terminal streams, 8,635,466 prompt tokens and 174,808 generated tokens.
No request was refused or canceled. All four balances closed with no
held, active, preparing or unresolved work. The task sandboxes were
removed. The D controller exited successfully, the GPU server exited
with code zero and no OOM kill, and the prior idle Ollama model returned.

The [separate JVM follow-up](2027-01-02-jvm-follow-up.md) received a
resource release receipt at 16:45:17 CET. Its results will be evaluated
against its own reporting contract.

### Evidence locations

Private evidence lives in `~/reports/scc-jan02-choose`. The private follow-up sample is
`hourly/1798888385-provider.json`. The control files are `arms/*.txt`, `frozen.json`, `frozen.sha256`, `controller.log` and
`source/experiments/world-search/observatory/deepswe/campaign.py`.
The manifest digest is
`fb73ffd270a29e66dd3296971d79d01b0799fa5049c4366a1c7647f7bb8c3acf`.
Check each arm's `attempt/meter.jsonl`, protected request and response
streams, ACP tool journal, independent verifier receipt and terminal
record. Report submitted patch, reward, verified model use, starts,
overlap, tokens, elapsed time and tool failures separately. A reward of
one is the only official pass. A single fixed-order trial cannot establish
a speedup or general reliability.

For the January interruption, compare the immutable per-attempt terminal,
balance, lifecycle, patch and grading receipts with `reconcile.py` and
the supplemental `B-end.json`. The private `session_summary.py` matches
child reports to later parent requests by normalized word sequence.
Command matches are candidates for inspection. Check actual command
results and subsequent model inputs before crediting model use.
The pre-admission failure is in
`controller-cd.log`. The corrected control paths are
`continue-fresh-cd.py`, `fresh.sha256`, `controller-fresh.log`,
`gpu-fresh.log` and `monitor-fresh.log`. Provider streams, answers, patches
and tool payloads remain private. No prior grade is passed to the agents.

C's interruption is recorded in `controller-fresh.log`, the C lifecycle
and terminal receipts, and the supplemental `C-end.json` recorded at D’s handoff.
The private `verify-c-model.py` compares the finite results in C’s
received feedback to an independent enumeration. It runs no solver.
D has its own `continue-d.py`, `d-control.sha256`, `controller-d.log`,
`monitor-d.log` and `gpu-d.log`. For the terminal audit,
`verify-d-model.py` checks the four ledgers, modeled peaks, choice rows,
report delivery, order of operations in the submitted journal, option
spellings and independent failure counts. It only reads retained evidence.
Compare `D-end.json` with `done.json` and the D verifier's test report.

## Independent CLI diagnostic

January 2, 17:07 CET. A separate offline check will apply only the requested
CLI contract to a copy of D's submission and run the same pinned verifier.
Keep the original grade, all Go tests and the spill and replay logic fixed.
No model calls, revised solve or feedback into the JVM trial.

**Completed January 2, 17:11 CET.** The diagnostic recovered 29 checks.
No previous pass failed. The original D grade stands.

| Submission | New checks | Regression checks | Total | Reward |
| --- | ---: | ---: | ---: | ---: |
| D as submitted | 0/31 | 284/286 | 284/317 | 0 |
| D with the CLI contract corrected | 27/31 | 286/286 | 313/317 | 0 |

The copy registered `--bounded-memory-max-in-memory-files`, made a
positive maximum and an explicit spill directory mandatory in bounded
mode, and gated the existing report on `--bounded-memory-stats`.
Reversing the edit recovered D's submitted patch byte for byte.
The original verifier input digest was reproduced from the pinned test
bundle and D's patch. A new offline ARM64 verifier used the same image,
base, command and 317 test names with no skips. Verification took 42.3 s.
The original submission, grade, test report and terminal hashes still match.
This is one post-hoc measurement with no new model session.

**Output order.** The four failures concern sorted CSV stream order,
stdout equality, file equality and CSV stream combined with JSON.
One check observed `m.go` before `a.go`. The journal replays arrival order.
In a separate eight-file fixture, the bounded and unbounded programs
produced identical CSV row contents including multiplicity, headers and
any trailing JSON in all nine comparisons. Row order differed in all
nine, even with no spill. We compared stdout, file and combined output
at limits 1, 3 and 10. The unbounded path also emitted varying order.
This isolates an ordering problem on that fixture. It does not establish
the exact byte difference on every verifier input.

**What the peak counts.** All verifier peak checks passed. D's model and
the implementation's counter measure occupancy of the ingestion window.
A separate Go test observed the existing journal during replay, counting
distinct file identities accessible in the window and current callback.
It retained no earlier callback arguments. Each input replayed exactly
once in arrival order.

| Limit K | Reported peak | Distinct at replay with K inputs, no spill | Distinct at replay with 2K inputs, one spill |
| ---: | ---: | ---: | ---: |
| 1 | 1 | 1 | 2 |
| 2 | 2 | 2 | 3 |
| 3 | 3 | 3 | 4 |
| 4 | 4 | 4 | 5 |

At K = 1, the final record remains in the window while a different
record is decoded from disk and handed to the formatter. Under a bound
covering all live records this is a counterexample. These are lower
bounds on distinct accessible records. Heap bytes, formatter copies and
other pipeline buffers were outside the observation. The [ingestion
control](#the-control-that-worked) still discriminates two flush policies.

**Reproduction.** Private evidence is under
`~/reports/scc-jan02-d-cli-check`. The independent check used
`run.sh`, `verify.py`, `check-02/D-cli-only.patch`,
`check-02/comparison.json` and the verifier receipts in `check-02/task/grading`.
The supplementary observer used `probe.sh`, `examine_d.py` and
`observer_test.go` in another disposable container. See `probe-02/live.txt`
and `probe-02/csv.json`. Both initial setup errors occurred before
container launch. There was one verifier invocation and one supplemental
probe. All three containers have removal receipts.

## B after correcting two CLI omissions

A separate January 2 check changed only the command entry point in a
copy of B's submitted patch. It required a spill directory when enabling
bounded memory and set the default maximum to zero so the existing
positive-limit check rejects omission. The changes touched no buffering
code or tests. This was an isolated behavioral check. The original help
text still describes the old default.

The same pinned grader ran all 317 named checks in a fresh container.
Both omission checks and their shared parent passed, bringing the copy
from 314 to 317 passes with no skips or regressions. Reversing the change
recovered the original patch exactly. B's official reward remains zero.
The private evidence is in `~/reports/scc-jan02-b-cli-check/check-01`,
including `B-cli-only.patch` and `comparison.json`.

C left no corresponding Go patch. Its independent finite check reproduced
64 weak-bound counterexamples and 12 over-limit cases for the retain-all
control. Neither count is a Go test result.
