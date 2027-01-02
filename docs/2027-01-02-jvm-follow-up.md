# Can the model become the implementation?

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
