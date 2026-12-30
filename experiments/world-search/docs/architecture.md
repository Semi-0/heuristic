# Architecture

A continuation `K` maps a branch state to a step. Each composition of two continuations is also a `K`. A situation `S` is a different value, a settled world with its parent and incoming action. Retaining an `S` is enough to start any number of futures from the same history.

```text
sensed session → world W0 → initial situation S0
                                      ├── tell a → Sa ─┐
                                      └── tell b → Sb ─┴→ replay at S0 → Sab
                              ready continuations          validate evidence
```

[World primitives](../world/primitives.clj) use a private compiler-2 session checkpoint, lexical frame and compact lineage. [Situations](../world/situation.lain) additionally retain the live parent so recovery can move to a precise prefix. A choice continuation needs the values left to try and their failure proofs. Its current situation already gives it a checkpoint. Keeping these responsibilities separate allows the same history to feed a solver, a goal-directed task or a controlled evaluation.

## From cells to applications

1. **Cells and boundaries.** TTMS publications carry support and version state through ordinary propagators. The host can settle a pure addition, read a frozen topology, validate a proof or replay a compatible history. The [World extension](../world/primitives.clj) loads without search.
2. **Lain networks.** The [combinators](../search/continuations.lain) build descriptions. Unary networks inspect a state and return a step. The [adapter](../search/adapter.clj) calls them through compiler-2's application installer. The existing tail-call envelope is unchanged. Policy maps and vectors still pass through ordinary cells.
3. **Scheduling.** The [FIFO interpreter](../search/flow.clj) expands a description or invokes one unary network. It handles joins, requests and delivery. It has no domain ordering, objective function or rules for learning. The names `then`, `either`, `both` and `recover` denote reusable futures. The design follows the closure of painter composition in Abelson and Sussman's *Structure and Interpretation of Computer Programs*, §2.2.4, and the serial and fan-out composition in Hanson and Sussman's *Software Design for Flexibility*, §2.1.
4. **Policy.** [DDB](ddb.md) picks a repair using supporting choices. [Development](goal-graphs.md) obtains tasks by following the unresolved network. [Candidate evaluation](self-improvement.md) compares scores on children of an accepted situation.

## Finite search cursors

A [search cursor](../search/adapter.clj) can use the same unary application across several steps. It keeps at most 16 plans under `:search.adapter/plans`, keyed by callable and tied to the identical root network. Each plan is a settled network with an empty input. Each invocation supplies fresh state. A [Lain inspector](../tests/flow_test.clj) can therefore see different child Worlds through the same continuation. Decisions, observations and conflicts still come from the current branch.

A fork shares immutable plans. Changing the root invalidates them. Suspension, termination and overflow drop the registry. Holding old cursors can retain their networks. The bound counts entries, so memory usage depends on the network. Generic `open-flow` callers do not opt into cross-step reuse. The registry is host execution state and is excluded from the logical World.

## Evidence and knowledge

An observation is a claim about a cell at one checkpoint. A changed value, status, support or version can invalidate it. Each successful checked branch carries its observations into a join. An explanation projects a current failure onto tells and external premises. Learned knowledge is a separate, immutable value scoped to the sampled problem. A subsequent choice sees it only if the caller threads it forward. Branching never changes a sibling or withdraws its premises.

The examples model deterministic, single-threaded execution. Physical parallelism, provider calls, durable checkpoints and a general planner remain open research. No compiler, runtime, editor or deployment changes are needed.
