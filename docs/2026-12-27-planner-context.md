# What the planner can see when a candidate fails

[Follow-up with an open choice](2026-12-27-open-choice.md) separates Flash's choice of an initial strategy from controlled review timing during the first command.

**December 27, 15:15 CET. Flash selected the passing candidate but its reply arrived after cancellation.** A separate offline replay preserved the two-minute fallback while keeping the original planner eligible to respond for up to four minutes. That replay verified the patch. [Compare the live and replayed goal graphs](/home/lain/reports/lain-deepswe-20261225/review-overlap-20261227/replay.html). Only the first session used a live model call.

| Local evidence | Live review | Offline replay |
| --- | ---: | ---: |
| Flash calls | 1 | 0 |
| DDB rejection to planner context | 9.087 s | 10.768 s |
| Backup checkpoint after sample | 120 s | 120 s |
| Withdrawal deadline after sample | 120 s | 240 s |
| Review outcome | Retired | Revision accepted |
| Checks | Right and Tool failed | Right and Tool failed, Late passed |
| Grants | 9 | 6 |
| First verified patch | None | 225.954 s |
| Wall through release | 315.930 s | 226.177 s |

**Installed profile check passed.** The [seven offers](/home/lain/reports/lain-deepswe-20261225/review-overlap-20261227/installed.jsonl) match every archived decision from the inline program after the opening grant. The [watchdog receipt](/home/lain/reports/lain-deepswe-20261225/review-overlap-20261227/installed-watchdog.json) recorded exit zero with no signals and service runtime 94.973 s. The [offline task catalog](/home/lain/reports/lain-deepswe-20261225/review-overlap-20261227/overlap-catalog.json) preserved all ten frozen pairs and [20 client bindings](/home/lain/reports/lain-deepswe-20261225/review-overlap-20261227/overlap-bindings.json) at the benchmark configuration of 32,768 output tokens. None of those assignments ran. The live fixture used 12,288.

[Fresh staged profile](/home/lain/projects/lain-overlap-profile-20261227/experiments/world-search/observatory/portfolios/overlap.toml) · [Live evidence hashes](/home/lain/reports/lain-deepswe-20261225/planner-context-20261227/sources.sha256) · [Replay and profile hashes](/home/lain/reports/lain-deepswe-20261225/review-overlap-20261227/sources.sha256). The profile makes the option available to agents. Choosing and applying it independently with new replies remains unverified. Solver inputs for the existing DeepSWE pair and the hosted feed are unchanged.

## Library check

December 27, 15:14 CET. The [builder](../experiments/world-search/observatory/deepswe/stage_overlap.py) uses the existing module packer for the installed library, then loads the overlap constructor in a separate file. Both the author and reviewer receive a [short reference](../experiments/world-search/observatory/overlap.txt). The experimental profile is optional. Its 24,802 UTF-16 units fit the existing 32,768 limit. [Input generation](../experiments/world-search/observatory/deepswe/overlap_profile.py) removes the previously inline definition and leaves the agent's invocation and saved revision intact. The [query check](../experiments/world-search/observatory/deepswe/check_overlap_profile.clj) requires identical offers including task states, alarms, review times and eligibility for all seven accepted decisions after the initial grant. [Service log](/home/lain/reports/lain-deepswe-20261225/review-overlap-20261227/installed.log) for `lain-test-0b6d6b9113514807a58d75d348e35bb7.service`. No application grants or provider.

## Replay result

**Verified with the archived answer.** [Open both goal graphs](/home/lain/reports/lain-deepswe-20261225/review-overlap-20261227/replay.html) and switch assignments to compare the live retirement with the replay. [Audit](/home/lain/reports/lain-deepswe-20261225/review-overlap-20261227/report.json) · [Journal](/home/lain/reports/lain-deepswe-20261225/review-overlap-20261227/handoff/events.jsonl) · [Lease ledger](/home/lain/reports/lain-deepswe-20261225/review-overlap-20261227/handoff/leases.jsonl) · [Watchdog](/home/lain/reports/lain-deepswe-20261225/review-overlap-20261227/check-watchdog.json).

| Solve seconds | Replay event |
| ---: | --- |
| 48.011, 48.147 | First DDB backjump and next sampled board |
| 58.779 | Planner receives the rejection. The fixture starts the recorded delay |
| 168.214 | The 120 s alarm fires. The pending planner remains eligible until 288.147 s |
| 181.011 | Tool starts while the original review is pending |
| 183.279 | DDB rejects Tool's patch |
| 204.712, 205.115 | The original planner reply reaches the scheduler and the review requests a revision |
| 214.440, 214.562 | The revision grants Late a turn. Late receives the rejection and a bounded task |
| 224.265, 225.058 | Independent checks pass and the patch is promoted |
| 225.954, 226.177 | Proof and release |

The [audit code](../experiments/world-search/observatory/deepswe/audit_overlap.py) checks the source, paired request and reply, uncancelled lease, deadlines, exact revision, scoped evidence, independent patch reconstruction, proof and settlement. The replay used six grants and zero provider calls. Order intervals totalled 84.047 s and overlapped delivery. The release marker was scheduled 134.281 s after context. Actual receipt took 145.933 s. An order running from 183.499 to 204.023 s overlapped the expected delivery, which explains most of this gap. The planner still had 83.435 s left when the scheduler processed the answer.

The [paired browser checks](/home/lain/reports/lain-deepswe-20261225/review-overlap-20261227/two-runs.log) exercised both verdicts, a pending planner during standby, the recorded reply, the revised worker, graph parents and viewport widths of 390 and 1344 pixels. The initial paired check searched for the old undifferentiated review label. The corrected selector checks the single Flash review and four scripted reviews separately. The hosted benchmark page is unchanged.

The actual model chose the passing candidate while its lease was expiring. Its response was never applied live. The second trace replays those bytes under a supplied policy with a simulated delay. It provides no live success rate or matched speed comparison. The policy does not reopen a cancelled request and has no new kernel or solver requirement.

## Composing the two clocks

The closed type is a Lain plan with open and resume ports. An edit takes tasks and a board and returns tasks. A control sees the same inputs plus fresh events. The [overlap constructor](../experiments/world-search/observatory/overlap.lain) composes the existing [milestone plan](../experiments/world-search/observatory/milestones.lain) with [offer mapping](../experiments/world-search/observatory/route.lain). The higher-order pattern follows SICP §1.3 and SDF §2.1. A custom control still runs first. Only an idle standby may receive a new assignment. The enclosing plan can be used as the input of another plan combinator. The host still accounts for grants, pending requests and retirement.

The original declaration was

```clojure
(define plan (plan:milestones roster (step:backup spare control) 60000 120000
  "Review current evidence. Revise to choose a different team or yield."))
```

With the same tasks, signals and review question, the alternative is

```clojure
(define plan (plan:overlap roster control 60000 120000 120000
  "Review current evidence. Revise to choose a different team or yield." spare))
```

In this example the planner still has a two-minute checkpoint. While it is answering, the offer requests an earlier alarm if needed. The supervisor retains the planner until its own deadline, here another two minutes after that checkpoint. An existing earlier wake must win. A change to Right's deadline on backup, withdrawal of the live review at the checkpoint or a grant to an already stopped standby would contradict the intended behavior. The operating window assumes positive millisecond durations and enough remaining time for both phases. The supervisor caps the absolute deadline at remaining time and 15 minutes. The earlier alarm is derived from that capped deadline. A very short remaining budget can move the checkpoint forward or leave no positive delay.

The live [meter](/home/lain/reports/lain-deepswe-20261225/planner-context-20261227/live/briefed/meter.jsonl) and order intervals, measured from adjacent session starts, give approximately 115.068 s in inference only, 105.999 s in orders only, 19.212 s in both and 75.650 s outside both. The last part includes waiting for the later scripted reviews. The reservation ended 23.229 s after the deadline and 8.853 s after withdrawal. The original task deadline stayed at 206,284 ms across the standby assignment.

## Controlled replay checkpoint

December 27, 15:08 CET. [Service log](/home/lain/reports/lain-deepswe-20261225/review-overlap-20261227/check.log) for `lain-test-62f5bb08162b443eaabc5cfce3d84baf.service`, [completion wake](/home/lain/reports/lain-deepswe-20261225/review-overlap-20261227/wake.json). The [replay](../experiments/world-search/observatory/deepswe/check_overlap.py) supplies the exact recorded answer after a 134,281 ms delay from construction of the first review context. This is the provider reservation rounded up to a millisecond. The existing offline transport waits on a local marker and has no inference client. Startup, scheduling, admission, worker commands and verification still run. The same 4,096 MiB, three CPUs, four slots, nine grants and two-hour cap apply.

The [Lain option](../experiments/world-search/observatory/overlap.lain) sets a checkpoint at the originally scheduled 120 seconds and gives a pending planner another 120 seconds before withdrawal. The remaining solve budget and milestone deadlines still apply. The test requires the same failed opening and refutation, the same scheduled checkpoint, a standby grant without withdrawal, a timely live lease for the recorded answer, an accepted revision selecting Late, and independent verification of the committed patch. An offline success would establish recoverability for this particular answer. A fresh planner may choose differently or miss both deadlines.

The live [browser check](/home/lain/reports/lain-deepswe-20261225/planner-context-20261227/browser.log) covers the original unverified terminal, both widths, graph links and timeline. The first selector found five visually identical reviews. The [private exporter](../experiments/world-search/observatory/deepswe/planner_context_replay.py) now distinguishes the one live review from all scripted reviews. The source for arbitrary model-generated revisions stays in the private event journal.

## Result of the live review

**Unverified.** The [private goal graph](/home/lain/reports/lain-deepswe-20261225/planner-context-20261227/replay.html) and [audit](/home/lain/reports/lain-deepswe-20261225/planner-context-20261227/report.json) show the difference between selecting a candidate and actually dispatching it. Only the first consultation reached Flash. The four later consultations were scripted yields. The budget of nine total grants ran out. [Terminal](/home/lain/reports/lain-deepswe-20261225/planner-context-20261227/live/terminal.json) · [Watchdog](/home/lain/reports/lain-deepswe-20261225/planner-context-20261227/live-watchdog.json) · [Journal](/home/lain/reports/lain-deepswe-20261225/planner-context-20261227/live/briefed/events.jsonl) · [Provider balance](/home/lain/reports/lain-deepswe-20261225/planner-context-20261227/live/briefed/balance.json).

| Solve seconds | Recorded event |
| ---: | --- |
| 22.869 | Opening grant, including interpreter setup |
| 44.387, 45.068 | Right fails. DDB records the first backjump |
| 53.858, 54.155 | Original planner gets a review grant and the refutation |
| 54.174 | Flash reservation starts with 111 s left on the review clock |
| 165.225, 165.281 | Review deadline and observed alarm |
| 179.601 | Lain withdraws the planner and grants Tool. The timed decision cost 14.034 s |
| 182.312, 182.979 | The standby fails and DDB backjumps again |
| 188.454, 194.418 | Provider settles, then the scheduler retires the withdrawn reply |
| 315.909, 315.930 | Solver returns unverified and the account closes |

The provider's meter starts just before the solve. The response requested a revision to try Late alone. The fixed Late expression passes every example, but Late received no grant. No proposal was promoted. The first review request took 134.280 s of provider time. Of 4,367 completion tokens, 4,338 were reasoning tokens. The input used 1,445 tokens. Total order time was 125.211 s and overlaps inference. Service runtime was 316.157 s. [Provider state after release](/home/lain/reports/lain-deepswe-20261225/planner-context-20261227/live/after.json) showed zero busy calls, one additional completion, and the meter agreed with the single archived request. All four slots were idle with no held or unresolved usage.

The completion wake was queued and the unit ended normally. This records a failed solve. The harness must keep the distinction between an early alternative and a hard withdrawal. Letting a model act after cancellation would violate the lease protocol.

## Planner context and acceptance criteria

At 15:01 CET the completion trace and journal agreed on request `67b26125-91b1-4efd-8f6b-c5d473adf878`. The current policy, rejected candidate, regression examples and [Lain reference](../experiments/world-search/observatory/review_reference.txt) were in that request. The solve clock at sample was 45,225 ms. The planner had until 165,225 ms. The [recorded inputs check](/home/lain/reports/lain-deepswe-20261225/planner-context-20261227/inputs.log) also checked worker isolation and that projecting the same header twice produced no change.

The [previous live standby check](2026-12-27-supervised-flash.md) included a worker command tutorial in the shared task. Its planner also lacked the Lain constructors needed to revise the current assignment. The new fixture gives everyone the same goal, worker capabilities and examples. The [staged adapter](../experiments/world-search/observatory/deepswe/planner-context.patch) adds an optional manual only for a named reader on a consultation carrying a Lain question. It runs before token counting. A worker outside that audience receives the source identity and public board. The order and receipt keep the original plan. The [builder](../experiments/world-search/observatory/deepswe/stage_planner.py) reproduces the profile outside the frozen tree at workspace `55e2c88` with local changes and embedded cells `9f8516b`.

The [audit](../experiments/world-search/observatory/deepswe/audit_planner_context.py) matches the response and meter stream to the request ID, tracks withdrawal and compares a submitted revision to the accepted source. A revision must reach admission and influence worker dispatch to count as steering. The existing independent check reconstructs the fixed patch and checks which candidate was promoted. A single trial cannot establish frequency or the causal effect of the revised input.

## Start

December 27, 15:00 CET. [Service log](/home/lain/reports/lain-deepswe-20261225/planner-context-20261227/live.log) for `lain-test-c717964b249646a08402afa7fff4d555.service` and [queued wake](/home/lain/reports/lain-deepswe-20261225/planner-context-20261227/wake.json). [Launch hashes](/home/lain/reports/lain-deepswe-20261225/planner-context-20261227/launch.sha256). The local engine was idle with 523 completed requests before launch. The worker fixture permits one real planner consultation. The prior [recorded revision](2026-12-27-offer-session.md) exercised the scheduler with a known answer. This time the live planner decides. A late reply or a repair caused only by a timeout will not count as a successful intervention.

The local process has 4,096 MiB and three CPUs. The [fixture](../experiments/world-search/observatory/deepswe/consult_planner.py) uses four slots, nine total grants, a two-hour outer cap, a 120 s review and 131,072 context tokens. Flash uses temperature 1, thinking enabled, xhigh effort and 12,288 output tokens. The supplied plan pauses Right on failure. The [opening](../experiments/world-search/observatory/deepswe/check_milestones.py) can assign the idle Tool on a missed review. No worker command comes from the model. The same three fixed expressions and five regression examples are used. No new DeepSWE job or Autolith assignment.
