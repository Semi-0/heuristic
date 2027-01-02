# Let the executable model direct the work

**Proposal for discussion, January 2, 2027.** The [December campaign](2026-12-28-scc-pair.md)
remains paused. No agent, provider session or benchmark has been launched for
this proposal.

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
