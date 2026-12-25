# Practicality comparison

For the measured December 23 source, apply the [archived composable search overlay](../reference/composed/README.md) before running the digest and comparison below.

The question is how much the compositional interface costs relative to the original immutable **Lain** solver. The [December baseline](../../../docs/2026-12-23-world-search.md) and its [measurements](../benchmarks/results.edn) separately compare that solver with stock compiler-2 repair. The [profile](../../../docs/2026-12-23-world-search-profile.md) records an abandoned collection optimization. Neither arm here uses that optimization.

## Reproduction

Run from the [experiment directory](../README.md) with compiler-2 at `9f8516b3706a2eaa6b1f8816fc4395dc9ff4af16`. Workspace base `667f4ea09474d384a29a336a73dcbc9f60866dcf` predates the experiment files. The source digest below covers the measured paths, including the [original manifest](../reference/manifest.sha256). [Verify the historical overlay](../reference/README.md) before comparing. The host used AArch64, Temurin 21.0.12.1, Clojure 1.12.4, an 896 MiB maximum heap, two visible processors and one solve thread. No model or provider was involved.

```bash
export WORLD_OFFLINE=1
LC_ALL=C bash -c 'sha256sum run.sh world/*.clj world/*.lain search/*.clj search/*.lain benchmarks/{cases,measure,practical}.clj reference/manifest.sha256 | sha256sum'
./run.sh compare 3 > /tmp/world-comparison.edn
./run.sh test
```

Measured source SHA-256 is `e63944d1cdbc6491cf897e957f6d968ddc8572ee45d96d8baae9e3b4bac0d484`. The [launcher](../run.sh) uses separate JVMs to load the historical and current namespaces, in that order. Each [fixture](../benchmarks/cases.clj) gets one warm-up (trial −1) and three measured solves. Each of the 48 rows in [composed.edn](../benchmarks/composed.edn) is an independent EDN form. Take the median of each field grouped by case and arm after excluding trial −1.

The [comparison](../benchmarks/practical.clj) verifies exact exhaustive answer sets including cardinality, terminal status, exclusion of no valid tuple by learned nogoods, matching handler counts and zero source withdrawals on every run. Compilation, preparing the question and oracle checks are outside the timed interval. Sampling, application setup, all inner propagation and the observation hooks are included. The [stock comparison](../benchmarks/compare.clj) remains available as `./run.sh bench 3`.

## Measurement definitions

- Time is wall time in milliseconds. MiB is cumulative calling-thread allocation from ThreadMXBean, divided by 1,048,576. The [runner instrumentation](../benchmarks/measure.clj) counts activations with a nonempty task queue and unique retracted source versions.
- Checkpoints are peak distinct active problem worlds at observed step boundaries. Count the original current world and frame parents or the composed current situation and its ancestors. Neither count includes application templates, transient propagation graphs or aliases held by callers.
- Continuations are peak outstanding control records. Count one runnable task, all active choice frames and each pending sequential or recovery frame. This solver uses one runnable path and no external waits. This measure excludes future values inside a domain vector and is specific to these finite searches.
- Tells count published scalar choices. DDB counts calls to the recovery policy. Multiple propagator notifications can precede one recovery.

## Medians

| Fixture | Solver | ms | MiB | Activations | Checkpoints | Continuations | Tells | DDB |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| consistent | original | 618.7 | 1133.2 | 11554 | 4 | 4 | 14 | 0 |
| consistent | composed | 1134.3 | 2074.4 | 19016 | 4 | 7 | 14 | 0 |
| disjunction | original | 1810.9 | 3263.3 | 35568 | 4 | 4 | 39 | 12 |
| disjunction | composed | 2917.1 | 5099.1 | 52853 | 4 | 7 | 39 | 12 |
| irrelevant | original | 990.2 | 1798.3 | 18739 | 4 | 4 | 19 | 2 |
| irrelevant | composed | 1589.2 | 2870.4 | 26226 | 4 | 7 | 17 | 2 |
| multiple | original | 1003.9 | 1834.4 | 18513 | 4 | 4 | 14 | 7 |
| multiple | composed | 1037.7 | 1916.3 | 14852 | 4 | 7 | 6 | 3 |
| pythagorean | original | 7846.0 | 14362.4 | 163862 | 4 | 4 | 155 | 123 |
| pythagorean | composed | 10580.0 | 19229.4 | 223472 | 4 | 7 | 155 | 123 |
| unsatisfiable | original | 897.7 | 1631.6 | 17177 | 4 | 4 | 13 | 9 |
| unsatisfiable | composed | 1447.8 | 2587.5 | 24857 | 4 | 7 | 13 | 9 |

## Interpretation

Both implementations matched all six exhaustive oracles with zero source withdrawals. The new implementation paid higher median time and cumulative allocation in every fixture. For Pythagorean search the medians were 10.58 s and 7.85 s, a ratio of about 1.35. Checking each prefix avoided two tells in the irrelevant case. In the multiple-repair case it reduced tells from 14 to 6, DDB calls from 7 to 3 and activations from 18,513 to 14,852. That case still took slightly longer in the measured rounds.

Both paths reached four problem checkpoints. The new attempt adds three explicit continuation frames at maximum depth. Removing frame-local world fields did not reduce the observed checkpoint peak. The comparison includes different application topologies and instrumentation costs. Fixed process order, three small samples and a single host limit inference. These results do not isolate the cost of each combinator or measure live heap, GC pauses or performance of suspended goal graphs.

Open questions include how the number of retained successes grows for wide nested joins, whether template setup can be shared safely across external steps and how to measure live retention during long waits. The current implementation keeps ordinary propagator collections and immutable sessions.
