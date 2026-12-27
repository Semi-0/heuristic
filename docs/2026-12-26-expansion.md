# Reusing search results when a choice changes

[December 27 follow-up](2026-12-27-revisit.md) adds an optional continuation that remembers witnesses outside the current domain. Reopening the packing question took zero additional tells. The original measurements below describe `study:explore`.

December 26, 2026. **A Lain author can vary the available choices without starting the entire search over.** The helper is optional. The [opening prompt](../experiments/world-search/observatory/deepswe/open_prompt.txt) still leaves strategy, assignments, team size and revisions to the author. The author can send commands directly, write a policy or combine the two. The [interface reference](../experiments/world-search/observatory/deepswe/open.lain) now also describes the continuation.

[Private replay](/home/lain/reports/lain-deepswe-20261225/expansion/replay.html#event-9) · [Verification](/home/lain/reports/lain-deepswe-20261225/expansion/verified.txt) · [Final log](/home/lain/reports/lain-deepswe-20261225/expansion/final.log) · [Sources](/home/lain/reports/lain-deepswe-20261225/expansion/sources.sha256)

## What the author controls

A [finite trial](2026-12-26-study.md) supplies a Situation, ordered choices, required test and outputs. In this example a rectangle must have area six. An author may save a result, try two independent changes and choose what to do next.

```clojure
(define strategy:search true)
;; sample is the result of strategy:trial
(define seed (study:explore sample (data:vector 0 1)))
(define change (data:get seed :replace))
(define wider (change 0 (data:vector 1 2 3) (data:vector 1 0)))
(define taller (change 1 (data:vector 1 2 3) (data:vector 0 1)))
```

[Study networks](../experiments/world-search/observatory/study.lain) use the ordinary [DDB machine](../experiments/world-search/search/ddb.lain) with a recovery network that keeps the direct TTMS explanations separately. Each completed or exhausted search returns a callable. Its arguments are a zero-based domain index, replacement vector of distinct scalar values and search permutation. An edit does the following.

1. Keep the root, ordered columns, verifier and remaining domains bound in the continuation. Full witnesses must refer to the distinct choice cells in their original order. Use `study:run` for projections or custom recovery.
2. Keep solutions that still belong to the replacement domain. Search only values absent from the parent. Tightening or reordering a domain takes zero new tells. Each call leaves the parent available to other branches.
3. Reuse direct contradictions through the existing [proof checks](../experiments/world-search/search/proof.clj). Forget conclusions that depended on exhausting an old domain. Otherwise a previous proof that there was no solution could wrongly reject a newly available value. A direct contradiction with empty support still rules out every choice.
4. Return a new result with costs for this edit, retained answer count, direct conflict count and the next callable. Pending, erroneous or rejected inputs provide no usable continuation. The author keeps the compound data in Lain. Only an explicit projection crosses the effect boundary.

This logic assumes a fixed problem and a complete finite search. It does not import proof state across a changed test, an arbitrary Situation or a new evaluator. Removing a successful value and adding it later can require rediscovering that success. A strategy may independently retain its source through the existing World API.

## Optional dispatch

On the same first layout board, with two slots and three credits, [one ordinary plan](/home/lain/reports/lain-deepswe-20261225/expansion/dev/plain.clj) requested width alone. A second requested both workers. Both [orders](/home/lain/reports/lain-deepswe-20261225/expansion/plain.log) were admitted, all three callbacks returned and no rule was retained. Wall from a fresh pool and board through the order was 6.853 and 6.460 seconds respectively. Each measurement includes evaluator startup and excludes the return callbacks. This is a feasibility check, with one observation per team size. Neither plan used a trial, search library, comparison or revision. The author controlled how many slots to leave idle.

## Packing controls

The [packing program](../experiments/world-search/observatory/fixtures/packing.lain) was checked against five independent ordinary DDB solves and exhaustive arithmetic enumeration. Each domain in the table starts at one. A size of zero indicates an empty domain. A tell is an attempted assignment to a choice cell.

| State | Width × height domain sizes | Feasible pairs | Kept | New tells | Fresh tells |
|---|---|---|---:|---:|---:|
| Initial | 2 × 2 | None | 0 | 6 | 6 |
| Expand width | 3 × 2 | (3, 2) | 0 | 4 | 8 |
| Expand height too | 3 × 3 | (3, 2), (2, 3) | 1 | 6 | 12 |
| Expand height from initial | 2 × 3 | (2, 3) | 0 | 4 | 8 |
| Narrow width from 3 × 3 | 2 × 3 | (2, 3) | 1 | 0 | 8 |
| Remove all widths | 0 × 3 | None | 0 | 0 | 0 |
| Reopen widths | 3 × 3 | Both | 0 | 5 | 12 |
| Reorder widths from 3 × 3 | 3 × 3 | Both | 2 | 0 | 12 |

The original exhaustion used three resolutions. The next search kept four direct conflicts available and correctly found a new witness. None of those conflicts matched a newly added width. Reopening skipped seven rejected pairs with zero new recoveries. The eight states took 25 tells. Applying each shape's fresh count to all eight rows gives 66. The [recorded five fresh solves](/home/lain/reports/lain-deepswe-20261225/expansion/packing.json) actually used 34 tells. Wall was 28.165 s for the edit batch and 26.405 s for the five fresh solves. Batch sizes, startup and concurrent local checks differed. This evidence establishes work reuse only.

Seven checks rejected invalid permutations, output projection, output reversal, repeated choice cells, an unavailable index or duplicated replacement values. A separate area-four question returned only (2, 2). The boundary batch took 13.537 s.

## From competing rules to grants

The [layout author](../experiments/world-search/observatory/fixtures/expand_layout.lain) tests two programs that choose the next dimension. One dimension must equal two. The other gains two possible sizes. Both orders inherit two old solutions, avoid an already refuted value and reach all four feasible layouts. A strict comparison on equivalent answers selects three tells over four. The author revises the ordering network in a child Situation and retains the cheaper source, keeping the incumbent when it already wins. The [dispatch program](../experiments/world-search/observatory/fixtures/layout_dispatch.lain) invokes the selected rule and asks the corresponding worker to proceed. The comparator and the choice to request one worker are local to this example.

| Constraint | Rule change | Granted | Idle of two | Audit seconds | Order seconds |
|---|---|---|---:|---:|---:|
| Height | Yes | Height | 1 | 17.984 | 21.522 |
| Height again | No | Height | 1 | 16.260 | 18.404 |
| Width | Yes | Width | 1 | 22.714 | 25.052 |

[Isolated audits](/home/lain/reports/lain-deepswe-20261225/expansion/layout.json) and a second independent pass produced the same solutions, costs, rules and revisions. The [dispatch record](/home/lain/reports/lain-deepswe-20261225/expansion/dispatch.json) matched the audited histories. The three orders and local callbacks together took 65.904 seconds from opening through lease replay, excluding preparation of the common runtime and HTML export. The pool retired its evaluator after two requests. The third rebuilt the retained source in a fresh evaluator. The dispatch path received no prior audit output. Each order recomputed its local comparison. This can be expensive relative to the work saved.

A [different policy](../experiments/world-search/observatory/fixtures/width.lain) needed no finite search. With four slots it began with one worker, ran three concurrently on a split signal, let outstanding work finish after a join signal and issued one final report. The [barrier test](../experiments/world-search/observatory/check_width.clj) verified the overlap, five accepted callbacks, one remaining credit and [16 replayed events](/home/lain/reports/lain-deepswe-20261225/expansion/width.log).

## Reproduction and limits

- The [offline check](../experiments/world-search/observatory/check_expansion.clj) takes the installed open JSON and a private output directory. It uses ordinary isolated authors, the allocation port, local callbacks that echo their roles and the allocation ledger. Three callbacks were accepted and all ten events replayed. The [viewer](../experiments/world-search/observatory/web/app.js) displays explicitly attached scripted briefs as unverified. A brief neither proves a solution nor changes the ledger. The [browser checks](../experiments/world-search/observatory/check_expansion.cjs) cover history, costs, source navigation, rewind and escaping at 1344 and 390 pixels. The [older histories](/home/lain/reports/lain-deepswe-20261225/expansion/legacy.log) also passed. The row check allows 0.001 CSS pixel for differences between independently rounded edges. The [desktop](/home/lain/reports/lain-deepswe-20261225/expansion/1344.png) and [phone](/home/lain/reports/lain-deepswe-20261225/expansion/390.png) previews use the same event data.
- Heuristic base `55e2c88` plus local work, clean runtime `9f8516b`, no kernel changes. The test driver used a 900 MiB heap and one advertised CPU. Each isolated evaluator had 480 MiB, two advertised CPUs and a 45-second per-request timeout. One idle worker was allowed, at most two uses per evaluator in the expansion test. The tests used explicit numeric observations, no repository context, model, sampling, shell tools in the author, grading or campaign. The [installation snapshot](/home/lain/reports/lain-deepswe-20261225/expansion/open.json) retains the four-slot, 512-call, 131072-context, 12288-output, temperature 1.0 Flash settings as metadata only. The guide and its derived topology changed. The default opening, author, library and all 20 endpoint bindings were preserved.
- [World search](/home/lain/reports/lain-deepswe-20261225/expansion/suite.log) passed 33 tests and 366 assertions. [DeepSWE](/home/lain/reports/lain-deepswe-20261225/expansion/python.log) passed 270 tests. The [receipt check](/home/lain/reports/lain-deepswe-20261225/expansion/check.sh) verifies sources, artifacts, observations and prior evidence in a temporary tree with the earlier source versions restored.
- Early drafts could leave a result pending when selecting a branch after the search returned. The final implementation chooses a callable before starting expensive work. A separate pair of preliminary checks read a test file that I edited during execution. Both exited with a reader error. The files are preserved as diagnostics and excluded from the measurements. The complete check then exited successfully with the source files held fixed. The first example used a filename already occupied by the Observatory's display layout. I restored the original byte-for-byte, matched it against the index and 31 earlier copies and [verified the display controller](/home/lain/reports/lain-deepswe-20261225/expansion/controller.log). I moved the new example to `expand_layout.lain`, separated the advisory rows in the viewer and repeated the full offline check. The measurements above use the final files.
- These examples were written by hand. They demonstrate that the endpoint admits different policies, including policies that skip search. They do not measure how often Flash will choose a useful experiment or establish a wall-time advantage over Heuristic. The SCC pilot remains interrupted. No hosted deployment, benchmark, retry or grade.
