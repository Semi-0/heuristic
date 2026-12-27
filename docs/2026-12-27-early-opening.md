# A smaller first planning decision

[Controlled follow-up](2026-12-27-interrupt.md) reuses the recorded opening and correction. A new optional interrupt enabled actual delivery to a replacement turn. The original Flash run remains unchanged.

[Final evidence checksums](/home/lain/reports/lain-deepswe-20261225/early-opening-20261227/sources.sha256) cover the analysis, reports, both exports and the watchdog receipts. Replay regeneration checked both files byte for byte with the staged runner. The [analysis script](/home/lain/reports/lain-deepswe-20261225/early-opening-20261227/metrics.py) checks selected evidence against actual requests. Its timing comparison uses the [prior live result](2026-12-27-live-pace.md).

**Local Flash repair verified.** [Switch between the two private goal graphs](/home/lain/reports/lain-deepswe-20261225/early-opening-20261227/replay.html) using the opening budget selector. Both runs committed the identical patch and passed the independent clean-checkout check. No planner or worker replies were supplied.

| Measured quantity | Prior live session | Smaller first grant |
| --- | ---: | ---: |
| Initial reasoning allowance | 20,480 | 4,096 |
| Planner proposals before first command | 2 | 1 |
| Model time for these proposals | 769.185 s | 135.021 s |
| Time to first command, including setup | 806.080 s | 163.361 s |
| Time to proof, including planning | 1,044.681 s | 360.739 s |
| Wall through settlement | 1,044.933 s | 377.328 s |
| Time outside provider intervals | 63.690 s | 44.305 s |
| Calls and total tokens | 5 / 50,054 | 4 / 25,024 |
| Planner reviews seeing the failed exit | 0 of 2 | 2 of 2 |
| Peak occupied slots | 2 | 2 |

The first command came 642.719 s sooner. Full wall dropped by 667.606 s, or 63.9%, in this one comparison. Both first commands failed. Flash chose one worker both times. The policies differ in first grant and dispatch feedback, and Flash can make different decisions across samples. These are local observations with a small fixed tool menu. No matched DeepSWE result, causal effect or reliability estimate follows.

## What reached the worker

The worker received its only context at 178.960 s. The first planner review received the failed exit at 234.612 s. Flash sent `hint-late` at 277.577 s. At 286.297 s Lain updated the brief to ask for partial evidence and the next check. The deadline remained 1,063.361 s. The second review received the status at 339.971 s. The worker was still generating its original reply, so the changed brief never appeared in a worker request. It independently issued `share+submit` with `coral` at 356.844 s. The command succeeded at 357.311 s and independent verification passed at 358.400 s. There was no strategy revision or backjump.

Withdrawal began at 359.164 s. All four workspaces were released by 359.555 s. Promotion followed at 359.579 s and proof at 360.739 s. The final review stream settled at 376.979 s. The solver retired the reply at 377.066 s without applying its duplicate hint. The tail after proof was 16.588 s. Overlapping provider time was 58.558 s. Six scheduling decisions consumed 51.406 s in total, partly overlapping other work. Adding that total to wall would double count time.

The [terminal](/home/lain/reports/lain-deepswe-20261225/early-opening-20261227/live/terminal.json), [audit](/home/lain/reports/lain-deepswe-20261225/early-opening-20261227/report.json), [comparison](/home/lain/reports/lain-deepswe-20261225/early-opening-20261227/comparison.json) and [watchdog receipt](/home/lain/reports/lain-deepswe-20261225/early-opening-20261227/live-watchdog.json) agree. Zero held tokens, outstanding calls or unresolved requests. Watchdog exit 0 at 18:04:23 CET, 377.547 s service runtime, 1.3 GiB peak memory and no swap use. The original Blazux service was idle at 552 completed requests. The [comparison renderer](../experiments/world-search/observatory/deepswe/compare_openings.py) retained both sessions, with 44 and 50 projected events. [Firefox](/home/lain/reports/lain-deepswe-20261225/early-opening-20261227/browser.log) checked both graphs at widths of 390 and 1,344 pixels. The hosted SCC view remains unchanged.

## First live review

The request at 234.612 s contained the dispatch (`turn-1`) and its private result (`turn-3`). The result identified Late, the original reference and exit 1. The worker's separate tool observation (`turn-2`) stayed out of this request. The 61.092 s between failure and planner context includes timer and scheduling latency. Status recording itself took about 16 ms. The two planner requests in the preceding live session had only the earlier dispatch.

## 18:01 CET checkpoint

Flash selected Late directly at 162.467 s. First launch came at 163.361 s. The earlier run took 806.080 s. The planner supplied natural language in the command field as well as a separate assignment. This fixture accepts a fixed operation name. The operation failed at 173.520 s. A private status was recorded for the planner at 173.536 s. At 178.960 s the worker request included the assignment and error. The first request in both runs identified `COMMAND` and optional notes but did not explicitly say that the harness executes the command before the worker gets a turn. This is a plausible source of confusion. No evidence yet that the planner read the new status or that the repair passed.

## First request

The [transport audit](/home/lain/reports/lain-deepswe-20261225/early-opening-20261227/opening.json) matched the grant, request ID, journal, context, shared completion trace and meter digest. The planner sampled its clock at 17.545 s, requested at 25.708 s and built context at 26.284 s. The first reservation held 4,064 input tokens and 6,144 completion tokens including 4,096 thinking. The sample-based alarm remains 900 s. No action or worker identity was supplied.

## 17:58:06 CET local Flash launch

One unscripted local check on the same fixed repair. Unit `lain-test-dc8ca6509c024304b91d3b95b6be7d5b.service`, three CPUs and 4,096 MiB. [Launch hashes](/home/lain/reports/lain-deepswe-20261225/early-opening-20261227/launch.sha256) cover the fresh staged tree `/home/lain/projects/lain-early-opening-20261227`, local check and [settings](/home/lain/reports/lain-deepswe-20261225/early-opening-20261227/inputs.json). The original Blazux instance was idle at 548 finished requests. [Wake](/home/lain/reports/lain-deepswe-20261225/early-opening-20261227/wake.json) queued after checking the running unit. No benchmark or automatic retry.

The [local launcher](/home/lain/reports/lain-deepswe-20261225/early-opening-20261227/live_pace.py) selects `early` with the previous OpenSession bridge. Nine model calls including planning, four slots, temperature 1, thinking enabled with xhigh effort, 131,072 context tokens, 32,768 output ceiling and 1,179,648 tokens across the two-hour session. Lain sets a 900 s opening deadline and 900 s per direct worker from launch. The planner retains its own choice of team and network. Check the first wire grant, time to first command against 806.080 s, messages delivered to the worker and planner, proof, wall time and settlement. A faster first command does not establish a faster repair. This is one local observation with fixed candidate operations, a changed planning forecast and the new private exit status. It cannot isolate causality or establish DeepSWE performance.

Workspace base `55e2c88` plus local work. Kernel `9f8516b3706a2eaa6b1f8816fc4395dc9ff4af16` unchanged.

## 17:57 CET offline result

[The check passed](/home/lain/reports/lain-deepswe-20261225/early-opening-20261227/verified.log) with identical first wire requests and [watchdog exit 0](/home/lain/reports/lain-deepswe-20261225/early-opening-20261227/coherent-watchdog.json) in 50.988 s. The paired meter accepted the exact initial request. Each row granted the planner alone and kept its remaining alarm.

| Decision | Alarm remaining | Completion ceiling | Reasoning within ceiling |
| --- | ---: | ---: | ---: |
| First, saved SCC board and local board | 900 s | 6,144 | 4,096 |
| Correction, recorded local time | 250.762 s | 6,144 | 4,096 |
| Correction, simulated early rejection | 750 s | 18,432 | 14,336 |
| Correction, simulated late rejection | 90 s | 1,536 | 1,024 |

The controller cannot recover elapsed time. The larger correction grant depends on a sufficiently early rejection. The synthetic rows test the Lain decisions only. Neither used model inference.

## 17:56 CET corrected clock

Unit `lain-test-1025c2011adf43b9a0a6c074a1acc27e.service` uses [the corrected fixture](/home/lain/reports/lain-deepswe-20261225/early-opening-20261227/coherent.json). Only the synthetic last model durations changed. Both fixtures are private. The [binding check](/home/lain/reports/lain-deepswe-20261225/early-opening-20261227/preflight.log) matched ten pairs and twenty mocked arms including the original goals and shared budgets.

## 17:56 CET fixture error

The first two recorded decisions and the SCC opening request passed. The shorter synthetic clock retained a 640,156 ms model duration from the original run after elapsed time had been reduced to 167,755 ms. Clock validation rejected it. The [first watchdog receipt](/home/lain/reports/lain-deepswe-20261225/early-opening-20261227/offline-watchdog.json) recorded exit 1. The next check changes both values together on the simulated boards and preserves the original measurements and clock validator.

## 17:55 CET checkpoint

Started an offline transport check under `lain-test-6f8fe2c8dab14e77bc30675da51211eb.service`. Use the archived SCC opening board with the current grant capabilities, the [recorded local opening and correction](2026-12-27-live-pace.md), and two residual time variants. Check that the first grant reaches the wire with 6,144 completion tokens including 4,096 for reasoning, the original 900 s alarm survives, and a rejected proposal can use the remaining window. No inference or benchmark. Evidence under `/home/lain/reports/lain-deepswe-20261225/early-opening-20261227`.

## Why shorten the first grant

The [earlier live run](2026-12-27-live-pace.md) spent 639.350 s on a rejected first proposal. Its accepted correction took 129.835 s with 4,095 reasoning tokens. An [earlier direct opening](2026-12-27-open-choice.md) used 1,043 reasoning tokens. Neither observation predicts the time required for a new problem.

The [Lain forecast wrapper](../experiments/world-search/observatory/generation_within.lain) maps a forecast to a forecast. Each takes the live history, board and offer and returns generation limits. [The opening policy](../experiments/world-search/observatory/early_opening.lain) selects 245 s of the forecast table for an initial decision. That is a budget estimate. The real deadline still comes from the original alarm. A validation rejection makes the remaining window available to the forecast. The [installer](../experiments/world-search/observatory/deepswe/stage_early.py) binds the existing table to this policy and keeps the [private dispatch status](2026-12-27-dispatch-outcome.md) for the sender. No worker count, strategy or required action is added.
