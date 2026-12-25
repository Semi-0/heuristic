# Immutable worlds and dependency-directed backtracking

**Follow-up.** The [composable search report](2026-12-23-composable-search.md) describes the successor. This report retains the original results. Its solver source and reproduction inventory are available in the [historical overlay](../experiments/world-search/reference/README.md).

The [standalone experiment](../experiments/world-search/README.md) runs against compiler-2 at `9f8516b3706a2eaa6b1f8816fc4395dc9ff4af16` from workspace base `667f4ea09474d384a29a336a73dcbc9f60866dcf`. All inputs are local and controlled. No model or editor is involved.

## Baseline

December 23, 17:46 UTC. The ten composition checks in the earlier [probe](/home/lain/reports/ddb-comparison-20261223/lain-composition/check.clj) reproduced. The stock three-source repair solver returned eight answers for b² = c over 1 through 4 with 73 withdrawals. The separate precise-certificate adapter then failed with “Exhausted choices require a resolved no-good”. The stock solver remains the comparison arm.

## API audit and design

The earlier editor experiment keeps named frames, masks and run records in a mutable session. The standalone library has no editor dependency. The following boundaries were verified in the pinned checkout.

| Existing API | Use in this experiment |
|---|---|
| `session/create-session`, `session/extend-session`, `session/advance` | Install the library and pure question, sample a settled root, add a premise or introduce a lexical shadow. |
| Connected input IDs and frozen snapshot protocols | Read open cells and inspect node metadata and adjacent edges. |
| `run-flat-gur-once`, `TraceProjection`, `premise-publication/content` | Publish an addition privately and project a scalar with original TTMS support and state. |
| `application/install-application`, `core/eval-cell`, `runner/run-network` | Apply each Lain-selected continuation using a reusable immutable application checkpoint. |
| Propagator operators, runner transforms and local cell evaluation bindings | Gate conflict notifications and count execution without patching global handlers. |

[World primitives](../experiments/world-search/world/primitives.clj) keep compact lineage separate from the live session. [Situations](../experiments/world-search/world/situation.lain) explicitly retain their parents. [Search](../experiments/world-search/search/ddb.lain) holds the active prefix stack, returned tuples and learned knowledge outside the child worlds. The Clojure adapter supplies lexical argument expansion, finite collection operators, a contradiction observer and a generic loop over unary Lain networks.

Two probes changed the implementation. A direct TTMS merge into a plain literal produced an error even for equal numbers. The search shorthand now preserves forward transport to a fresh cell and requires equality with the literal. Also, a conjunction exposed a contradiction before all its support arrived. An unversioned event map then conflicted with the later proof. The observer now publishes a supported marker. Recovery checks the settled required Boolean and matching evidence before learning.

## Verification through M6

On December 23 at 18:06 UTC, the [focused suite](../experiments/world-search/tests/run.clj) finished 11 tests and 145 assertions with zero failures or errors in a fresh JVM. The first independent world run preceded search implementation. The full harness and compiler suites were outside the run.

- M1–M3 passed arithmetic branching, unchanged parent and siblings, independent shadowing, exact disposable support and versions, unchanged parent topology, history-only release and replay of distinct paths.
- M4 passed with zero contradiction notifications and zero DDB calls on the consistent fixture. The multiple-repair fixture produced 11 supported notifications and 7 recovery calls because support can evolve within a branch.
- M5 passed all six exhaustive oracles and matched the stock solver in every run. Each Lain run recorded zero source withdrawals. The irrelevant-variable case had two backjumps and four pruned proposals. The unsatisfiable case resolved to the empty nogood. In the multiple-repair case, three failed candidates were each followed by a candidate that differed in multiple choices. Separate tests rejected stale external versions, kept pending and error results distinct from exhaustion, and exercised a wrapper around DDB.
- M6 measured higher time, allocation and activation counts for the Lain implementation in every fixture. The scope ends here.

## Measurements

[Fixture definitions](../experiments/world-search/benchmarks/cases.clj) and [runner](../experiments/world-search/benchmarks/compare.clj) use the same domain and predicate in both arms. Stock is compiler-2's Clojure `:repair` solver. The Lain arm includes session sampling, policy application setup and all nested runs. Both arms exclude source compilation, initial preparation and oracle checks. The two representations have different initial graph sizes.

One warm-up and three measured repetitions per arm and fixture produced 48 checked runs. The order alternated within each pair. The table gives medians. [Compact results](../experiments/world-search/benchmarks/results.edn) include the individual timings. The node columns give prepared, peak and returned network environment sizes. Peak is the largest individual network seen at a runner activation. Allocation is cumulative calling-thread allocation via ThreadMXBean. These counters do not measure peak live heap or garbage collection. DDB calls count dispatches of the Lain policy only.

| Fixture | Arm | Tuples | ms | Allocated MiB | Activations | Nodes before / peak / after | Withdrawals | DDB calls |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Pythagorean | Stock | 2 | 3,234.3 | 5,399.9 | 59,641 | 494 / 722 / 494 | 129 | — |
| Pythagorean | Lain | 2 | 7,877.8 | 14,453.1 | 163,862 | 2135 / 2663 / 2139 | 0 | 123 |
| Irrelevant | Stock | 9 | 355.9 | 590.3 | 6,829 | 486 / 629 / 486 | 28 | — |
| Irrelevant | Lain | 9 | 999.2 | 1,819.9 | 18,743 | 2062 / 2590 / 2066 | 0 | 2 |
| Unsatisfiable | Stock | 0 | 570.9 | 956.1 | 11,266 | 486 / 650 / 486 | 26 | — |
| Unsatisfiable | Lain | 0 | 895.4 | 1,648.0 | 17,190 | 2081 / 2609 / 2085 | 0 | 9 |
| Disjunction | Stock | 15 | 741.8 | 1,258.5 | 13,723 | 486 / 671 / 486 | 29 | — |
| Disjunction | Lain | 15 | 1,809.0 | 3,294.0 | 35,578 | 2098 / 2626 / 2102 | 0 | 12 |
| Multiple | Stock | 1 | 208.8 | 346.1 | 4,125 | 482 / 712 / 482 | 7 | — |
| Multiple | Lain | 1 | 1,007.3 | 1,849.7 | 18,498 | 2137 / 2665 / 2141 | 0 | 7 |
| Consistent | Stock | 8 | 134.8 | 215.0 | 2,499 | 482 / 647 / 482 | 7 | — |
| Consistent | Lain | 8 | 618.3 | 1,143.5 | 11,546 | 2082 / 2610 / 2086 | 0 | 0 |

Both ordered triples, [3, 4, 5] and [4, 3, 5], were returned over the inclusive range 1 through 5. The Lain median was 2.44 times the stock solve time. Returned networks grew by four nodes in each Lain fixture and zero in the stock arm. The arithmetic tests also checked that private calls leave the parent environment untouched. These finite, single-thread results provide no general scaling guarantee.

## Reproduction

Run from [the experiment directory](../experiments/world-search/README.md) with the pinned compiler-2 checkout. This host used AArch64, Temurin 21.0.12.1, an 896 MiB maximum heap, two visible processors and a single solve thread. The sandbox denied network interface enumeration, so the launcher's optional offline flag supplied the unused clj-uuid v1 initializer. Runtime v7 ID generation was unchanged. No model settings, credentials or provider requests apply.

```sh
export WORLD_OFFLINE=1
./run.sh bench 3
./run.sh test
./run.sh example one
LC_ALL=C bash -c 'sha256sum run.sh */*clj */*.lain | sha256sum'
```

The measured source digest was `9e0d2bf992b41aa585fba00761943e99191c1ecd269ab0189f27e85232a61149`. The last example returned `[[1]]` after five tells and four recovery calls. The runtime checkout remained clean.
