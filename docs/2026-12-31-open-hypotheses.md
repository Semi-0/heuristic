# Open hypotheses and the first witness

Follow-up to the [fixed-domain experiment](2026-12-31-ddb-cell.md).
The [model](../experiments/world-search/search/model.clj) now reserves
one selector and a domain input for each named family. The [stream
driver](../experiments/world-search/search/stream.clj) accepts new labels
through compiler session extensions. Each extension wires one guarded
TTMS closure into its family. Reusing a label, changing arity or adding
a family after opening fails.

The observation is fixed. The set of candidate definitions is open.
A sample supplies the current finite label lists to the attached solver.
The unsampled parent retains its solver, frame, result and selector IDs.
Each sample has its own World and proof table. A proof of exhaustion
under the previous labels cannot eliminate the next proposal.

The [Lain solver](../experiments/world-search/search/ddb.lain) returns
`:open` on temporary exhaustion. Only a closed and exhausted domain can
justify `:unsatisfiable`. On the first witness it hands the actual
winning World to the driver. The report enters the winning checkpoint
and activates the prewired console effect. Speculative Worlds do no IO.
An enumeration report carries tuples from separate Worlds, so it never
writes incompatible selections into a single callable cell.

## Evidence

With Java 21 and the changes here over 330a0d4, the [regression suite](../experiments/world-search/tests/search_test.clj)
observed only the fixed premise on the root result. The surviving result
had the same cell ID, value 15 and support from both the fixed premise and
the selector for ten. The selected closure carried just the selector.
The first-witness search took two tells with three candidates. The
first candidate failed. The third would also have worked. Enumeration
returned both ten and triple. Closing after the first candidate alone
returned unsatisfiable, and an open unsuccessful search emitted no
value. The stream check exercised multiline input and console receipts.

The [three-stage question](../experiments/world-search/examples/open.lain)
gave 42 supported by the observation plus the choices plus-ten, triple
and minus-three. This uses the existing World, TTMS and Lain continuation
machinery. No kernel changes, external model calls, worker coordination
or official grading were involved. This test makes no speedup claim.
