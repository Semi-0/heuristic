# Reconsidering a plan while a tool is pending

The [next experiment](2026-12-26-focus.md) tests reassignment when every model slot is occupied. It also documents an offline launcher change after observing a JVM warning.

December 26, 2026, 06:45 CET. An agent can request a one-time check while a tool is running, even if no model call is open. The same Lain plan decides whether to wait, invite help or change strategy. **In a single scripted pair, inviting help cut time to proof by 7.811 seconds and added one model request.** An explicit decision to wait preserved the original command and used no additional model call.

[Open the private replay at the timer](/home/lain/reports/lain-deepswe-20261225/tool-clock/replay.html#event-16) · [Worker revision](/home/lain/reports/lain-deepswe-20261225/tool-clock/replace-1344.png) · [Phone view](/home/lain/reports/lain-deepswe-20261225/tool-clock/timer-390.png) · [Verification](/home/lain/reports/lain-deepswe-20261225/tool-clock/verified.txt)

## What the agent controls

The [planner brief](../experiments/world-search/observatory/deepswe/open_prompt.txt) asks for a verified solution within budget. A team declaration is enough. An author may choose a new strategy, define networks, request a check with [plan:after](../experiments/world-search/observatory/route.lain) or leave the plan unchanged. No specific team size, timer or self-improvement step is required. The [shared guide](../experiments/world-search/observatory/deepswe/open.lain) describes the same option to workers.

The earlier [inference experiment](2026-12-26-author-timer.md) delivered time through a model reply listener. That listener could disappear when the only model call returned a tool command. The [Lain runner](../experiments/world-search/observatory/portfolio_runner.lain) now creates a separate clock ticket on a timed order. The [scalar mailbox](../experiments/world-search/observatory/swe/bridge.clj) signals a timed decision and passes its grant count once, including zero. The [effect adapter](../experiments/world-search/observatory/effect_port.py) checks for ready tool output first. The [solve port](../experiments/world-search/observatory/solve_port.clj) also gives queued model completions priority over a timer. A timer wakes the current continuation without consuming any outstanding work. Busy workspaces remain ineligible. A later accepted order replaces the deadline. Untimed tool-only waits skip model polling.

The [projector](../experiments/world-search/observatory/deepswe/observe_pilot.py) links a wake to pending tool launches and model requests by local event number. In the [viewer](../experiments/world-search/observatory/deepswe/pilot_view.html), select **Pending tool** to see the launch, then follow **Tool result** or **Withdrawal**. Only the private scripted replay embeds the audited source.

## Measured tool cases

The [controls](../experiments/world-search/observatory/deepswe/tool_timer_control.py) use the ordinary OpenSession portfolio, an isolated evaluator and the [local Git fixture](../experiments/world-search/observatory/deepswe/agenda_control.py). A worker commits the product of two inputs. The checker verifies the value and the fixture reapplies the patch in a clean checkout. Each case had four model slots, a 24-call ceiling and a nominal allowance of 24 × 131,072 tokens. The context limit was 131,072 with 12,288 reserved for completion. The scripted transport counted characters. There was no live sampling or official task grading.

| Case in execution order | Timer | Calls | Orders | Order time | To proof | Full wall |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Wait for Left | Absent | 3 | 3 | 3.251 s | 31.730 s | 31.830 s |
| Invite Right | Fired | 4 | 4 | 3.784 s | 23.919 s | 24.022 s |
| Prompt output | Superseded | 3 | 3 | 3.419 s | 20.810 s | 20.911 s |
| Keep waiting | Fired | 3 | 4 | 3.969 s | 31.970 s | 32.070 s |
| Worker replaces timer | Replacement fired | 4 | 5 | 4.897 s | 26.421 s | 26.525 s |

Both clocks start before setup and include planning, scheduling, tools, checking and promotion. Proof ends at the recorded three-premise verification. Full wall includes final settlement, fixture validation and cleanup. Order time is included in both. All five exported the identical patch for 42.

The first two cases used the same route, commands and 12-second hold on delivery of Left's tool output. Only the second requested a 3.5-second check. Its first grant to Left came 0.382 seconds later. Left started its tool at 16.958 seconds. The clock fired at 19.538 with zero active inference leases. The timer is relative to the accepted order. Right received a grant at 20.399, passed the check at 22.494 and the runner withdrew Left's ticket at 22.913. Left's local result drained at 22.920 without entering evidence. Policy work increased by 0.532 seconds. Proof time fell 24.62% and full wall fell 7.808 seconds (24.53%).

Prompt output arrived before the timer, so the subsequent ordinary order superseded it. The keep-waiting plan issued no grants on the wake and received Left's result on its original ticket. Wall increased by 0.240 seconds relative to the untimed case. In the final case Left combined a tool with a revision. It replaced the original 30-second timer with a 3.5-second one and obtained zero immediate grants. The replacement alone fired at 21.798 and Right started at 22.687.

## Regression checks and limits

Four [inference cases](../experiments/world-search/observatory/deepswe/timer_control.py) covered delayed expansion, early completion, keeping the team and selective recovery. In recovery, Right failed at 20.807 seconds. DDB backjumped at 21.411 and pruned a duplicate at 24.645. Left's original request returned at 25.610 and its correction passed at 27.874. In expansion, proof occurred at 22.568 and full wall took 28.774 because the original model request still had to retire.

The [audit](../experiments/world-search/observatory/deepswe/audit_timer.py) checked scripts, tickets, leases, the timeline shown to each recipient and matching patches across nine completed cases. The [isolated replay](../experiments/world-search/observatory/deepswe/check_timer.clj) matched 38 decisions and 134 lease events across 34 calls, including a new worker proposal on a fresh evaluator. The independent [width check](../experiments/world-search/observatory/check_width.clj) passed five callbacks with 1, 3, 2, 1 and 1 active requests. Eight allocation tests passed 93 assertions. Sixty-five focused Python tests passed and 18 altered records were rejected. Firefox passed at widths 390 and 1,344 for the five private tool cases and a staged SCC feed. The hosted service was unchanged.

One [offline interpreter startup](/home/lain/reports/lain-deepswe-20261225/tool-clock/failed-start/model-expand.log) returned an unreadable JSON line. Cleanup then reported a missing opening seek. No task journal or grant existed. The raw line was unavailable, so the cause remains unknown. A separate scripted check completed. A [first replay](/home/lain/reports/lain-deepswe-20261225/tool-clock/unfinished-replay.log) verified seven cases before encountering a journal that was still closing. A subsequent [replay](/home/lain/reports/lain-deepswe-20261225/tool-clock/partial-replay.log) and [width check](/home/lain/reports/lain-deepswe-20261225/tool-clock/partial-width.log) exited with signal 15. The [two remaining decision histories](/home/lain/reports/lain-deepswe-20261225/tool-clock/remaining-replay.log) and [width check](/home/lain/reports/lain-deepswe-20261225/tool-clock/width.log) completed sequentially. Only completed checks count. The [first four scripts](/home/lain/reports/lain-deepswe-20261225/tool-clock/measured.py) are preserved and match the final fixture's responses.

The delay controls when a local result becomes visible. The Git operation itself is quick and cleanup can discard held output immediately. Real commands can take longer to stop. A synchronous check or policy evaluation can delay a wake. These single observations demonstrate optional scheduling behavior. Flash adoption, resolution rate and comparative speed on real tasks remain unmeasured here. SCC remains interrupted. No campaign was started.

Workspace base `55e2c88` with local edits and embedded runtime `9f8516b`. Zero kernel changes. [Sources](/home/lain/reports/lain-deepswe-20261225/tool-clock/sources.sha256) · [Original files](/home/lain/reports/lain-deepswe-20261225/tool-clock/before/original.sha256) · [Receipts](/home/lain/reports/lain-deepswe-20261225/tool-clock/receipts.sha256) · [Read-only audit](/home/lain/reports/lain-deepswe-20261225/tool-clock/check.sh) · [Results](/home/lain/reports/lain-deepswe-20261225/tool-clock/verified.txt).
