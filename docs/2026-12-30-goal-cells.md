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
