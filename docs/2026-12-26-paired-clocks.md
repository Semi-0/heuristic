# Paired timing and repository sensitivity

The [December 27 update](2026-12-27-request-timing.md) records expiry of the SWE watchdog receipt and rechecks the task evidence against this report's saved comparison. The [current DeepSWE target](DDB-GOAL.md) uses Autolith.

The [subsequent live pilot](2026-12-26-open-blazux.md) has its own freeze. The archived results below exclude it.

December 26, 2026. **The earlier SWE comparison has two shared successes. The interrupted DeepSWE pilot has none.** This read-only audit used existing grades and offline controls. It made no model requests, launched no campaign, and changed no hosted replay.

[Historical SWE results](/home/lain/reports/lain-deepswe-20261225/paired-clocks/swe.json) · [Archived DeepSWE status](/home/lain/reports/lain-deepswe-20261225/paired-clocks/archived.json) · [Verification](/home/lain/reports/lain-deepswe-20261225/paired-clocks/verified.txt)

## What the earlier SWE result measures

The [SWE importer](../experiments/world-search/observatory/swe/score.py) rechecked the three assignments in [graph-mo4de0nm](2026-12-25-swe-observatory.md). The [comparison](../experiments/world-search/observatory/swe/compare_archive.py) also checks the terminal against the scored tasks. DDB submitted three passing patches within two hours per task. Heuristic submitted two. Both solved Django and SymPy. Only DDB solved Sphinx.

| Matched tasks | DDB seconds | Heuristic seconds | Ratio of totals | Geometric mean of ratios |
|---|---:|---:|---:|---:|
| Submission | 599.61 | 2,997.82 | 5.00× | 6.37× |
| Submission plus grading | 817.34 | 3,205.38 | 3.92× | 4.21× |

The first ratio reproduces the original report. The geometric mean gives equal weight to each matched task on a log scale. Here is how much each repository affected the result.

| Repository omitted | DDB passes | Heuristic passes | Shared successes | Submission ratio of totals | With grading |
|---|---:|---:|---|---:|---:|
| Django | 2/2 | 1/2 | SymPy | 16.74× | 8.07× |
| SymPy | 2/2 | 1/2 | Django | 2.43× | 2.20× |
| Sphinx | 2/2 | 2/2 | Django and SymPy | 5.00× | 3.92× |

DDB was faster on each shared success. SymPy accounts for about 71% of the submission time saved. Sphinx accounts for the difference in resolution. One attempt per method and two shared successes give little evidence about performance on other repositories or the variability of model choices.

The DDB clock includes runtime acquisition, reading, planning, exploration, coordination, selected checks and copying the submission. Historical Heuristic started after checkout and JVM readiness and stopped before exporting the diff. The second row **adds recorded grading durations**. Gaps between submission and grading are unavailable. A final grade cannot date the earliest correct intermediate patch.

Both arms used Flash, temperature 1.0, thinking on and xhigh effort. Historical Heuristic used one agent without the same explicit per-reply limit. The earlier DDB arm used two workers and a 12,288-token reply cap. [Original settings, journals and costs](2026-12-25-swe-observatory.md) document 39 DDB calls and 22 Heuristic calls for all three issues. The earlier result predates the open Lain author.

## DeepSWE accounting

The [scorer](../experiments/world-search/observatory/deepswe/pilot_metrics.py) associates each frozen pair with the [pinned plan](../experiments/world-search/observatory/deepswe/pairs.json) by revision, pair number, task, base and order. The [shared comparison](../experiments/world-search/observatory/matched.py) keeps all ten planned tasks in the main denominator. It reports submissions by two and three hours conditional on an eventual independent pass. A separate count requires the independent grade by the same cutoff. Matched times use the same successful submission cohort for submission, elapsed time through grade and full wall including release. Baseline divided by DDB above one favors DDB.

The nine omissions drop a whole repository each. Omitting HTTPX drops pairs 2 and 4 together. The original pair numbers remain stable. Interrupted and pending arms have explicit counts and contribute no timing ratios. An empty matched set has no speed estimate.

The current runner hash differs from the original SCC runner. The [first check](/home/lain/reports/lain-deepswe-20261225/paired-clocks/before/old.err) rejected that mismatch. The [archive check](/home/lain/reports/lain-deepswe-20261225/paired-clocks/archive.py) copied the archived tree to a temporary directory, added only the offline scoring changes and reproduced the original frozen inputs byte for byte. All prior per-arm fields and comparisons matched. [SCC](2026-12-26-pilot.md) ended interrupted after 3,520.203 seconds of wall. The other nine DDB and ten Autolith arms were unstarted. There are zero graded pairs. No comparison to Autolith follows from this archive.

## Reproduction and limits

- Heuristic base `55e2c88` with [local source hashes](/home/lain/reports/lain-deepswe-20261225/paired-clocks/sources.sha256). Clean runtime `9f8516b`. Zero kernel changes.
- All 20 offline client bindings and the [open inputs](/home/lain/reports/lain-deepswe-20261225/paired-clocks/open.json) matched the previous snapshot. Settings include four available slots, 512 calls per assignment, 131,072 context tokens, 12,288 output tokens per call and temperature 1.0. No new sample was drawn.
- [278 DeepSWE tests](/home/lain/reports/lain-deepswe-20261225/paired-clocks/python.log) and [six SWE scoring tests](/home/lain/reports/lain-deepswe-20261225/paired-clocks/swe-tests.log) passed. Controls cover clock order, invalid grades, late verification, ties, stable identities, repository omissions and missing terminal evidence.
- The [read-only verifier](/home/lain/reports/lain-deepswe-20261225/paired-clocks/check.sh) rechecks hashes, stored test logs, bindings, the earlier evidence chain and both archives. It does not execute solvers. Live effectiveness of the new author remains unmeasured.
