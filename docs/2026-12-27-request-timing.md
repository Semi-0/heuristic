# Request timing in the archived SWE comparison

December 27, 2026. **Historical evidence only.** The [current DeepSWE research target](DDB-GOAL.md) compares DDB with Autolith. These are earlier SWE-bench Verified results from [graph-mo4de0nm](2026-12-25-swe-observatory.md). No model, solver, grader or campaign ran for this analysis.

## Which times differed

The [reconstructed comparison](/home/lain/reports/lain-swe-observatory/request-time-20261227/request.json) matches the [previous score](2026-12-26-paired-clocks.md). Within two hours DDB solved three of three and historical Heuristic solved two. Each matched issue had a passing grade on both sides. Times below include the work from each recorded start through submission. The last two columns add recorded grading durations.

| Issue | DDB seconds | Heuristic seconds | Matched | DDB with grading | Heuristic with grading |
|---|---:|---:|---|---:|---:|
| Django 12155 | 491.84 | 1,193.42 | Yes | 577.74 | 1,271.69 |
| SymPy 13480 | 107.77 | 1,804.40 | Yes | 239.60 | 1,933.69 |
| Sphinx 9230 | 301.25 | 439.72 | Only DDB passed | 384.73 | 523.77 |
| Matched sum | 599.61 | 2,997.82 | Two issues | 817.34 | 3,205.38 |

Heuristic divided by DDB gives 5.00× to submission and 3.92× with grading. DDB included runtime acquisition, reading, planning, coordination, selected checks and copying the submission. Heuristic started after checkout and JVM readiness and stopped before exporting the diff. Historical gaps between submission and grading are unavailable. A passing final patch cannot date the earliest correct intermediate state.

The [request audit](../experiments/world-search/observatory/swe/request_timing.py) partitions the difference in submission time. Each request runs from the journal start to the recorded response or explicit retirement. A request can overlap shell work and verification. For each arm, wall time equals summed request durations minus overlapping request time plus time outside all requests. The following terms add to the observed difference. Positive values favor DDB.

| Seconds | Django | SymPy | Matched sum |
|---|---:|---:|---:|
| Whole Heuristic calls whose replies exceeded 12,288 tokens | 610.723 | 735.942 | 1,346.665 |
| Other Heuristic request time minus all DDB request time | −199.622 | 892.896 | 693.274 |
| Extra overlap in DDB | 315.448 | 50.198 | 365.646 |
| Heuristic minus DDB time outside requests | −24.966 | 17.594 | −7.372 |
| Difference through submission | 701.584 | 1,696.630 | 2,398.213 |

The three long replies contained 21,887, 12,562 and 13,188 completion tokens. Counting their full durations identifies where time went. It cannot predict what a shorter limit would have saved. The overlap term represents 15.2% of the difference. It includes calls retired without a reply, and concurrent requests can also influence the model's choices and throughput.

SymPy supplied 70.7% of the difference. One worker supplied both the selected check and the patch while the other's first request remained outstanding. On SymPy the calls that returned replies had zero overlap with one another. On Django they overlapped by 257.386 s. Across both tasks, DDB had a request outstanding for 558.753 s, including 76.608 s with only a request that later retired. Time outside requests was 40.857 s for DDB and 33.485 s for Heuristic.

Heuristic returned 14 replies on matched issues with 102,158 completion tokens, including 99,180 reasoning tokens. DDB started 18 requests, received 16 replies and recorded 20,768 completion tokens, including 18,811 reasoning tokens. On all three issues those counts were 22 Heuristic replies, 39 DDB starts, 35 DDB replies and four DDB retirements. Partial token counts on retired requests are unknown.

## Source and verification

Both arms used qwen3.8-flash-next with thinking enabled, xhigh effort and temperature 1.0. Heuristic used one worker with no explicit reply cap. [DDB settings](/home/lain/reports/lain-swe-observatory/graph-mo4de0nm/protocol.json) allowed two workers with independent 7,200 s deadlines and 12,288 output tokens per call. The archive establishes no common context ceiling. The DDB run used the earlier exploration policy without a live planner. No agent invoked adaptive hypothesis selection. Different prompts, settings, dates and worker counts limit attribution.

The [strict score importer](../experiments/world-search/observatory/swe/compare_archive.py) now rejects the archive because the original watchdog receipt has rotated out of local storage. The [service log](/home/lain/reports/lain-swe-observatory/request-time-20261227/job.log) preserves startup and resource use. It cannot independently confirm exit status. The [December 25 review](/home/lain/reports/lain-swe-observatory/launch-2026-12-25-0309/review/index.json) recorded completion. No receipt was recreated. The new output leaves the watchdog field null.

The separate task check requires the prior comparison and its [recorded digest](/home/lain/reports/lain-deepswe-20261225/paired-clocks/receipts.sha256) in this case. It compares all reconstructed scores, verifies task and trace identities and checks the grade and timing records. The [independent check](/home/lain/reports/lain-swe-observatory/request-time-20261227/check.py) also reconciled [all six grades and all three selected checks](/home/lain/reports/lain-swe-observatory/request-time-20261227/check.log). Each selected command exited 1 on base and 0 on the winning patch. Overlap differed from the earlier polling audit by less than 10 ms per issue because that audit used collection time and submission as endpoints.

From the Observatory SWE directory, using the existing evaluation Python environment, the read-only invocation is

```sh
python3 -B request_timing.py /home/lain/reports/lain-swe-observatory/graph-mo4de0nm \
  --previous /home/lain/reports/lain-deepswe-20261225/paired-clocks/swe.json \
  --sha256 5d596bf407230ecf73e08cb20ff100b2d0cfa2aab8354955b6d4c5c5686769f2
```

[Source and evidence digests](/home/lain/reports/lain-swe-observatory/request-time-20261227/sources.sha256) accompany [nine SWE tests](/home/lain/reports/lain-swe-observatory/request-time-20261227/scorer-tests.log) and [48 DeepSWE timing and observer tests](/home/lain/reports/lain-swe-observatory/request-time-20261227/clock-tests.log). Workspace base `55e2c88` plus local work, runtime `9f8516b` clean. No kernel changes.
