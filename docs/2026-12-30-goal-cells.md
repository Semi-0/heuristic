# A finite search over a goal cell

The model fixture starts at 5 and demands 41 after applying three unary
networks. Each stage has two possible definitions. The search visited 14
decision prefixes and recovered from seven failed comparisons. The winning
chain was `plus-ten`, `triple`, `minus-four`. Arithmetic along that branch
gives 15, 45 and 41.

The controlled late-binding test reserves the decision and implementation
cells, constructs the goal and its solver, then supplies closures. The goal
ID stays fixed. Sampling before all required implementations are available
returns pending. In the mixed case the winning answer contains both a
premise label and an ordinary finite-domain value. A separate finite-domain
test demands a square of 5 from inputs 1, 2 and 3 and reaches unsatisfiable.

The tree observer records calls to the existing Lain continuations for
classification, answer, recovery, pruning, pending and error. Conflict rows
carry the operands and supporting premises observed in the failed situation.
The HTML writer escapes model text and embeds the full tree. Each run samples
one immutable checkpoint. New premise families and continuous recomputation
of already-returned reports are outside this experiment.

[Goal-cell implementation](../experiments/world-search/search/model.clj) ·
[Executable controls](../experiments/world-search/tests/search_test.clj) ·
[HTML generator](../experiments/world-search/search/render.clj)

The world-search test runner completed 41 tests with 413 assertions and zero
failures or errors. The experiment used the datalog-research revision pinned in
[deps.edn](../experiments/world-search/deps.edn). It made no provider calls.

The complete model binds the result of `(ddb:solve goal)` and renders it with `(ddb:tree report)`. The runner reads the
selected cell from that expression. The terminal exports the same named
cell for interactive inspection, and HTML rendering uses the same prepared
session. The regression fixture declares two Boolean cells and explicitly
selects the second one.

The traced solver records actual decisions. A conflict links to the proof
passed to learning. Reuse links to the matched proof, and the final minimized
knowledge is exposed separately. With an upstream-only goal, the rejected
first closure has no descendants, giving eight tells in place of fourteen.
A mixed numeric and closure search makes five tells, learns one conflict and
skips one attempted choice using the same single-premise nogood.

The suite with the named report, drawing, early-conflict and proof-reuse
checks passed 44 tests and 430 assertions.

## Branch budgets and late-bound answers

A numeric budget counts new child situations. Matching an existing nogood
uses no tell. Attempting an additional tell returns `:branch-limit` with
the answers established so far. Budget exhaustion alone cannot certify
unsatisfiability. Complete enumeration at exactly the budget can still do so.

The Lain model result is a compound object. One test wires its first-answer
slot to a source consumer before defining the report. With zero branches the
slot is pending. With one successful branch it carries the winning tuple.
A staged run also returns a proven tuple with pending status when another
declared callable body has yet to be supplied. The search samples immutable
checkpoints and currently requires the set of labels to be finite and known.

## Shared input choices

The [two-call model](../experiments/world-search/examples/shared.lain)
checks whether one premise can explain both observed outputs. The chooser
captures the selector for the whole family. A tell establishes that selector
in one child situation, and both applications inherit its TTMS support.
The scheduler still controls traversal and repair. These are finite,
single-process tests using the existing World Search runtime without
provider calls or kernel changes.

With inputs 5 and 8, increment gave 6 and 9. Both requirements rejected
that assignment. One recovery tried double, which gave 10 and 16. The
trace contains exactly two child situations. Changing the first target to
6 left no answer, even though each target could be met independently.

The independent-domain control requires y = 4 before x = 2, with x in
[1, 2] chosen before y in [3, 4]. While y was pending, x = 1 immediately
eliminated both descendants. The run used four tells and one jump. The
second conflict depended only on y = 3. See the [regression tests](../experiments/world-search/tests/search_test.clj).

An attempted accumulator version of requirement selection left the tail
step without a result in both new tests. The retained version checks for
a ready failure before accepting a pending predicate. Both focused tests
passed after this change.
The complete World Search suite passed 50 tests with 458 assertions.

## Local strategies and bidirectional constraints

The [choice model](../experiments/world-search/examples/choose.lain)
connects two application outputs to 10 and 16. Directly mixing a raw
scalar and a supported collection gave a merge error even for 10 against
10. An empty-support target was dominated by a candidate and let 6 replace
10. The retained experiment publishes the targets independently in the
root session using the same TTMS publication path as child tells. The
existing cell merge retains incomparable support. Its strongest handler
projects agreement or contradiction before the search observes the cell.

Increment failed on both wires. DDB retained the target as fixed context
and learned the single choice literal for increment. Double satisfied both.
Reversing the local order reversed the two visits without changing the
answer. Requiring 6 and 16 left no shared definition. A Boolean false
target selected n = 2 for the output of (= n 1). These are deterministic
local tests of the finite solver, with no external providers.

A custom Lain strategy reversing transform and a second domain spare
with choices 1 and 2 visited double first, then spare 1 and spare 2 in
their original order. Increment failed before either spare choice. The
trace recorded four tells and one jump. A strategy returning only the
first option was rejected because it omitted a declared alternative.
The full World Search suite passed 52 tests with 473 assertions.
