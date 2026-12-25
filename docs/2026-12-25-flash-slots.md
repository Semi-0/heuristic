# Four and eight available model slots in Flash DDB

## Interrupted comparison

December 25, 07:52 CET. The campaign stopped at **07:49:01 CET** after **49 min 23 s**. Six trials were graded, one stopped without a grade and five never opened. There was no retry. The [first pass](#first-pass) is the only complete set of pairs. **Four slots delivered 3/3 and eight delivered 2/3.** All five successful deliveries were within two hours. Four was **1.61× faster** on the two shared successes, by geometric mean of eight-slot time divided by four-slot time. The planned reversed-order replication is missing. This is exploratory evidence from three projects, with no established optimal width.

The [watchdog event](/home/lain/reports/lain-flash-slots-20261225/thermal.json) shows a thermal stop request for this exact unit. Zones 0 and 4 reached 90.9°C at a 90°C critical limit. The GPU measured 82°C and available memory was 19.1 GiB. The [watchdog receipt](/home/lain/.local/state/lain-watchdog/receipts/3797e56e6b22402f92939a4ffec6c191.json) records SIGTERM and exit 75, matching the [wrapper](/home/lain/reports/lain-flash-slots-20261225/finished.json). No campaign terminal file was produced. [Restoration](/home/lain/reports/lain-flash-slots-20261225/restored.json) completed at 07:52:14 CET. An independent Docker and HTTP check confirmed the original container, image, model, four sequences, loopback binding and healthy endpoint. The eight-sequence container was stopped. Neither watchdog limits nor service defaults were changed in response.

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
