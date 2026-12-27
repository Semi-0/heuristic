# Does the planner change the next worker action?

December 27, 12:16 CET. **The live planner missed its deadline. No replacement ran.** The original direct plan left one sibling tool pending. One local Flash consultation proposed Late, but its reply retired 33.799 s after withdrawal. The run closed unverified. A new [optional Lain window](#a-separate-clock-for-starting-backup-work) then verified the same repair with the saved response in both scripted arrival orders.

[Live and scripted review graphs](/home/lain/reports/lain-deepswe-20261225/feedback-effects-20261227/replay.html) · [Window replays](/home/lain/reports/lain-deepswe-20261225/feedback-effects-20261227/window.html) · [Terminal](/home/lain/reports/lain-deepswe-20261225/feedback-effects-20261227/live/terminal.json) · [Audit](/home/lain/reports/lain-deepswe-20261225/feedback-effects-20261227/live-audit.json) · [Watchdog](/home/lain/reports/lain-deepswe-20261225/feedback-effects-20261227/live-watchdog.json) · [Balance](/home/lain/reports/lain-deepswe-20261225/feedback-effects-20261227/live/recovery/balance.json) · [Evidence pins](/home/lain/reports/lain-deepswe-20261225/feedback-effects-20261227/sources.sha256)

## The live review

| Event | Seconds from session start |
| --- | ---: |
| Left started independent test collection | 21.081 |
| Right failed the public check | 25.243 |
| DDB refuted the candidate | 26.037 |
| Planner received the rejection | 28.824 |
| Scheduled review deadline | 326.190 |
| Review withdrawn | 327.811 |
| Flash reply retired | 361.611 |
| Later timer received a scripted yield | 665.980 |
| Simulated Left receipt became available | 743.191 |
| Session ended without a patch | 760.061 |
| Account closed | 760.090 |

The private [auditor](../experiments/world-search/observatory/deepswe/audit_pending_feedback.py) matched the planner's actual prompt with the rejection, Left's 5,109 ms tool clock and the event journal. Private test output stayed with Left. There was no voluntary signal. Right left after its failed check. The planner received feedback 2.787 s after the backjump, but the provider took 332.658 s. Flash returned a complete proposal for Late. The retired response could not issue work. The original scope had no ready worker. The second invitation was a fixture yield. Left eventually left without a patch.

Six of nine possible grants included one real call. It used 2,951 input tokens and 10,403 output tokens, including 10,374 reasoning tokens. The invocation stopped normally. Ten allocation decisions took 32.648 s in total, already included in wall time. The 722.11 s simulated wait overlaps review. No other real call or retry occurred. All four slots were idle at the end. [Browser checks](/home/lain/reports/lain-deepswe-20261225/feedback-effects-20261227/browser-live.log) covered the live failure and scripted success. There is no benchmark grade.

Workspace base `55e2c88` plus the pinned files, embedded runtime `9f8516b`. The 731 frozen SCC inputs matched after the check. The old accounts, hosted view and kernel were unchanged. The new profile was used only for offline work. To recheck the receipts, use the evaluation Python with `PYTHONPATH=.:..` from the Observatory's `deepswe` directory. Run `audit_pending_feedback.py ROOT/live --live` for the live archive, `audit_pending_feedback.py ROOT/dry` for the control and `audit_window_feedback.py ROOT/live ROOT/window-tests` for the recorded response. [ROOT](/home/lain/reports/lain-deepswe-20261225/feedback-effects-20261227) is private. These are read-only commands.

## Launch checkpoint

December 27, 12:04 CET checkpoint. One local Flash consultation started. The recorded request matches its context journal and includes a public refutation while another workspace has a private tool in progress. [Watchdog](/home/lain/reports/lain-deepswe-20261225/feedback-effects-20261227/live-watchdog.log).

The acceptance check requires a complete Flash revision, a scheduled order with a new worker, a context carrying both the accepted program and the earlier refutation, and a matching new command while the sibling ticket remains pending. Patch verification and release are separate checks. No change to the original SCC run, solver or account.

The [fixture](../experiments/world-search/observatory/deepswe/pending_feedback.py) reuses the negative-count repair, scripted workers and the recovery assembly. Left's local test receipt is deferred by 722.11 s, the recorded launch-to-result interval of SCC's first Late command rounded to hundredths. The delay models a window for review. It does not measure work saved. The original task, files and outputs are absent. No model command executes. The review may yield or propose arbitrary Lain.

The [scripted control](/home/lain/reports/lain-deepswe-20261225/feedback-effects-20261227/dry/terminal.json) selected Late, retired the pending tool and verified the expected patch in 37.554 s through close. Four slots, nine possible grants, 180 s outer bound and character-counted fixture replies. The live review alone uses local qwen3.8-flash-next, 131,072 context tokens, temperature 1, thinking on with xhigh effort, 12,288 output tokens, 300 s logical review window and a 7,200 s enclosing session limit. Both use a 4,096 MiB, three-CPU watchdog. The external model service is separate.

## Replaying both plans at the decision

A different source string can produce the same next action. Another complication is that a direct command constrains the initial team. [The Lain runner](../experiments/world-search/observatory/portfolio_runner.lain) restricts an ordinary continuation to willing workers. A revision can propose any available workspace, then open the full roster if accepted. Comparing only the old and new programs on an unrestricted board would miss the first change.

The [input audit](../experiments/world-search/observatory/deepswe/feedback_effects.py) captures the accepted orders through the first review. The [isolated evaluator](../experiments/world-search/observatory/deepswe/replay_feedback.clj) reconstructs the original continuation via the existing `next-author` path, including any resample or restart. It evaluates three offers at the revision's recorded time and remaining budget. First it restricts readiness to the original team. Then it uses the incumbent on the expanded roster. Finally it checks that the adopted source reproduces the recorded offer. These are isolated proposals with all other facts fixed. A hypothetical yield could arrive at a different time. Only the archived grant ledger shows what actually ran.

| Archived observation | Direct scope | Same policy with expanded roster | Adopted grant | Other work active at adoption |
| --- | --- | --- | --- | --- |
| [Flash checkpoints 2 to 5](2026-12-27-checkpoints.md) | None | Left, Tool, Late | Tool, Late, Late, Tool respectively | None |
| [Later Flash review of case 3](2026-12-27-plan-transfer.md) | None | Left, Tool, Late | Late | None |
| [Scripted elapsed-time review](2026-12-27-checkpoints.md) | None | Right, Tool, Late | Tool | Left model request |

The earlier five adopted live revisions changed allocation after the original worker left. The first checkpoint expired and has no adoption to compare. The archived [concurrent Flash reply](2026-12-27-concurrent-feedback.md) was retired. Evaluated at invitation time, its proposed worker was Late, already offered by the active plan. Both policies proposed Tool on a hypothetical subsequent Late refutation. Only the original policy also invited a reviewer. That second refutation did not occur in the live session. Equivalence of the worker order on two observations does not prove equivalence of the policies.

[Decision effects](/home/lain/reports/lain-deepswe-20261225/feedback-effects-20261227/effects.json) · [Offers](/home/lain/reports/lain-deepswe-20261225/feedback-effects-20261227/offers.json) · [Replay watchdog](/home/lain/reports/lain-deepswe-20261225/feedback-effects-20261227/full-watchdog.json). The [first extraction](/home/lain/reports/lain-deepswe-20261225/feedback-effects-20261227/replay.log) dropped the continuation flag from its private result, so the hypothetical second wake failed. Preserving that field allowed the full replay. No grant was issued by either extraction.

## A separate clock for starting backup work

[Open the two scripted replays](/home/lain/reports/lain-deepswe-20261225/feedback-effects-20261227/window.html) · [Audited timers, worker contexts and proof](/home/lain/reports/lain-deepswe-20261225/feedback-effects-20261227/window-audit.json) · [Watchdog](/home/lain/reports/lain-deepswe-20261225/feedback-effects-20261227/window-watchdog.json)

[The window profile](../experiments/world-search/observatory/portfolios/window.toml) adds an opt-in Lain successor builder to the ordinary OpenSession endpoint. As in SICP §2.2.4, the resulting compound can be used wherever a builder of the same type is accepted. [`plan:window`](../experiments/world-search/observatory/response_window.lain) takes a delay function, a temporary allocation policy and a successor builder. It returns a builder from events and the current board to a plan. The author chooses the work during the window, the later plan and any review. The host still owns receipt time, admission, cancellation and verification.

The opening plan decides what to do on a refutation. Where `plan:handoff` could take `(plan:always backups)` to switch immediately, the [example](../experiments/world-search/observatory/deepswe/window_feedback.lain) instead supplies the following builder.

```clojure
(define window (plan:window (plan:always 10000) (plan:dispatch (data:vector))
                (plan:always backups)))
(define plan (plan:consult-once failed 300000
  (plan:handoff failed window (plan:team (data:vector "right")))))
```

The supplied policy preserves active workers and issues no new worker during the example window. A positive delay starts when the trigger fires. The absolute deadline is captured once. The existing timer machinery preserves earlier wakes. The author supplies a plan for expiry. A successful replacement takes precedence and an outstanding reviewer continues to consume capacity until retirement. Ordinary direct starts keep the old behavior. This profile requires explicit selection and an authored plan.

The [offline driver](../experiments/world-search/observatory/deepswe/window_feedback.py) used the exact completed revision from the pending-tool study with two scripted delivery times. It checked the retired request ID and source digest. Both scripts authorized Tool then Late as their fallback before seeing the review. The reviewer proposed only Late. The synthetic timing allows the same decision to reach either side of the window. No inference occurred during replay.

| Added reply delay | From failed check to next command | Candidate path | Policy time | First proof | Full close |
| --- | ---: | --- | ---: | ---: | ---: |
| 0 s | 6.144 s | Right → Late | 8.287 s | 35.323 s | 35.420 s |
| 24 s | 14.685 s | Right → Tool → Late | 12.250 s | 49.005 s | 53.597 s |

The immediate reply replaced the backup order at 31.842 s, before the 37.881 s deadline. It avoided a failed check of Tool. In the delayed case, the timer fired 66 ms past the 37.707 s deadline. Tool started at 41.479 s. After its refutation Late began at 46.933 s. Verification preceded retirement of the scripted reviewer. The [auditor](../experiments/world-search/observatory/deepswe/audit_window_feedback.py) verified the saved source, grants, worker prompts, evidence, withdrawal, identical patches, backjumps and clean release. [Browser checks](/home/lain/reports/lain-deepswe-20261225/feedback-effects-20261227/browser-window.log) verified graph navigation at 1,344 and 390 pixels.

The 10 s value is an example, separate from the 300 s consultation limit. The wrapper and fixture order were written for this study. Flash authored the saved replacement. A live model has yet to select the window or respond to another worker under it. A speed comparison would need matched live successes and planning through release.
