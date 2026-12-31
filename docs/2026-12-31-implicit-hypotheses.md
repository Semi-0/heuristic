# Choosing inputs in a live question

The [live model](../experiments/world-search/search/model.clj) can now
wire the [chain](../experiments/world-search/examples/open.lain) before
the hypothesis labels arrive. The driver needs a cell per family so a
second call shares the first call's selection, and a contradiction can
identify the assumptions that produced it.

In `(c (b (a 5)))` the driver visits the innermost application first.
It reserves `a`, `b`, then `c`. It ignores ordinary definitions anywhere
in the declaration block and operators already bound in the session.
The model still attaches the same Lain solver to the same endpoint.
The [stream](../experiments/world-search/search/stream.clj) recognizes
a file with a console subscription or close after solving. The finite
driver still handles ordinary files without live operations.

A bare argument could be any late value. In
`(apply-to (ddb:choice f) 5)`, the marker names the choice cell passed
to a helper. The model lowers it to the original binding before
compilation. The marker adds no alternative or search step.

Use an explicit first form such as `(ddb:open b a unused)` to specify
the complete ordered list. Include all marked arguments. This also
covers applications inside closures or local scopes, which the
inference pass skips. An unknown direct call, including a typo, can
leave the solver waiting. The family set stays fixed for each question.

## Controls

Starting commits were Heuristic `c5df62bde9012387c57207854ada4d163a4108c4`
and datalog-research `27ffd2b6c68300a83f636fd2b947fed6a019ec53`.
The [driver tests](../experiments/world-search/tests/search_test.clj)
exercise repeated calls, a late helper, quoted data, an unused family,
explicit ordering and invalid markers. With input 5 and target 15 the
helper returned the same observed 15 and the same support
`[[f ten 1] [observation 15 1]]` for the named argument, the explicit
header and both together. An unmarked argument alone could not supply
a family. A marker outside the explicit list failed before search.

Run `clojure -Srepro -M -m tests.run` under `experiments/world-search`.
The paired launcher also checks the first witness, enumeration and
incremental replay with its `verify` and `incremental verify` modes.
All checks use local deterministic fixtures on Java 21. No provider,
sampling, worker assignment, candidate export or external grading was
involved. These checks cover behavior, with no speed claim.

Both the standalone dependency pin and paired research classpath passed
67 tests with 580 assertions each. The paired launcher passed 21 finite
fixtures, the open chain check and seven incremental comparisons.
