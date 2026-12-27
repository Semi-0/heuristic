# Composable search in Lain

Start with [two competing plans](examples/compete.lain) or a [team with nested goals](observatory/team-goal.lain). The [planner combinators](docs/goal-graphs.md#choosing-a-plan-at-the-current-situation) take ordinary Lain networks. A team can dispatch work when its own prerequisites pass and an agent slot is available.

Use the [OpenSession API](docs/execution.md#running-ddb-in-an-open-session) to keep a search running across receipts. An editor can join the same session at any time. The [small number problem](examples/session-goal.lain) also works with a scripted [session worker](examples/session-worker.lain).

Use the [continuation runner](docs/execution.md#constructing-a-runner-in-lain) to build the loop itself in Lain. The [two-witness example](examples/session-runner.lain) consumes results in either order, repairs a failed answer and preserves the other agent's ticket.

The [Lain Observatory](observatory/README.md) runs agent-written Lain networks in isolated child worlds. Try `./observatory/run.sh demo` to generate a standalone goal graph, inspect the failed arithmetic revision and replay its repair. The [dated report](../../docs/2026-12-24-observatory.md) includes benchmarks and the live transport limitation.

A situation records what happened in a settled propagator network. A continuation describes what can happen next. The [finite solver](search/ddb.lain), [scripted development task](examples/develop.lain) and [candidate experiment](examples/improve.lain) share these two interfaces.

Run the commands below from `experiments/world-search/`. The [launcher](run.sh) uses the Clojure CLI and the sibling checkout `lain-embedded-cells` at `9f8516b3706a2eaa6b1f8816fc4395dc9ff4af16`. Override the checkout with `LAIN_RUNTIME`. On this sandbox set `export WORLD_OFFLINE=1` to initialize the unused clj-uuid v1 field without network interface enumeration. Compiler-2 still generates normal v7 IDs. Each invocation starts a fresh JVM. No model or service is required.

## December 25 research checkpoint

The [historical SWE comparison](../../docs/2026-12-24-swe-observatory.md#final-review-of-graph-2rum4eoy) has one official graph success and two ungraded attempts. Heuristic resolved two of three. On Django, the shared success, graph search took 3h 02m 15s including planning versus 19m 53s. [Time with a model active](../../docs/2026-12-24-swe-observatory.md#where-the-historical-time-went) accounted for 88.3% of the gap.

The later [scoped planner](../../docs/2026-12-25-swe-observatory.md#planner-library-scopes) reduced combined time through verification from 146.78 to 108.06 seconds on four local repairs with scripted model replies. The [same Lain policy](observatory/fixtures/questions.lain) selected two measurements and delegated a repair in each case. Both sets of journals replayed with matching decisions. The live speed and resolution goals remain open.

To pick up the work, follow [the question selection example](observatory/swe/README.md#choosing-which-checks-to-run). A useful next test is whether the surviving hypothesis can choose a preauthorized repair without the final model request. Preserve the one-use tool limits and independent verification. A fresh SWE run needs separate authorization.

The dated reports link to local evidence under `/home/lain/reports`. Those links work on the original machine. Private traces, provider responses, dashboard exports and the SWE archive stay outside this repository.

## Executable tutorial

Every row is independent. The table shows stable outputs or selected fields. Cell identities and map order can vary.

| Step | Run | Read the source and check the result |
|---|---|---|
| 1. Sample a world | `./run.sh example world` | [World](examples/world.lain) returns `[:initial :pending]`. |
| 2. Try hypothetical inputs | `./run.sh example arithmetic` | [Arithmetic](examples/arithmetic.lain) leaves the root pending. The sibling reads 2 and the sum reads 4 with two premises. |
| 3. Branch and replay | `./run.sh example situation` | [Situation](examples/situation.lain) computes 5 along both paths and on replay. The final possibility checks are false and true. |
| 3a. Join branches | `./run.sh example join` | [Join](examples/join.lain) returns `[5 2 :incompatible]` for a sum, support size and conflicting replay. |
| 4. Compose small steps | `./run.sh example sequence` | [Sequence](examples/sequence.lain) returns `[1 :completed true]`. |
| 5. Explore alternatives | `./run.sh example alternatives` | [Alternatives](examples/alternatives.lain) returns `[1 2]`. |
| 6. Recover on evidence | `./run.sh example recovery` | [Recovery](examples/recovery.lain) replaces the failed choice and returns `[2 true]`. |
| 7. Solve a finite question | `./run.sh example one` | [One variable](examples/one.lain) gives `[[1]]` after five tells and four recoveries. |
| 7a. Inspect the proof operations | `./run.sh example proofs` | [Proofs](examples/proofs.lain) gives `[true false 0 true]`. Only one branch matches, backjump reaches depth zero and resolution removes the pivot. |
| 7b. Enumerate ordered triples | `./run.sh example pythagorean` | [Pythagorean](examples/pythagorean.lain) gives `[[3 4 5] [4 3 5]]` over 1 through 5. |
| 8. Develop a partial goal | `./run.sh example develop` | [Develop](examples/develop.lain) finds two ports, suspends for the evaluator and finishes with zero open obligations and three supporting premises. |
| 9. Compare candidate revisions | `./run.sh example improve` | [Improve](examples/improve.lain) returns `[[:rejected 1 10] [true 3 13] [:rejected 2 11]]`. Each triple gives verdict, retained history size and score. |

## Optional model guidance

[Guided choices](guided/README.md) connects a model to suspended branches. Run `./guided/run.sh demo` for the controlled retry and `./guided/run.sh test` for its separate tests. The live transport is opt-in.

## Guide and verification

- [Architecture](docs/architecture.md) · [World](docs/world.md) · [Situation calculus](docs/situation-calculus.md)
- [Continuations and receipts](docs/continuations.md) · [Combinators and laws](docs/combinators.md) · [Execution and host entry points](docs/execution.md)
- [Dependency-directed backtracking](docs/ddb.md) · [Goal graphs](docs/goal-graphs.md) · [Self-improvement](docs/self-improvement.md)
- [Measurements and reproduction](docs/benchmarks.md) · [Dated report](../../docs/2026-12-23-composable-search.md) · [Historical sources](reference/README.md)

Run `./run.sh test` for the whole experiment. The optional scopes are `test world` for [world isolation](tests/world_test.clj), `test search` for the [original exhaustive checks](tests/search_test.clj) and `test flow` for [continuation and application checks](tests/flow_test.clj) plus [proof and stepping checks](tests/ddb_test.clj). Use `./run.sh compare 3` for the historical and composed Lain solvers or `./run.sh bench 3` for stock compiler-2 and the composed solver.
