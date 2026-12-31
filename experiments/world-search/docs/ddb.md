# Dependency-directed backtracking

Run `./run.sh example one`, `./run.sh example pythagorean` and `./run.sh example proofs`. The [one-variable](../examples/one.lain), [triple](../examples/pythagorean.lain) and [proof](../examples/proofs.lain) programs exercise the [solver](../search/ddb.lain), [knowledge networks](../search/knowledge.lain), [resolution](../search/resolution.lain) and [proof checks](../search/proof.clj). See the [exhaustive tests](../tests/search_test.clj) and [negative proof tests](../tests/ddb_test.clj).

## Surface language

```scheme
(let-cell [a b c]
  (domain a (range 1 5))
  (domain b (range 1 5))
  (domain c (range 1 5))
  (require (= (+ (* a a) (* b b)) (* c c)))
  (solve ddb a b c))
```

| Signature | Contract |
|---|---|
| `(domain x xs)` | Declares one finite domain for a lexical cell. Values must be distinct usable scalars. Empty domains are exhaustive by construction. `(range lo hi)` includes both integer endpoints. |
| `(require boolean)` | Declares a required Boolean in the sampled graph. Multiple clauses become one conjunction. The adapter rewrites a wire to a literal into a wire to a fresh cell and a required equality. Named destinations retain their ordinary direction. |
| `(solve policy x ...)` | Last form of one lexical `let-cell`. Enumerate in declaration order, projecting distinct tuples in the requested output order. At least one domain, output and requirement are required. Malformed declarations fail expansion. |
| `(ddb state)` | The default first-class handler for a checked failure inside the solver. Returns a step that carries the proof into learning. A unary wrapper can delegate to it. |

The [adapter](../search/adapter.clj) expands the call into `(solve policy root choices test outputs)`, which drives `(search:begin policy root choices test outputs)`. Supply a sampled world, a vector of cell/domain records, a required goal/event pair and output IDs. For manual steps use the [host cursor](execution.md). Completion gives `:completed` or `:unsatisfiable`, `:answers`, `:knowledge`, output IDs and counters. A pending final goal or invalid result gives `:pending` or `:error`. Any answers so far are partial. An unavailable domain can also leave the outer result pending.

## Decomposition

The [original policy](../reference/search/choice.lain) stored one parent world per frame and classified complete assignments. The caller still writes `(solve ddb a b c)`. The new [choice network](../search/choice.lain) dispatches this reusable attempt for each unpruned proposal.

```scheme
(define submit (data:pick (data:has? test :requirements) publish-many publish))
(define attempt (then (recover (then submit classify) policy) search:continue))
```

The [initializer](../search/ddb.lain) chooses the publisher once. Both paths extend the situation once. For multiple requirements, `publish-many` selects the current test after propagation so a pending test cannot hide an independent failure. [Classify](../search/contradiction.lain) inspects every settled prefix. A current false **required** Boolean needs a current contradiction marker with the same evidence. The wire `(-> goal (= goal goal))` merges that Boolean into the self-equality output, where true carries the same premises. The original goal stays readable. A transient marker alone cannot trigger recovery. True still requires enumeration of the remaining domains. Pending at a prefix allows further assignments. The continuation returned in `:value` selects learning, descent, answer or a terminal condition.

```text
S0 → a=1 → b=4 → failure depending on a alone
 ↑                 │
 └─ parent of a ←──┘   discard b's frame, try a=2
                       all a values failed → resolve away a
```

The shared proposal network reads the source from the active frame. Frames retain the declared values, remaining alternatives, prefix literals, failures and a permanent success bit. The situation chain supplies all checkpoints. Knowledge travels in the step, outside the situations. Each solve starts empty. No answer is a failure proof.

## Proof operations

| Signature | Result, evidence and rejection rules |
|---|---|
| `(ddb:explain s evidence)` | Takes a full false or contradictory observation. Re-observes it at `s`, projects supported tells to `:literals` and preserves external versions in `:context`. Returns a failure record scoped by `:root-id`. Missing or changed evidence fails. |
| `(ddb:learn knowledge explanation)` | Starts with `(data:record)` or prior knowledge at the same root. Returns a new map with minimal literal sets and their context. A subsumed entry changes nothing. A different root or malformed proof fails. |
| `(ddb:applicable? knowledge s)` | True when a stored partial assignment matches the history, the root matches and each external version is current. The solver also checks a proposed assignment before publishing it. The compatibility predicate `(applicable? world support)` checks versions alone. |
| `(ddb:resolve choice failures)` | Returns the union of failure literals minus the pivot and the union of compatible external conditions. Requires a completed, unsuccessful choice and exactly one compatible proof per distinct declared value under one prefix and root. Rejects duplicates, omissions, remaining values, successful branches and inconsistent contexts. |
| `(ddb:backjump s explanation)` | Returns the parent of the deepest tell participating in a current applicable explanation. An empty explanation gives `:none`. Rejects mismatched literals, roots or versions. |

A choice frame has `:choose`, `:source`, `:values`, `:remaining`, `:prefix`, `:root-id` and `:successful?`. Use the original declared domain and proofs from the library, as in [proofs.lain](../examples/proofs.lain). Records are trusted in-process data. Structural checks cannot certify a caller who replaces the original domain or fabricates proof provenance. Use one fixed problem and set of requirements per knowledge value. The compact returned `:knowledge` is a projection from literals to versions for inspection, without a live world.

Counters include tells, handler calls (`:recoveries`), proposals skipped via knowledge (`:pruned`), levels bypassed (`:jumps`, including unentered suffixes) and exhausted choices resolved. In the multiple-repair fixture a partial assignment can lose a key when jumping. The [counter](../benchmarks/measure.clj) compares the union of keys at successive checks so removals count as changes.

## Local strategies and wires

Models with an explicit `choose` stop at the first witness and return
`:satisfied`. Models without an explicit chooser retain enumeration.
See [finite numbers](../examples/choose-numbers.lain), [chained functions](../examples/choose-chain.lain)
and [conflict reuse](../examples/choose-reuse.lain). The [measured traces](../../../docs/2026-12-30-goal-cells.md#first-answer-and-branch-skipping)
distinguish stopping early from skipping an inconsistent prefix.

[Choose a definition](../examples/choose.lain) with `(choose transform)`.
Use `(choose transform data:reverse)` to reverse just that domain. A Lain
strategy takes a vector of options and returns a permutation. Dropping
an alternative would invalidate the proof of domain exhaustion.

A top-level `(<-> (transform 5) 10)` installs a bidirectional link.
The scalar may appear on either side. Each target has its own fixed
root premise. The application supplies the choice premise. The TTMS
strongest handler projects their merged cell. A ready value needs
decision support to count as a solution. A contradiction must have a
matching event before DDB can learn from it. The model accepts one such
wire per named TTMS output. An arbitrary network does not gain an inverse
by connecting its output.

## Solve at a wired output

The [three-stage example](../examples/solve-cell.lain) starts with these forms.

```lain
(define result
  (c (b (a 5))))

(<-> result 41)

(ddb:solve-all result)
```

The `hypo-net` definitions can follow the solve. The model reader collects
the finite premise names, attaches the solver, then supplies their bodies.
Appending another definition and running the source again creates a fresh
World. A sampled World keeps its original domain. See the [extension
experiment](../../../docs/2026-12-31-ddb-cell.md#solver-before-hypotheses).

Select the endpoint after declaring its wire. The other constraints remain
active. The target alone cannot prove that the selected implementations
produce 41. Their joint support must reach the same cell. The full model
session can bind the report with `(define report (ddb:solve result))`
and read `(p:slot 'answers report)`. The stepping cursor stops before
report consumers and accepts a final solve.

## Extend a question before the first witness

[open.lain](../examples/open.lain) starts with the result definition.
The driver discovers `a`, `b` and `c` from their calls. Pass an input as
`(apply-to (ddb:choice f) 5)` to mark a network argument. The optional
first form `(ddb:open a b c)` gives the entire list in order, even for
unused families or calls inside a closure. See [choice inference and
its limits](../../../docs/2026-12-31-implicit-hypotheses.md).
Supply new labels and callable bodies later.
Wire the result, ask `(ddb:solve result)`, then attach `(console:out result)`
before the first proposal. A matching chain ends this search at its first
witness. A listener on a callable such as `(console:out a)` prints its own
support. A listener on the result shows the fixed source as well.

For multiple alternatives bind `(define report (ddb:solve-all result))`
and connect `(console:out (p:slot 'answers report))`. The current list
can grow. `(ddb:close result)` declares that the list of candidates is
complete. The [input driver](../search/stream.clj) takes a reader and a
function that settles a cursor, so the upstream research policy can
supply its own routing without changing how hypotheses arrive.
See [evidence and limits](../../../docs/2026-12-31-open-hypotheses.md).

## Named hypothetical networks

In a [model file](../examples/shared.lain), write one or more top-level
`(require predicate)` forms to start a shared search. Every call to the
same named network sees the same implementation within a situation.
Each requirement retains a separate contradiction marker so a false
predicate can reject a prefix while another is pending. For a named
report or a branch budget, use an explicit `(ddb:solve goal)` or
`(ddb:solve goal n)` instead of top-level requirements.

For the quoted interface, call `(ddb:solve clauses)` with a quoted vector of `define` and `require`
forms. The solver groups repeated definitions by lexical name and returns
the winning premise names in first-declaration order. An optional second
argument selects the output columns, for example `'[c a]`.

Each `((hypo-net 'premise) [arguments] body ...)` declares a fixed-arity
candidate. Each family’s chooser proposes a tell to its shared selector in a fresh child situation.
The TTMS application runtime attaches that cell's versioned support to the
selected callable. Its result carries that support together with the
support of its inputs. This also applies to a single candidate and to
closures whose bodies return constants. The separate `ddb:project` operator
is available for explicitly supplied distributed TMS claims.

A checked
failed requirement contributes an entry to `:conflicts` containing the
expression, its result and the participating named decisions. Binary scalar
comparisons also report both observed operands. Entries describe failures
actually visited. One entry may explain an entire skipped subtree.
[Three-stage problem](../examples/hypotheses.lain) · [Benchmark](../benchmarks/hypotheses.clj)
