# Checking a queued submission before scheduling more work

[Five subsequent pairs with a live worker](2026-12-26-worker-choices.md) verified 5/5 with submission priority and 4/5 with the original order. The interval from receipt to check improved in four of four matched successes. The fixed-reply pair below remains a separate control.

One scripted pair finished on December 26 at 17:12 CET. Both sessions verified the same page-count repair. Prioritizing the submission removed one allocation decision and reduced the time from the worker reply to the check by **0.624 seconds**. There were zero model calls. This measurement cannot predict a live speedup.

## What prompted this change

During the [interrupted live comparison](2026-12-26-reactive-plans.md), Tool waited 16.027 s after its reply arrived. A scheduling decision that issued zero grants took 15.380 s, including 10.203 s of evaluator restore time. The [archived audit](/home/lain/reports/lain-deepswe-20261225/verification-priority/reaudit.json) reproduced the original results byte for byte. Neither Flash answer controlled the repair. Zero of five pairs completed. The [private replay](/home/lain/reports/lain-deepswe-20261225/reactive-plans/handoff.html) shows those original sessions. The comparison remains stopped.

## Fixed replies on the normal solve endpoint

| Measure | Default | Submission first |
| --- | ---: | ---: |
| Reply received | 24.668 s | 24.463 s |
| Reply to submit action | 1.043 s | 0.214 s |
| Reply to completed check | 1.408 s | 0.784 s |
| Intervening allocation | 0.660 s | None |
| All scheduling decisions | 6 | 5 |
| Time in those decisions | 5.147 s | 4.521 s |
| First verified goal | 27.549 s | 26.656 s |
| Wall through cleanup | 27.642 s | 26.756 s |
| Grants / backjumps | 5 / 1 | 5 / 1 |
| Settled effects / all effects | 27 / 27 | 26 / 26 |

[Default journal](/home/lain/reports/lain-deepswe-20261225/verification-priority/default/events.jsonl) · [Default timing](/home/lain/reports/lain-deepswe-20261225/verification-priority/default/timing.json) · [Default result](/home/lain/reports/lain-deepswe-20261225/verification-priority/default/result.json) · [Priority journal](/home/lain/reports/lain-deepswe-20261225/verification-priority/priority/events.jsonl) · [Priority timing](/home/lain/reports/lain-deepswe-20261225/verification-priority/priority/timing.json) · [Priority result](/home/lain/reports/lain-deepswe-20261225/verification-priority/priority/result.json)

The [fixture](../experiments/world-search/observatory/deepswe/priority_control.py) ran the delegated DDB endpoint on temporary Git repositories. The scripted architect offered two workers. Tool prepared a patch first. The transport held its reply until Right failed a check. DDB rejected that assignment alone and left Tool intact. In both sessions Lain deferred the repair decision to consume queued feedback. The original order of operations then scheduled nobody before reading the submission. Both accepted patches applied on an independent checkout and passed all fixture examples. The [reply scripts](/home/lain/reports/lain-deepswe-20261225/verification-priority/priority/replies.json) and [patch bytes](/home/lain/reports/lain-deepswe-20261225/verification-priority/priority/model.patch) matched across the pair. Both ledgers closed with three premises, nine unused credits out of fourteen and all four slots idle.

The priority session ran first. The control used an isolated copy with only the opt-in removed from the installed program. Both used the same updated runner. Wall includes startup, planning, Git work, checks and release. A single pair with controlled arrival order cannot separate startup variance from the 0.886 s difference in wall time. Neither session reproduced the long evaluator restore. No DeepSWE grade or comparison with Heuristic follows from this control.

## The Lain decision

[The runner](../experiments/world-search/observatory/portfolio_runner.lain) offers `dialogue:verify-first`, a network from ports to ports. The [open program](../experiments/world-search/observatory/deepswe/open.lain) applies it at composition time. Following the closure property in SICP §2.2.4, the resulting ports still compose with other policies. The continuation passed to `with-agent` uses the higher-order procedure pattern in §1.3. The host still supplies the existing effects.

Only a deferred follow-up or repair can take this path. When a worker submits, Lain checks the candidate immediately. A missing, duplicate or rejected candidate returns to scheduling with fresh evidence. Other actions restore the deferred decision with the sender excluded, then resume under the saved sender, instruction and receipt. An attached signal or invalid-action notice may therefore be visible one decision earlier. The policy does not preempt a running order or change architect, reviewer or withdrawal handling.

The [first version](/home/lain/reports/lain-deepswe-20261225/verification-priority/first.log) still ordered before checking. A [second version](/home/lain/reports/lain-deepswe-20261225/verification-priority/priority.log) failed to resume a command. Saving the action with the existing scoped owner and a prepared handler fixed that case. All [eleven receipt sequences](/home/lain/reports/lain-deepswe-20261225/verification-priority/owner.log) in the [cursor check](../experiments/world-search/observatory/deepswe/check_priority.clj) passed, including repeated deferral, timer, revision, retirement and duplicate rejection. The [direct opening regression](/home/lain/reports/lain-deepswe-20261225/verification-priority/direct-owner.log) and [125 focused tests](/home/lain/reports/lain-deepswe-20261225/verification-priority/focused.log) also passed. No full suite was run.

Workspace base `55e2c88` with local changes, unchanged runtime `9f8516b`. [Source hashes](/home/lain/reports/lain-deepswe-20261225/verification-priority/control.sha256). The [transport](../experiments/world-search/observatory/deepswe/agenda_transport.clj) used scripted replies and character counts. The [repair harness](../experiments/world-search/observatory/deepswe/question_control.py) used a 180 s deadline per session. No provider, generated command, campaign or live retry was involved.
