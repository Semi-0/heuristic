# Incremental search with the full World visible

The [open hypothesis driver](2026-12-31-open-hypotheses.md) can supply
one new definition at a time. When the old definitions are unchanged,
a new tuple must contain the new label. The experimental question was
whether a solver could restrict its proposals while preserving everything
a Lain observer can see in the sampled program.

## Boundary

[Model snapshots](../experiments/world-search/search/model.clj) now expose
the question frame, family order, report binding, listener forms and close
flag to the launcher. Each snapshot still installs the entire list of
labels. No continuation, mutable bank or earlier World enters a child
through this metadata. The [stream](../experiments/world-search/search/stream.clj)
still accepts an ordinary fresh solver and publishes its receipt once.

The [paired experiment](https://github.com/Semi-0/datalog-research/blob/experiment/ddb-general/propagators/doc/2026-12-31-ddb-general.md)
uses this information to limit proposals after an append. Lain continues to
choose, learn and backjump. Each answer comes from a real World. Closing
the stream runs a complete search. A consumer of work counters, an unknown
operation or an unsupported dependency also selects fresh search.

## Negative controls and results

With definitions named `one` and `ten`, supplying only the new label
at the input produced the right answer but made the list inspector see
`[ten]` instead of `[one ten]`. Keep that restriction in the search
cursor. A separate failed approach treated any proof marked
`:failure` as reusable. [Resolution](../experiments/world-search/search/resolution.lain)
uses that marker too. It incorrectly excluded both valid tuples in the
opaque arithmetic chain. The corrected observer keeps only direct
contradictions from [DDB](../experiments/world-search/search/ddb.lain).
The previously rejected chain then yielded both answers. The independent
constraints retained failures of the left endpoint while the right grew.

The driver started at `b4dcdd0c0aa12dd9325a5e52f77e3e66d91b8f3f`.
Running `clojure -Srepro -M -m tests.run` from `experiments/world-search`
passed 65 tests and 564 assertions on the [declared pin](../experiments/world-search/deps.edn).
The same suite passed against the research checkout based on
`ed6a45d050dfd28c291cc22b1447eadbb13a7f1c`. The external report records
the benchmark method, launcher tests and limitations. All inputs were
local fixtures. No provider, planner worker, candidate export or external
grading was involved.
