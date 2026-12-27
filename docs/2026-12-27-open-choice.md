# Letting Flash choose the opening plan

[Follow-up with real Flash review and worker turns](2026-12-27-dispatch-history.md) tests delivery of the original request while the first result is still pending.

**Flash selected one of four slots.** A separate offline check reached the planner while that worker's first command was still outstanding. [Live opening graph](/home/lain/reports/lain-deepswe-20261225/open-choice-20261227/replay.html) · [Controlled review graph](/home/lain/reports/lain-deepswe-20261225/opening-watch-20261227/replay.html) · [Desktop and mobile checks](/home/lain/reports/lain-deepswe-20261225/opening-watch-20261227/browser.log) · [Live inputs and evidence](/home/lain/reports/lain-deepswe-20261225/open-choice-20261227/sources.sha256) · [Offline inputs and evidence](/home/lain/reports/lain-deepswe-20261225/opening-watch-20261227/sources.sha256). Both graphs are local and private. The [opening renderer](../experiments/world-search/observatory/deepswe/open_choice_replay.py) and [watch renderer](../experiments/world-search/observatory/deepswe/direct_watch_replay.py) check the event projection against the journal before rendering. These are local repair exercises. No DeepSWE score or comparison with Autolith is available from them.

## A planner can intervene during a silent first command

**The revised offline continuation passed.** [Audit](/home/lain/reports/lain-deepswe-20261225/opening-watch-20261227/report.json) · [Watchdog](/home/lain/reports/lain-deepswe-20261225/opening-watch-20261227/direct-watchdog.json) · [Terminal](/home/lain/reports/lain-deepswe-20261225/opening-watch-20261227/session/result.json) · [Journal](/home/lain/reports/lain-deepswe-20261225/opening-watch-20261227/session/events.jsonl) · [Two-hour query](/home/lain/reports/lain-deepswe-20261225/opening-watch-20261227/age.jsonl) · [Query receipt](/home/lain/reports/lain-deepswe-20261225/opening-watch-20261227/age-watchdog.json). Both revised checks exited zero. [Audit code](../experiments/world-search/observatory/deepswe/audit_direct_watch.py) matches the saved opening to the live trace, checks each lease, reconciles the command with its check and patch, reads the actual messages and verifies all four workspaces were released.

| Elapsed | Evidence |
| ---: | --- |
| 26.027 s | Late launches its only command |
| 26.035 s | The clock sees age 9 ms. Late owns the task, no role is eligible for another worker grant |
| 86.113 s | The timer fires with no worker signal, 60.087 s after launch |
| 91.969 s | Planner context shows the pending command and review question |
| 92.621 s | A scripted planner sends `hint-late` while the receipt is withheld |
| 98.799 s | The command receipt arrives after the signal has entered the plan |
| 104.291 s | Late gets its first grant, the result and the planner's request for partial evidence |
| 107.377, 107.612 s | Independent proof and release of the same patch as the live opening |

Five orders consumed 34.659 s in total. The new early order took 12.277 s and can delay observation of a short command. Its cost overlaps the artificial wait here. No speed comparison is justified. The real scheduler used the tighter session deadline of 299,999 ms throughout. With only the outer budget extended, the first two offers matched the expected 900,000 ms opening alarm and worker deadline of 926,026 ms. That is exactly 900,000 ms after the journaled launch in integer milliseconds. Neither check waited for a live 15-minute expiry. Deadlines govern further grants and withdrawal. A running shell command can still finish.

The revised build ran separately from the benchmark. The worker and the planner's follow-up were controlled. Only the earlier opening came from Flash. The test checks a pending receipt and delivery of a hint, with no evidence of what a live planner would decide or how it would affect resolution. The source proposal path retains its existing scheduling decision.

## Budget check

December 27, 15:28 CET. [Query log](/home/lain/reports/lain-deepswe-20261225/opening-watch-20261227/age.log) for `lain-test-138698e2866c4458925c6996a8f1b753.service`. [The isolated offer reader](../experiments/world-search/observatory/deepswe/check_overlap_profile.clj) evaluates the same two [input boards](/home/lain/reports/lain-deepswe-20261225/opening-watch-20261227/probe.json) using a two-hour session instead of five minutes. Expected opening alarm 900,000 ms and worker deadline 926,026 ms, 900,000 ms from the command launch. No workspaces or grants are executed in that query.

## Revised opening

The first [offline settings file](/home/lain/reports/lain-deepswe-20261225/opening-watch-20261227/session/settings.json) recorded the client defaults of 512 calls and 67,108,864 tokens. The [lease ledger](/home/lain/reports/lain-deepswe-20261225/opening-watch-20261227/session/leases.jsonl) opened with nine grants and four slots. The actual first board had 1,179,648 tokens available and the three scripted grants left six. The audit reports those effective limits separately. The [fixture writer](../experiments/world-search/observatory/deepswe/check_direct.py) now saves the local limits, checked by inspecting its output with the staged client. The archived settings and original launch files remain intact.

December 27, 15:27 CET. [Log](/home/lain/reports/lain-deepswe-20261225/opening-watch-20261227/direct.log) for `lain-test-7443b64860b84a068ac9ae16a2562cff.service` · [Input hashes](/home/lain/reports/lain-deepswe-20261225/opening-watch-20261227/launch.sha256) · [Wake](/home/lain/reports/lain-deepswe-20261225/opening-watch-20261227/wake.json). The revised combinator registers a single observation step with the existing opening before it decodes any names. It composes that step with the shell effect, and schedules on the last tool only. The shorter outer timeout can cap the 900 s worker deadline.

## First offline watch failed before dispatch

The [receipt](/home/lain/reports/lain-deepswe-20261225/watch-direct-20261227/direct-watchdog.json) recorded exit 1 without signals. The [journal](/home/lain/reports/lain-deepswe-20261225/watch-direct-20261227/session/events.jsonl) ends with the accepted direct choice. The [runtime error](/home/lain/reports/lain-deepswe-20261225/watch-direct-20261227/error.edn) is `Search feedback did not commit` on the next resume. The later broken pipe occurred on cleanup. There is no tool launch, timer evidence or terminal proof in this attempt. That implementation constructed a new unary continuation inside the per-destination callback.

## Direct command observation

December 27, 15:26 CET. [Watchdog log](/home/lain/reports/lain-deepswe-20261225/watch-direct-20261227/direct.log) for `lain-test-8f50d6f876454085848be102428fc076.service` · [Wake](/home/lain/reports/lain-deepswe-20261225/watch-direct-20261227/wake.json) · [Staged sources](/home/lain/reports/lain-deepswe-20261225/watch-direct-20261227/launch.sha256). The [earlier private replay](/home/lain/reports/lain-deepswe-20261225/open-choice-20261227/replay.html) passed [desktop and mobile checks](/home/lain/reports/lain-deepswe-20261225/open-choice-20261227/browser.log). The first tool receipt on that direct path preceded the first worker watch. The opening alarm still belonged to the planner.

The optional [watched build](../experiments/world-search/observatory/deepswe/stage_direct.py) composes [a continuation](../experiments/world-search/observatory/watch_direct.lain) after the last direct command ticket. A simultaneous source proposal already has an order of its own. The [clock](../experiments/world-search/observatory/launch_clock.lain) charges each active tool's age at that first observation. [This offline control](../experiments/world-search/observatory/deepswe/check_direct.py) reuses the saved opening. The command commits immediately but the fixture holds its receipt for the planner's hint, with a 120 s safety release. A pass requires the production timer to invite the planner while the result is still outstanding, delivery of the hint to the worker, one unextended 900 s deadline from launch, verification and full settlement. The worker submits the existing patch. No further command or provider call is needed. Same kernel, resources and limits as above, a 300 s outer control timeout and a scripted transport with character counts.

## Result

**Flash chose Late alone on the opening turn. The local patch passed on the first independent check.** The [watchdog receipt](/home/lain/reports/lain-deepswe-20261225/open-choice-20261227/live-watchdog.json) recorded exit zero with no signals or interruption. [Terminal](/home/lain/reports/lain-deepswe-20261225/open-choice-20261227/live/terminal.json) · [Decision audit](/home/lain/reports/lain-deepswe-20261225/open-choice-20261227/report.json) · [Journal](/home/lain/reports/lain-deepswe-20261225/open-choice-20261227/live/choice/events.jsonl) · [Provider balance](/home/lain/reports/lain-deepswe-20261225/open-choice-20261227/live/choice/balance.json).

The request named all three candidates and showed all five examples. Flash chose a direct start with the operation `coral`, which applies `min(100, max(0, x))`. The real response did not contain Lain code. The returned patch is the known passing byte sequence. No other hypothesis was dispatched. The worker's single scripted reply repeated the same operation before submitting. That second command changed no files and is counted in the wall time. It cannot be attributed to Flash.

| Elapsed | Evidence |
| ---: | --- |
| 22.890 s | Planner grant including startup, with 900 s opening alarm |
| 23.379 s | First context available |
| 23.404–55.107 s | Metered Flash reservation |
| 55.337, 56.257 s | Reply delivered and direct assignment accepted |
| 56.709, 56.737 s | First command starts and returns |
| 68.206, 68.769 s | Late is the only worker granted. Its context contains the earlier command result |
| 69.631, 69.647 s | The scripted worker repeats the operation |
| 70.279, 70.975 s | Independent check passes, then the patch is promoted |
| 71.713, 71.925, 71.945 s | Proof, solver release and account closure |

The second grant left three slots idle. The default monitor had a 60 s review interval and a deadline of 957,150 ms from the 57,150 ms sample. On this direct path work had already launched 0.441 s before the deadline clock began. A long first command could matter. There were no reviews, Lain revisions, backjumps or concurrent model calls.

A single Flash request used 3,299 input tokens and 1,058 completion tokens, including 1,043 reasoning tokens. Two orders took 17.173 s. The model reservation took 31.703 s. The intervals did not overlap. The remaining 23.069 s include startup, context construction, tools, verification, promotion and cleanup. All grants retired or settled. The completion counter increased by one to 525. The check is evidence of autonomous opening selection, with no estimate of real worker performance, policy choice frequency or DeepSWE resolution.

## Start

December 27, 15:18 CET. [Launch log](/home/lain/reports/lain-deepswe-20261225/open-choice-20261227/live.log) for `lain-test-e49613a00f754d219e7dba3b9c168c8d.service` · [Queued wake](/home/lain/reports/lain-deepswe-20261225/open-choice-20261227/wake.json) · [Input hashes](/home/lain/reports/lain-deepswe-20261225/open-choice-20261227/launch.sha256). The local engine was idle with 524 completed requests. The [fixture](../experiments/world-search/observatory/deepswe/choose_opening.py) gives Flash the first author turn and, if requested, one further planner turn. All other grants are controlled. Flash can propose Lain or start one or more of the named commands. Each candidate worker ensures the assigned expression is committed on its first grant and submits it. A repeated command is idempotent. No submitted text reaches a real shell.

The same three fixed expressions and five regression examples appear as in the [earlier review check](2026-12-27-planner-context.md). The task describes agent capabilities and budgets. It leaves out any suggested team or scheduling policy. No technique is required for a passing patch. Attribute the opening only to a traced live answer and its admitted decision. Inspect dispatch, command execution, feedback, actual review timing, proof and settlement separately. A direct start is valid but cannot establish authorship of a supervision strategy. A request for several workers does not establish concurrent inference.

The [staged client](/home/lain/projects/lain-open-choice-20261227/experiments/world-search/observatory/deepswe/choose_opening.py) uses the tested [overlap builder](../experiments/world-search/observatory/deepswe/stage_overlap.py), workspace `55e2c88` with local changes, and kernel `9f8516b`. The process has three CPUs and 4,096 MiB. The local fixture has a two-hour outer cap, four slots, nine grants, a 15-minute opening deadline, 131,072 context tokens and a 12,288 completion ceiling per model call. Temperature 1, thinking enabled, xhigh effort. No benchmark assignment, retry or change to the hosted service.
