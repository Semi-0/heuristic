# Four and eight available model slots in Flash DDB

## Final results

December 25, 09:01 CET. **Four slots delivered 6/6 assignments within two hours and eight slots delivered 5/6.** On five blocks where both delivered, four won four times. Its geometric speedup was **1.25×** including setup and verification. The earlier fixed pair also delivered 6/6 with 116 requests, compared with 191 at four and 308 at eight. These results favor keeping the initial pair small. They do not establish an optimal worker count.

This report supersedes the [interrupted comparison](#interrupted-comparison). There are three different programming projects, each repeated twice with the order of the ceilings reversed. The six second-pass trials all delivered. The only failure was the first eight-slot Snailfish submission, which passed all public cases but only 93/144 held-out cases. A thermal interruption produced no submission and is accounted for separately. The study used the predefined [Lain expansion policy](../experiments/world-search/observatory/flash/slots.lain) and parallel public checks throughout. No agent wrote a new allocation rule or replaced a worker during these trials.

### Trial measurements

[Download all 12 rows and matched controls as CSV](2026-12-25-flash-slots.csv). Each row repeats the corresponding historical times and flags for its block. Filter on delivery for both methods before dividing times.

All times are seconds. Setup ends at the first request. Policy sums the time spent on Lain decisions. Public is the first passing candidate on any branch. Selected is the first public pass of the submitted bytes by the winning worker. Handoff runs from that pass through submission, cancellation and public recheck. Freeze is the full assignment wall to the frozen submission. Graded includes independent evaluation and cleanup. The intervals overlap. Calls count issued model requests, feedback counts messages observed in subsequent requests and jumps count distinct DDB repairs. A pass requires explicit submission and all public and held-out checks within the protocol.

| Project and pass | Slots | Grade | Setup | Policy | Public | Selected | Handoff | Freeze | Graded | Calls | Feedback | Jumps |
| --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Aplenty 1 | 4 | Pass | 16.02 | 7.53 | 126.97 | 249.77 | 11.07 | 260.83 | 260.99 | 40 | 36 | 10 |
| Aplenty 1 | 8 | Pass | 0.72 | 7.77 | 306.00 | 306.00 | 45.18 | 351.18 | 351.37 | 55 | 47 | 11 |
| Snailfish 1 | 4 | Pass | 0.72 | 6.19 | 196.98 | 740.14 | 3.72 | 743.85 | 744.45 | 31 | 27 | 9 |
| Snailfish 1 | 8 | Fail | 0.74 | 4.71 | 224.39 | 224.39 | 10.67 | 235.06 | 235.60 | 38 | 30 | 7 |
| Almanac 1 | 4 | Pass | 0.72 | 5.00 | 194.06 | 268.33 | 38.06 | 306.39 | 306.56 | 24 | 20 | 5 |
| Almanac 1 | 8 | Pass | 0.74 | 8.13 | 202.80 | 252.70 | 337.97 | 590.66 | 590.86 | 63 | 55 | 14 |
| Aplenty 2 | 4 | Pass | 0.77 | 2.99 | 194.19 | 194.19 | 8.10 | 202.29 | 202.46 | 23 | 19 | 2 |
| Aplenty 2 | 8 | Pass | 15.30 | 11.90 | 156.58 | 758.66 | 22.80 | 781.46 | 781.69 | 86 | 78 | 12 |
| Snailfish 2 | 4 | Pass | 0.75 | 7.65 | 261.01 | 814.38 | 10.72 | 825.10 | 825.60 | 51 | 47 | 9 |
| Snailfish 2 | 8 | Pass | 0.74 | 3.04 | 201.16 | 201.16 | 2.71 | 203.87 | 204.44 | 28 | 20 | 2 |
| Almanac 2 | 4 | Pass | 0.74 | 3.73 | 264.57 | 264.57 | 18.65 | 283.22 | 283.42 | 22 | 18 | 5 |
| Almanac 2 | 8 | Pass | 0.74 | 5.45 | 287.19 | 287.19 | 63.59 | 350.79 | 350.97 | 38 | 30 | 5 |

### Original and continuation results

The six new trials in the [completed continuation](/home/lain/reports/lain-flash-slots-20261225-finish/run/terminal.json) all delivered. Four slots won Aplenty and Almanac. Eight won Snailfish. The four-slot lead narrowed from 1.61× in the first pass to **1.06×** in the continuation. The first pass excluded the failed eight-slot Snailfish assignment from matched timing. The second pass included all three projects and reversed the order of the ceilings.

Times below include setup through independent grading on shared deliveries. The speedup is the geometric mean of the paired eight-slot time divided by the four-slot time. Requests include every graded attempt, including the first Snailfish failure.

| Pass | Four-slot deliveries | Eight-slot deliveries | Four-slot wins / matched | Four-slot seconds | Eight-slot seconds | Four-slot speedup | Requests at four / eight |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Original | 3/3 | 2/3 | 2/2 | 567.55 | 942.24 | 1.61× | 95 / 156 |
| Continuation | 3/3 | 3/3 | 2/3 | 1,311.49 | 1,337.10 | 1.06× | 96 / 152 |
| Combined | 6/6 | 5/6 | 4/5 | 1,879.04 | 2,279.33 | 1.25× | 191 / 308 |

On the three new pairs, eight slots reached the submitted versions' first public pass **26.13 s earlier in aggregate**. Handoff then took 89.11 s at eight slots versus 37.47 s at four. After grading, four slots finished 25.61 s sooner in total. The identity of the eventual submission was only known in hindsight. The changed mix of matched tasks, order, cooling and small sample preclude attributing the narrower gap to any one factor.

### What accounted for the difference

The [trial data](2026-12-25-flash-slots.csv) give the following breakdown on the **same five successes**. Each column sums seconds across the five trials. Only the first three rows add up to the total. The setup and policy measurements overlap other intervals.

| Matched interval or count | Four slots | Eight slots |
| --- | ---: | ---: |
| Start to first public pass of the submitted files | 1,791.25 | 1,805.71 |
| That pass to freeze | 86.59 | 472.26 |
| Freeze to end of grading and cleanup | 1.20 | 1.36 |
| Total through grading | 1,879.04 | 2,279.33 |
| Setup through first request | 19.00 | 18.24 |
| Lain policy time | 26.90 | 36.28 |
| Model requests issued / replies consumed | 160 / 145 | 270 / 235 |

Across the five shared deliveries, four slots took **1,877.84 s** and eight took **2,277.97 s** through freeze. The corresponding totals including grading were 1,879.04 s and 2,279.33 s. The geometric mean of paired time ratios was 1.2514 through freeze and 1.2517 through grading. Dividing the totals instead gives 1.21×.

The selected versions passed publicly after a combined 1,791.25 s at four slots and 1,805.71 s at eight. Handoff added 86.59 s and 472.26 s respectively. **385.67 s of the 400.13 s difference (96.4%) came after the winning bytes passed.** The first eight-slot Almanac handoff alone took 337.97 s. Aggregate policy time differed by 9.38 s on matched deliveries. These are measurements of overlapping intervals, not a causal model. Which bytes ultimately won is known only in retrospect. Accepting any public pass immediately could reduce reliability.

The second Snailfish pair went the other way. Eight slots delivered in 203.87 s versus 825.10 s at four. The winning construct worker was already in the starting pair. The extra workers cannot be credited with that gain from this observation. On second-pass Aplenty the early public pass at 156.58 s was followed by edits. The actual winning bytes passed at 758.66 s. Earlier green signals and final delivery times answer different questions.

| Across all six blocks | Four slots | Eight slots |
| --- | ---: | ---: |
| Correct deliveries | 6 | 5 |
| Median seconds among deliveries | 294.81 | 351.18 |
| Model requests issued / replies consumed | 191 / 173 | 308 / 266 |
| Feedback messages delivered | 167 / 167 | 260 / 260 |
| Backjumps | 40 | 51 |
| Shell commands | 156 | 253 |
| Distinct public checks launched | 232 | 292 |
| Consumed response usage, input and output tokens | 989,761 | 1,292,829 |
| Total policy seconds | 33.09 | 40.99 |
| Total setup seconds | 19.72 | 18.97 |

All 12 assignments reached their ceilings in both the dispatch journals and server samples. About two seconds separated provider samples. None captured a queue or a preemption. This leaves short waits and bandwidth contention unmeasured. Usage totals exclude unfinished responses. The paired trials used 499 requests. Including the interrupted 70 adds up to 569 requests. The failed environment startup generated none.

### Time from passing checks to submission

The winning workers received the public result. In all 12 assignments the next request after the winning files first passed explicitly asked the worker to reply with the single word `ready`. The [transport traces](/home/lain/reports/lain-flash-slots-20261225-finish/run/model-traces) retained that message in every subsequent request from those workers. This includes the submission that failed held-out Snailfish cases.

On the **five matched deliveries**, the difference from first pass of the winning files to `ready` was **385.50 s**. Only **0.17 s** of the difference came between `ready` and freeze. Each row below sums the winning workers' journal intervals or counts. The request intervals fall inside the first row.

| Winning worker on matched deliveries | Four slots | Eight slots |
| --- | ---: | ---: |
| Public pass to explicit `ready`, s | 83.52 | 469.01 |
| Of that time, request to response, s | 82.50 | 467.87 |
| Model requests in that interval | 11 | 16 |
| Shell commands in that interval | 6 | 11 |
| Changes to the submitted files | 0 | 0 |
| `ready` to selection, s | 2.22 | 2.41 |
| Selection to freeze, s | 0.86 | 0.84 |

For each trial, use the [audit's winning pass](/home/lain/reports/lain-flash-slots-20261225-finish/verified.json), then the winning role's `ready` for the frozen digest, the goal's `selection`, and the [freeze duration](2026-12-25-flash-slots.csv). Pair each intervening `model_response.request` with its `model_request.id`. The resulting client intervals include transport and scheduling. They cannot isolate GPU time or establish that a different slot count caused the delay.

The [first eight-slot Almanac winner](/home/lain/reports/lain-flash-slots-20261225-finish/run/1-almanac-slots8/events.jsonl) spent 336.47 of 337.25 s before `ready` on nine model requests. It ran additional checks without changing the submission. In both that trial and [the second eight-slot Almanac trial](/home/lain/reports/lain-flash-slots-20261225-finish/run/2-almanac-slots8/events.jsonl), the worker sent `ready` as a shell command. Both commands exited 127. Each worker received the error and submitted correctly on its next reply. That final correction took under seven seconds in either case. The much longer delay on the first trial preceded the shell error.

The measured time includes extra checking, which might catch defects on other tasks. Public success alone would have accepted the failed Snailfish submission. These observations support testing a clearer submission action while retaining independent checks.

### Sensitivity to the projects included

The five shared successes cover three projects. To see how much each project matters, remove both passes of that project and recompute the geometric mean of eight-slot time divided by four-slot time through grading. A ratio above one favors four slots. The last column sums eight-slot seconds minus four-slot seconds on the same matches.

| Project omitted | Shared successes left | Time ratio | Difference in seconds |
| --- | ---: | ---: | ---: |
| None | 5 | 1.252 | +400.29 |
| Aplenty | 3 | 0.839 | −269.32 |
| Almanac | 3 | 1.088 | +48.44 |
| Snailfish | 4 | 1.877 | +1,021.45 |

**Removing Aplenty reverses the timing result.** The one matched Snailfish pair strongly favors eight slots. Its other eight-slot attempt failed held-out grading and stays in the resolution denominator. These are sensitivity checks on the [same twelve trials](2026-12-25-flash-slots.csv). They give no estimate of the best ceiling for unseen projects.

December 25, 11:04 CET. Both read-only audits and the independent summary reproduced the three saved files. All 502 original trace files agreed across the archives. The original model and four-slot configuration served HTTP 200 on loopback with the temporary container stopped. The hosted HTML and JSON matched the private export. Each replay row agreed with its recorded grade, freeze time within 1 ms, admissions, requests, feedback and backjumps.

### Historical controls

Each speedup is the geometric mean of baseline time divided by time for that slot limit on shared clean deliveries. Wins are counted for the new limit. The earlier two-worker run used the same parallel public checks with a different server ceiling. The historical solo agents used their own orchestration protocols. The two passes cover only three unique projects.

| Baseline | Baseline delivered | Four-slot wins / matched | Four-slot speedup | Eight-slot wins / matched | Eight-slot speedup |
| --- | ---: | ---: | ---: | ---: | ---: |
| [Fixed pair](2026-12-25-flash-ddb.md#final-results) | 6/6 | 3/6 | 0.96× | 2/5 | 0.82× |
| Historical Heuristic | 4/6 | 4/4 | 4.41× | 3/3 | 5.59× |
| Historical Autolith | 4/6 | 3/4 | 1.21× | 2/4 | 1.08× |

Autolith had six correct frozen packages and four clean deliveries. On the four Heuristic matches, historical time totaled 8,983.63 s and four slots totaled 2,158.57 s. Eight slots shared fewer successes with Heuristic. Comparing its 5.59× with 4.41× would therefore mix task sets. On the six matches with the fixed pair, four slots took 2,621.69 s versus 2,301.40 s for the pair. A higher ceiling did not yield a dependable improvement.

#### Holding the baseline matches fixed

For each historical control, keep only the blocks that **all three methods** delivered. The two columns of speedups now use identical blocks within each row. As in the historical comparisons above, the clock runs from assignment start through freeze. It includes setup. The current runs' independent grading is reported separately in the [trial table](#trial-measurements).

| Baseline | Shared blocks | Baseline seconds | Four-slot seconds | Eight-slot seconds | Four-slot speedup | Eight-slot speedup |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Fixed pair | 5 | 1,772.11 | 1,877.84 | 2,277.97 | 1.02× | 0.82× |
| Historical Heuristic | 3 | 6,261.52 | 1,414.71 | 1,145.32 | 4.69× | 5.59× |
| Historical Autolith | 4 | 1,703.14 | 1,571.45 | 1,687.31 | 1.21× | 1.08× |

Both slot limits beat Heuristic on each shared delivery. Those three blocks were Almanac twice and Snailfish once. Neither Aplenty trial entered that comparison. Eight therefore leads on this subset, consistent with the [project sensitivity check](#sensitivity-to-the-projects-included). The fixed pair won on aggregate time even where four slots narrowly led on the geometric mean. These comparisons condition on delivery and cannot replace the six-block resolution counts.

### Completion evidence

The [terminal record](/home/lain/reports/lain-flash-slots-20261225-finish/run/terminal.json) includes all 12 results. The watchdog receipt `b655ce6b19ed46acbb04ce9b629dba7b` (receipt expired) and [launcher](/home/lain/reports/lain-flash-slots-20261225-finish/finished.json) agree on a clean exit. The [audit](/home/lain/reports/lain-flash-slots-20261225-finish/audit_slots.py) checked the original six copies, source and protocol pins, requests, sampling and deadlines, journal dependencies, refutations, feedback, frozen package digests and recorded grades. The [independent summary](/home/lain/reports/lain-flash-slots-20261225-finish/summarize.py) reconstructed the matched ratios from recorded times. [Per-trial evidence](/home/lain/reports/lain-flash-slots-20261225-finish/verified.json) and [totals](/home/lain/reports/lain-flash-slots-20261225-finish/summary.json) remain private. Graders were not rerun.

The first assignment began at 06:59:38 CET. The last grade finished at 08:57:12. The elapsed **1 h 57 min 34 s** includes the interruption, startup failure and service transitions between passes. The 12 graded assignments occupied **1 h 25 min 38 s**, including setup and independent grading. The successful continuation took 50 min 57 s including 6 min 48 s of cooling. Including the earlier failed startup brings total cooling to **7 min 12 s**. The interval from the first service transition through final restoration was 2 h 04 min 02 s. These campaign times are separate from the per-assignment deadline.

The [original service](/home/lain/reports/lain-flash-slots-20261225-finish/restored.json) was restored at 09:00:23 CET. An [independent check](/home/lain/reports/lain-flash-slots-20261225-finish/checked-health.json) verified the original image, model, loopback binding, four sequences and healthy endpoint, with the temporary service stopped. The [private replay](/home/lain/reports/lain-flash-slots-20261225-finish/view/final/index.html#slots) matches the 12 frozen durations, results, admissions and request counts. The [hosted browser test](/home/lain/reports/lain-flash-slots-20261225-finish/view/browser.log) checked all 12 grade labels, worker lanes, mobile width and navigation to the earlier Flash and SWE views.

A read-only check on December 25 at 09:21 CET ran the archive's audit and independent summary with output captured in memory. Both reproduced the saved JSON byte for byte. The six successful cooldowns took 408.29 s and the six new graded assignments took 2,648.58 s. Together they account for all but 0.15 s of the 3,057.02 s continuation. A fresh Firefox check verified all twelve grade labels and worker lane counts on the live private replay, including mobile layout and archive navigation.

December 25, 10:44 CET. The original partial audit, final audit and independent summary again matched the three saved files byte for byte. The original four-slot container served HTTP 200 on loopback with the pinned image and model. The temporary server was stopped. Both live Meshnet files matched the private export. All twelve results agreed on grades, elapsed time within 1 ms, admissions, requests, feedback and backjumps. Firefox verified the lanes, verdicts, mobile layout and archive navigation. This review used existing grades and traces throughout.

### Issued requests and consumed replies

The December 25, 10:14 CET read-only check matched the [finished archive](/home/lain/reports/lain-flash-slots-20261225-finish/run/terminal.json) against the original journals, trace files and [private replay](/home/lain/reports/lain-flash-slots-20261225-finish/view/final/index.html#slots). The live HTML and JSON matched that export byte for byte. All 12 rows matched on verdict, duration within 1 ms, admissions, feedback and calls. The original loopback service returned HTTP 200 with the recorded image, model and four sequences. The temporary container remained stopped.

| Trials | Requests | Response traces | I/O failure traces | Replies consumed |
| --- | ---: | ---: | ---: | ---: |
| Original six | 251 | 221 | 30 | 221 |
| New six | 248 | 219 | 29 | 218 |
| Graded total | 499 | 440 | 59 | 439 |
| Thermal stop, excluded | 70 | 63 | 0 | 63 |

The extra response came from the boundaries worker in [Almanac 2 at four slots](/home/lain/reports/lain-flash-slots-20261225-finish/run/2-almanac-slots4/events.jsonl). The winner signalled ready at 282.622 s. The response was recorded at 282.968 s, before selection at 283.059 s, and never entered the solver journal. Its 4,523 tokens bring usage across recorded replies to 2,287,113, compared with 2,282,590 consumed. The other 59 unconsumed requests ended with an I/O exception in the client traces. Neither that exception nor the seven open requests at the thermal stop establish how much work the server performed. These records cannot give a complete inference cost.

### Reconciliation of the three launches

December 25, 09:19 CET. The named `pass2` service failed before inference. The [corrected continuation](/home/lain/reports/lain-flash-slots-20261225-finish/run/provenance.json) records the failed launcher, its watchdog token and the corrected preflight. Only the corrected archive contains all twelve grades. Times below are CET. Restoration refers to the same original four-slot container in every row.

| Archive and watchdog receipt | Exit | Evidence | Original restored |
| --- | --- | --- | --- |
| Original · `3797e56e6b22402f92939a4ffec6c191` (receipt expired) | 75 at 07:49:01 | Six grades and an ungraded thermal interruption. No terminal file. | [07:52:14](/home/lain/reports/lain-flash-slots-20261225/restored.json) |
| pass2 · `7f1c44d81b554d64864ed7369617466b` (receipt expired) | 1 at 07:59:49 | [Interrupted terminal](/home/lain/reports/lain-flash-slots-20261225-pass2/run/terminal.json), six copied grades, zero new calls. | [08:02:59](/home/lain/reports/lain-flash-slots-20261225-pass2/restored.json) |
| finish · `b655ce6b19ed46acbb04ce9b629dba7b` (receipt expired) | 0 at 08:57:12 | [Complete terminal](/home/lain/reports/lain-flash-slots-20261225-finish/run/terminal.json), six copied grades and six new deliveries. | [09:00:23](/home/lain/reports/lain-flash-slots-20261225-finish/restored.json) |

The [pass2 audit](/home/lain/reports/lain-flash-slots-20261225-pass2/audit_slots.py) verified the six copied grades and then failed its requirement for twelve complete results. It labels the unfinished seventh journal “active” because it treats any terminal file as a completed run and uses the current clock for an ungraded row. The [launcher receipt](/home/lain/reports/lain-flash-slots-20261225-pass2/finished.json) and watchdog agree on exit 1. Its 24.043 s restart interval included 24.036 s of cooling. The [assignment journal](/home/lain/reports/lain-flash-slots-20261225-pass2/run/2-aplenty-slots8/events.jsonl) contains one opening event and no requests. Its elapsed time in the audit output is excluded.

The first six results, frozen records, packages, journals and **502 compressed trace files for 251 requests** match byte for byte across all three archives. The corrected continuation added 496 trace files for 248 new requests. The 70 requests from the thermal stop have distinct IDs and contribute no grade. The original partial audit, final audit and independent summary reproduced the saved evidence. The hosted HTML and JSON matched the private export byte for byte. All 12 replay rows agreed with the grades and freeze durations to within 1 ms.

The [interrupted journal audit](/home/lain/reports/lain-flash-slots-20261225/partial.json) accounts for 70 request and 63 response traces. Seven requests were outstanding at the stop. Its 62 feedback messages and 16 backjumps belong only to the interrupted attempt. A read-only check at 09:42 CET reproduced all three saved audit and summary files, confirmed the original four-slot service was healthy, and matched the live replay to the archived HTML, JSON and all twelve recorded verdicts, durations and request counts.

| Component of first assignment through last grade | Seconds |
| --- | ---: |
| Original six assignments including grading | 2,489.85 |
| New six assignments including grading | 2,648.58 |
| Ungraded thermal interruption through its watchdog receipt | 472.95 |
| Failed launcher cooling | 24.04 |
| Six cooling intervals in the successful continuation | 408.29 |
| Remaining transitions, startup and gaps | 1,010.17 |
| Total | **7,053.88** |

## Second pass started

December 25, 08:07 CET. The original container was confirmed healthy at 08:02:59 before the [new service window](/home/lain/reports/lain-flash-slots-20261225-finish/window.log). The corrected launcher runs under `lain-test-b655ce6b19ed46acbb04ce9b629dba7b.service`. The [fresh Aplenty trial](/home/lain/reports/lain-flash-slots-20261225-finish/run/2-aplenty-slots8/events.jsonl) opened at 08:06:42. Both first requests began 15.30 s into the assignment. The first four provider traces matched the pinned Flash model, temperature 1.0, thinking on, xhigh reasoning, 8,192-token request cap and original 7,200 s assignment deadline. Two generations overlapped in server samples. [Progress](/home/lain/reports/lain-flash-slots-20261225-finish/run/progress.json) and the redacted replay use the new archive.

## Continuation startup

December 25, 08:01 CET. The [first continuation launcher](/home/lain/reports/lain-flash-slots-20261225-pass2/launch.log) exited with code 1 before inference at 07:59:49. The user service path lacked the Clojure executable. The assignment journal contains just its opening record and there were no new requests or grades. The deployment automatically began restoring the original service. The [corrected environment](/home/lain/reports/lain-flash-slots-20261225-finish/preflight.log) explicitly includes the local Clojure and Java tools. It passed the controlled preflight under the watchdog in 24.93 s with no provider calls. The [fresh archive](/home/lain/reports/lain-flash-slots-20261225-finish/run/provenance.json) carries forward only graded records from the original pass.

## Authorized continuation

December 25, 07:58 CET. The user requested completion of the six ungraded trials after the interruption. The [continuation](/home/lain/reports/lain-flash-slots-20261225-pass2/run/provenance.json) is queued for the same eight-sequence deployment under the original watchdog limits. The machine had cooled to 49.8°C and the watchdog admitted work again. The earlier [interruption](#interrupted-comparison) remains in the record. The original, ungraded Aplenty trial is excluded from paired success times and retained for resource accounting.

The [driver](/home/lain/reports/lain-flash-slots-20261225-pass2/finish.py) verifies the exact original order, policy, adapter, role network, runtime, grader and baseline. The new archive starts with byte-identical copies of the six frozen packages, results and journals, plus their 251 request traces. The remaining six use fresh workspaces. The first of those trials includes the cost of reopening the interpreter. No suspended process or partial agent work is reused.

Before each new assignment the driver checks for about 30 seconds of watchdog samples at or below 65°C and an idle server. It charges this cooling time to campaign wall time separately from the 7,200 s assignment limit. The earlier pass did not have these pauses. The model, thinking, temperature, token cap, concurrency, prompts, checks and stopping rule are unchanged. The new allocation research is outside this snapshot.

## Interrupted comparison

December 25, 07:52 CET. The campaign stopped at **07:49:01 CET** after **49 min 23 s**. Six trials were graded, one stopped without a grade and five never opened. There was no retry. The [first pass](#first-pass) is the only complete set of pairs. **Four slots delivered 3/3 and eight delivered 2/3.** All five successful deliveries were within two hours. Four was **1.61× faster** on the two shared successes, by geometric mean of eight-slot time divided by four-slot time. The planned reversed-order replication is missing. This is exploratory evidence from three projects, with no established optimal width.

The [watchdog event](/home/lain/reports/lain-flash-slots-20261225/thermal.json) shows a thermal stop request for this exact unit. Zones 0 and 4 reached 90.9°C at a 90°C critical limit. The GPU measured 82°C and available memory was 19.1 GiB. The watchdog receipt `3797e56e6b22402f92939a4ffec6c191` (receipt expired) records SIGTERM and exit 75, matching the [wrapper](/home/lain/reports/lain-flash-slots-20261225/finished.json). No campaign terminal file was produced. [Restoration](/home/lain/reports/lain-flash-slots-20261225/restored.json) completed at 07:52:14 CET. An independent Docker and HTTP check confirmed the original container, image, model, four sequences, loopback binding and healthy endpoint. The eight-sequence container was stopped. Neither watchdog limits nor service defaults were changed in response.

### Verification and costs

The [audit](/home/lain/reports/lain-flash-slots-20261225/audit_slots.py) reconciled the pinned tasks and controls, all seven journals, model requests and consumed responses, feedback, scheduling decisions, proof tickets, frozen package digests and recorded grades. [Partial results](/home/lain/reports/lain-flash-slots-20261225/partial.json) preserve the interruption separately. The [private replay](/home/lain/reports/lain-flash-slots-20261225/view/final/index.html#slots) and Meshnet view distinguish interruption from a failed grade and unstarted work. The observer derives the final stop from the wrapper receipt. The replay shows outstanding requests at that point. It does not infer a candidate or an independent grade. A Firefox check against the hosted view verified the stop, backward replay, mobile width and navigation to the earlier Flash and SWE views.

Times are seconds from assignment start. First request includes interpreter and goal setup. Policy is aggregate time spent on Lain decisions, including cached lookups, within wall time. Public is the first public pass by any worker. Winner is when the selected bytes first passed. Handoff runs from that pass through freeze. Graded adds independent grading and cleanup to freeze. These intervals overlap and should not be added.

| Project and slots | First request | Policy | Public | Winner | Handoff | Freeze | Graded |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Aplenty 4 | 16.02 | 7.53 | 126.97 | 249.77 | 11.07 | 260.83 | 260.99 |
| Aplenty 8 | 0.72 | 7.77 | 306.00 | 306.00 | 45.18 | 351.18 | 351.37 |
| Snailfish 4 | 0.72 | 6.19 | 196.98 | 740.14 | 3.72 | 743.85 | 744.45 |
| Snailfish 8 | 0.74 | 4.71 | 224.39 | 224.39 | 10.67 | 235.06 | 235.60 |
| Almanac 4 | 0.72 | 5.00 | 194.06 | 268.33 | 38.06 | 306.39 | 306.56 |
| Almanac 8 | 0.74 | 8.13 | 202.80 | 252.70 | 337.97 | 590.66 | 590.86 |

Four slots issued 95 requests, consumed 86 responses, delivered 83 feedback packets and made 24 backjumps. Eight issued 156 requests, consumed 135 responses, delivered 132 feedback packets and made 32 backjumps. Both used all their slots. Server samples showed no queued requests or preemptions. This sampling does not exclude short waits or slower decoding under load. The [Almanac winner](/home/lain/reports/lain-flash-slots-20261225/run/1-almanac-slots8/events.jsonl) made eight more shell observations with unchanged candidate bytes before handing off. This one delay exceeded the entire difference between the two Almanac times. A policy that freezes immediately on a public pass would change the protocol and risks the kind of incorrect delivery seen on Snailfish.

The second eight-slot Aplenty trial ran 472.95 s through the watchdog receipt. It opened all eight workers, issued 70 requests, consumed 63 responses, delivered all 62 feedback packets and made 16 backjumps. A candidate passed public checks at 187.22 s. Seven requests remained open at interruption. There was no frozen package. It contributes no time ratio or grade.

### Matched historical controls

The [earlier fixed pair](2026-12-25-flash-ddb.md#final-results) delivered 3/3 on the same first-pass blocks. Four slots won only Aplenty and had a 1.05× geometric speedup over the pair. Eight slots won Aplenty and lost Almanac, for a 0.79× speedup on the two shared deliveries. The fixed pair had a different server ceiling.

Historical Heuristic delivered Snailfish and Almanac. Four slots won both, with a 4.07× geometric speedup. Eight slots shared only Almanac with Heuristic and won by 2.35×. Autolith delivered only Aplenty. Four slots won by 1.19× and eight lost with a ratio of 0.88×. These historical comparisons are descriptive. Neither a single match nor the partial campaign answers the general allocation question. All trials used a predefined Lain expansion rule and parallel public checks. No model authored allocation logic, voluntarily released workers or reassigned budgets here.

## First pass

December 25, 07:46 CET. The [journal and trace audit](/home/lain/reports/lain-flash-slots-20261225/audit_slots.py) reconciled the first six frozen results with their public and independent checks. Each trial reached its assigned ceiling in the server samples. All 215 feedback messages reached the next request. The second pass is in progress.

| Project | Four slots, seconds | Eight slots, seconds | Model requests, four / eight |
| --- | ---: | ---: | ---: |
| Aplenty | 260.83 | 351.18 | 40 / 55 |
| Snailfish | 743.85 | 235.06, failed held-out checks | 31 / 38 |
| Almanac | 306.39 | 590.66 | 24 / 63 |

These are full times through freeze. Four slots delivered 3/3 and eight slots delivered 2/3. Only Aplenty and Almanac qualify for matched delivery times. The [eight-slot Snailfish candidate](/home/lain/reports/lain-flash-slots-20261225/run/1-snailfish-slots8/result.json) passed all 12 public cases. It passed only 17/36 held-out addition cases and 4/36 integration cases, with 36/36 in both syntax and magnitude. The public verifier cannot establish held-out correctness. This checkpoint does not identify a causal effect of the slot limit.

## Live capacity check

December 25, 07:06 CET. On [Aplenty pass 1 with eight available slots](/home/lain/reports/lain-flash-slots-20261225/run/1-aplenty-slots8/events.jsonl), Lain admitted pairs at 0.7, 45.4, 90.4 and 135.4 s. The first server sample showing eight simultaneous generations came at 136.4 s. At 156 s there were nine samples with eight generations, zero observed queueing and zero preemptions. All 30 feedback packets had reached subsequent requests. The private website showed eight admitted workers. This establishes that both ceilings were reached during real inference. It gives no speed comparison until the attempts are graded.

## First live delivery

December 25, 07:04 CET. [Aplenty pass 1 with four available slots](/home/lain/reports/lain-flash-slots-20261225/run/1-aplenty-slots4/result.json) delivered in 260.83 s including 16.02 s through the first model request. The winning integrate worker passed all 16 public and 148 held-out cases. An earlier version passed publicly at 126.97 s. The actual winning files passed at 249.77 s. The trial issued 40 requests, consumed 37 replies and recorded ten backjumps. All 36 feedback packets reached the next request. The provider reported a peak of four simultaneous generations and zero queued requests over 128 samples. The [read-only audit](/home/lain/reports/lain-flash-slots-20261225/audit_slots.py) checks these journals against traces and frozen grade records.

The earlier two-worker run took 436.44 s with 25 requests. This is one historical comparison with more calls and a changed server limit. Keep the four-versus-eight comparison open until the paired evidence is available.

## Launch checkpoint

December 25, 06:59:38 CET. The [paired campaign](/home/lain/reports/lain-flash-slots-20261225/run/plan.json) started under `lain-test-3797e56e6b22402f92939a4ffec6c191.service`. The [first journal](/home/lain/reports/lain-flash-slots-20261225/run/1-aplenty-slots4/events.jsonl) opened construct and integrate at 16.02 and 16.03 s. The first timer admitted examples and boundaries at 45.5 s. [Provider samples](/home/lain/reports/lain-flash-slots-20261225/metrics.jsonl) confirmed four requests running simultaneously. At this checkpoint the eight-slot arm had only controlled dispatch evidence.

The six assignments are two passes over Aplenty, Snailfish and Almanac from The-Wired. Each block runs once at each ceiling. Pass one starts with four on Aplenty, eight on Snailfish and four on Almanac. Pass two reverses those orders. The 12 trials run serially with fresh workspaces. This is the programming project suite. The earlier three-issue [SWE-bench study](2026-12-25-swe-observatory.md#final-results-for-graph-mo4de0nm) is separate.

## What varies

Both conditions use the same [Lain allocation policy](../experiments/world-search/observatory/flash/slots.lain), [parallel public checks](../experiments/world-search/observatory/flash/policy.lain) and [host effects](../experiments/world-search/observatory/flash/pilot_projects.py). The sole experimental input is available model slots. Each admitted worker attempts a complete solution. Earlier workers keep their files and keep running when new ones enter.

The scheduler starts with two workers. Each newly refuted candidate or length stop advances demand by two. Timers at 45, 90 and 135 seconds from assignment start also request four, six and eight respectively. The higher demand applies, bounded by the arm. A current public pass suppresses new workers. Withdrawing that pass by changing the candidate reopens allocation. Each role starts at most once. The first ready worker with all four public groups passing closes the proof and cancels outstanding requests. This experiment measures expansion and final cancellation. It does not replace existing workers during a solve.

In the style of [SICP §1.3](https://github.com/sarabander/sicp), a width network supplies the varying decision to a common scheduler. A width maps the current board to a count and a wake time. `portfolio:expand` turns an ordered role list and any such network into a policy from board to new workers and the next alarm. [Team configuration](../experiments/world-search/observatory/teams.lain) clamps the ceiling and [schedule:fill](../experiments/world-search/observatory/scheduling.lain) preserves preference order. The [bridge](../experiments/world-search/observatory/swe/bridge.clj) applies the project limit only in the project process. The ordinary SWE limit is unchanged.

## Measurement and controls

The primary comparison uses full setup through public freeze on matched clean deliveries. Keep all assigned blocks in the outcome counts. A clean delivery needs the ready word, public and held-out success and a wall time of at most 7,200 s. Report frozen correctness, independent grading latency, assignment starts, time to first public success, model and shell calls, feedback, backjumps, peak outstanding requests, observed simultaneous generations and queueing. Model activity samples are server-wide, about two seconds apart. A worker count alone does not establish inference concurrency. Compare to the [earlier fixed pair](2026-12-25-flash-ddb.md#final-results) and the historical solo agents descriptively. The earlier fixed pair used a different server ceiling. Extra workers also change the set of implementation approaches. Six blocks cover three unique projects.

The [source snapshot](/home/lain/reports/lain-flash-slots-20261225/source.sha256) starts at Heuristic `9f7c171` with local slot changes. Runtime `9f8516b` and The-Wired `a0ee540` were clean. The pinned project files, original prompts, checks and baseline are hashed. Both arms share the same serially reused interpreter, concurrent model transport and four shell or check threads. Flash `qwen3.8-flash-next` uses the pinned NVFP4 hybrid snapshot, temperature 1.0, xhigh thinking, the prior 8,192-token request cap and the same two-hour assignment deadline including setup and repairs. Each worker uses the remaining assignment time. First transport records matched these settings. The watchdog limits the runner to four CPUs and 4,096 MiB. The separately managed model service has its own 90 GiB container limit.

The [controlled preflight](/home/lain/reports/lain-flash-slots-20261225/preflight.log) used zero model calls. It verified cap enforcement, no duplicate launches, suppression on a public pass, reopening after a change, recovery, timeout decisions and closure. An earlier local check caught a missing stub package binding during expansion. The pinned snapshot passed after the binding was restored.

## Observation and restoration

The private Meshnet Observatory uses `#slots` for this study, `#flash` for the previous pair and `#goal` for SWE. The [observer](../experiments/world-search/observatory/flash/observe.py) publishes only selected fields. The [viewer](../experiments/world-search/observatory/flash/view.html) reconstructs worker admissions, checks, backjumps and outstanding calls. A Firefox check covered four and eight scripted lanes, replay, mobile width and both earlier views. Firefox also confirmed four live workers. The [progress file](/home/lain/reports/lain-flash-slots-20261225/run/progress.json) tracks completed trials.

The approved maintenance window preserved the original idle container. The [temporary service](/home/lain/reports/lain-flash-slots-20261225/deployment.json) uses its image, weights, memory limits, token budget, loopback port and template. The maximum simultaneous sequences changed from four to eight. [Window logs](/home/lain/reports/lain-flash-slots-20261225/window.log) record the switch and subsequent restoration. Verify the restoration receipt and health separately from benchmark completion. The [completion monitor](/home/lain/reports/lain-flash-slots-20261225/notify.log) resolved Node and Codex in its own service environment and registered the thread wake.
