# Acting on a cut reply

[Five paired Flash diagnostics](/home/lain/reports/lain-deepswe-20261225/generation-feedback/flash/terminal.json) finished on December 26. Both policies verified all five repairs. The responsive policy was faster on two. Its average wall time was 8.923 s shorter, but the median paired result was 25.690 s slower. The largest win was a first-turn success with no change in allowance. These results establish that feedback can change a real grant. They give little evidence for a reliable speed improvement.

## Live results

[Watchdog](/home/lain/reports/lain-deepswe-20261225/generation-feedback/watchdog.json) `lain-test-cfcaa33d3bfd4851962b406b6653acb4.service` exited 0 without interruption or signals. [Service time](/home/lain/reports/lain-deepswe-20261225/generation-feedback/flash.log) was 20 min 46.232 s, from [18:15:26](/home/lain/reports/lain-deepswe-20261225/generation-feedback/flash.started) to 18:36:12 CET. Peak memory was 981.9 MiB with no swap. [Before](/home/lain/reports/lain-deepswe-20261225/generation-feedback/flash/before.json) and [after](/home/lain/reports/lain-deepswe-20261225/generation-feedback/flash/after.json) the provider was idle. Its count rose from 351 to 372 and a fresh health read at 18:36:25 confirmed 372. The [audit](/home/lain/reports/lain-deepswe-20261225/generation-feedback/audit.json) matched all 21 real worker calls to the private requests, responses, costs, closed owners and releases. Each pair produced identical patch bytes. All [639 hashes](/home/lain/reports/lain-deepswe-20261225/generation-feedback/final-hashes.log) matched after completion. The archive covers the listed files only. A separate copy for subsequent controls also needed `swe/controllers.json`.

Each cell gives seconds to first verified proof followed by full wall through settlement. The clock includes fresh interpreter setup, scripted planning, scheduling, context, inference, temporary workspaces, public checks and release. The service wall exceeds the sum of ten sessions by 0.195 s. A positive saving favors the responsive rule.

| Repair | Steady proof / wall | Responsive proof / wall | Wall saved | Flash calls, steady / responsive | Cutoffs, steady / responsive |
| --- | ---: | ---: | ---: | ---: | ---: |
| [Last decimal digit](/home/lain/reports/lain-deepswe-20261225/generation-feedback/flash/1) | 68.107 / 68.211 | 111.772 / 111.892 | −43.681 | 2 / 2 | 0 / 1 |
| [First word](/home/lain/reports/lain-deepswe-20261225/generation-feedback/flash/2) | 66.111 / 66.223 | 143.783 / 143.906 | −77.682 | 1 / 3 | 0 / 1 |
| [Distance to a multiple of ten](/home/lain/reports/lain-deepswe-20261225/generation-feedback/flash/3) | 134.477 / 134.592 | 160.159 / 160.282 | −25.690 | 2 / 2 | 1 / 1 |
| [Remove one leading slash](/home/lain/reports/lain-deepswe-20261225/generation-feedback/flash/4) | 186.972 / 187.082 | 102.581 / 102.694 | +84.388 | 3 / 2 | 2 / 1 |
| [Signed division](/home/lain/reports/lain-deepswe-20261225/generation-feedback/flash/5) | 189.096 / 189.218 | 81.830 / 81.937 | +107.281 | 3 / 1 | 2 / 0 |
| Mean seconds / total counts | 128.953 / 129.065 | 120.025 / 120.142 | +8.923 | 11 / 10 | 5 / 4 |

| Measured quantity | Steady | Responsive |
| --- | ---: | ---: |
| Model reservation to settlement, mean s | 100.561 | 92.728 |
| Other wall time, mean s | 28.504 | 27.414 |
| First provider request, mean s from meter open | 21.795 | 21.406 |
| Allocation, mean s | 6.206 | 5.698 |
| Context projection, mean s | 1.146 | 1.100 |
| Proof to release, mean s | 0.113 | 0.117 |
| Calls including scripted authors | 16 | 15 |
| Billed prompt plus completion tokens | 37,867 | 34,313 |
| Reasoning tokens | 17,080 | 15,639 |
| Model time spent on cut replies, total s | 301.500 | 239.553 |

The other wall time is the residual after measured model time. Startup, allocation, projection and release are partial views that overlap. They should not be added to that residual. Model time accounts for 7.833 s of the 8.923 s mean wall difference. The step before the first provider call includes more than plan evaluation.

Every cut used all 2,048 tokens on reasoning. All nine follow-up contexts received the previous diagnostic and all nine Lain decisions saw the measured counts. The responsive rule raised four grants. Those replies used 783, 475, 2,528 and 454 tokens respectively. Only the third exceeded the old cap. The second returned an invalid action, then verified with a new 2,048-token grant. The steady rule kept its cap on all five opportunities.

Both workers had an initial cutoff in pairs three and four. They split those wins. In pair five the responsive worker used 1,967 tokens in a single turn. Its advantage appeared before either rule could alter its initial grant. Excluding that pair reverses the mean to 15.666 s slower for responsive. This sensitivity check does not change the five-pair result. The arms had independent samples at temperature 1.0.

The steady worker combined command and submission four times and used one separate edit observation in a subsequent turn. The responsive worker combined all five. No public check failed and there were no DDB backjumps. Cutoff diagnostics are generation feedback, distinct from shell output or a refuted candidate. These small repairs used one real worker and a scripted planner. They say nothing conclusive about independent multi-agent exploration, autonomous plan authorship or performance against historical Heuristic. The [earlier interruption](2026-12-26-command-continuations.md) remains separate.

The [private comparison replay](/home/lain/reports/lain-deepswe-20261225/generation-feedback/comparison.html) passed [desktop and mobile checks](/home/lain/reports/lain-deepswe-20261225/generation-feedback/comparison-browser.log) for all 31 entries, including the ten new sessions. The [first pair](/home/lain/reports/lain-deepswe-20261225/generation-feedback/first-pair/replay.html) also remains available separately.

The [cutoff timestamps](/home/lain/reports/lain-deepswe-20261225/generation-feedback/latencies.json) locate the delay. The nine incomplete calls consumed 541.053 s, or 56.0% of measured model time. Median time holding a slot on a cut was 60.617 s. From provider settlement to the next provider request the median was 2.930 s, spanning 2.792–3.189 s. From the worker's cut reply to its next valid action the median was 52.124 s, spanning 17.314–104.072 s. The last measure includes later inference and any intervening invalid turn. Two successive cutoffs can point to the same next action, so these intervals overlap. [Calculation](/home/lain/reports/lain-deepswe-20261225/generation-feedback/latency.py) uses the meter clock for request gaps and the journal clock for actions.

## Late decisions in Lain

The [subsequent recovery control](2026-12-26-policy-recovery.md) switches to an alternate plan when this evaluation fails. It was implemented separately after the Flash comparison.

During the live diagnostic a separate low-priority process replayed earlier observations against a private copy of the archived source. It made no model requests. The two processes shared the host, so contention could affect elapsed times. The live code stayed unchanged.

A [trace of the dependencies](/home/lain/reports/lain-deepswe-20261225/conditional-feedback/path2.log) of the pending second reply reached a contradiction at a conditional with a true predicate and two callable branches. This localizes a problem in [that network](/home/lain/reports/lain-deepswe-20261225/conditional-feedback/path.clj). It does not establish a general kernel defect. [Variants](/home/lain/reports/lain-deepswe-20261225/conditional-feedback/matrix.log) using a separate predicate or binding inputs earlier still stayed pending.

The [isolated controls](/home/lain/reports/lain-deepswe-20261225/conditional-feedback/choices.clj) passed [16 policy evaluations](/home/lain/reports/lain-deepswe-20261225/conditional-feedback/choices.log) and rejected nine malformed observations. A policy can use `(plan:when full upper (plan:always 768))` with predicate and branch networks taking the receipt and board. Both the full and partial cases worked after a second cutoff, including a check for missing counts in older records. The eager `select` also worked for two available values. The separate peer kept its 600-token allowance. No kernel changes. These were replay checks outside the live sample.

## What Flash knew

The [interrupted comparison](2026-12-26-command-continuations.md) has one complete pair. In the slower session Flash saw two successive private diagnostics saying the reply was cut off and no command ran. It could see its remaining grants, elapsed time and the duration of its last model turn. Its [saved inputs](/home/lain/reports/lain-deepswe-20261225/command-continuations/flash/1/optional) omitted the fixed generation allowance. Each of those calls spent 2,048 of 2,048 completion tokens on reasoning. The existing message about shortening the final JSON gave no breakdown of where the allowance went.

The [meter](../experiments/world-search/observatory/meter.py) now distinguishes an observable fixed ceiling from an adjustable range. A fixed ceiling conveys no authority to alter a grant. The [effect boundary](../experiments/world-search/observatory/effect_port.py) checks the selected allowance against the counted context reserve. On an incomplete action the [dialogue](../experiments/world-search/observatory/dialogue.py) records bounded counts from usage in the worker's private journal. The corresponding public `cut-action` row can include `:cap`, `:completion` and `:reasoning`. Missing reasoning counts stay unknown. Neither the attempted command nor the reply text is public. The [isolated evaluator](../experiments/world-search/observatory/worker.clj) checks the row shape, bounds and event type before constructing Lain records.

## Composition

[plan:next-offer](../experiments/world-search/observatory/delegation.lain) takes a worker, a selection network, an offer transformer and a plan. The [continuation](../experiments/world-search/observatory/history.lain) remembers the newest matching row until that worker next has a credit in an offer. The transformer receives that row, the current board and the offer. An unchanged window alone cannot spend the same event twice. Selection is from the bounded public window. Already captured rows survive eviction. This is an offer, not a promise that a provider will accept the request.

The returned plan remains a plan, so other wrappers can add a deadline, brief, agenda or another role's allowance. This follows the closure property in SICP §2.2.4 and procedure arguments in §1.3. The [planner guide](../experiments/world-search/observatory/deepswe/delegated_prompt.txt) describes the optional `generation:after-cut` specialization. It changes no team membership. A plan chooses its reaction in Lain and may decline to change the ceiling. The host checks limits and accounts for actual usage. The policy data and continuation stay in Lain. No kernel changes.

## Checks and boundaries

- [Twelve policy evaluations](/home/lain/reports/lain-deepswe-20261225/generation-feedback/decisions.log) used [saved boards and synthetic variants](../experiments/world-search/observatory/deepswe/check_generation.clj). These include a second cutoff, partial reasoning, a peer with a separate 600-token budget, a worker unavailable at first, a repeated window and a later return after eviction. Nine malformed rows were rejected. There was no live inference in these checks.
- An [initial rule](/home/lain/reports/lain-deepswe-20261225/generation-feedback/initial.log) with a raw `if` depending on a late receipt remained pending on the second wake. [Smaller probes](/home/lain/reports/lain-deepswe-20261225/generation-feedback/choose.log) distinguished this from reading the row or checking a board field. The checked rule selects by key on a Lain record. The general conditional limitation is unresolved.
- The [scripted solver](../experiments/world-search/observatory/deepswe/generation_control.py) verified identical patches with 2,048 → 2,048 → 2,048 tokens in the fixed run and 2,048 → 4,096 → 2,048 in the adjustable run. [Full walls](/home/lain/reports/lain-deepswe-20261225/generation-feedback/control.log) were 26.547 and 27.924 s. An invalid truncated command never executed. The next grant received the diagnostic. A [second scripted check](/home/lain/reports/lain-deepswe-20261225/generation-feedback/preflight.log) used the exact comparison policies and a fresh repair. Both passed in 27.774 and 28.142 s. Model replies and counts were fixtures. These timings do not estimate Flash speed.
- [145 focused tests](/home/lain/reports/lain-deepswe-20261225/generation-feedback/after.log) passed, including [budget, privacy and trace checks](../experiments/world-search/observatory/deepswe/test_generation.py). The two preceding live audits still produce their archived results. The [private replay](/home/lain/reports/lain-deepswe-20261225/generation-feedback/feedback.html) includes both scripted controls and the previous live observations. [Desktop and mobile checks](/home/lain/reports/lain-deepswe-20261225/generation-feedback/browser.log) passed for 21 entries, including navigation from a cutoff to its diagnostic, grant and proof. This is a local file.

## Live protocol

Does a larger allowance on the next grant after a reasoning-only cutoff help a real worker reach a verified patch sooner, or solve more repairs, after all costs are included?

The [diagnostic](../experiments/world-search/observatory/deepswe/cut_feedback.py) has five fresh functions covering a decimal digit, the first word, distance to a multiple of ten, removing a leading slash and signed division. The two conditions alternate order across cases. Both have the same worker, three fixed commands, optional same-turn verification, context projection and deadline. Commands commit only predefined expressions to temporary repositories. Each session has a scripted opening planner and up to three real Flash worker replies. No injected cut in the live comparison. It is a test of a policy acting on real generation receipts. It does not measure whether Flash would author that policy.

Both programs start the worker at 2,048 tokens. The steady rule keeps this allowance. The responsive rule allows 4,096 on the next offer if the preceding cutoff spent its entire cap on reasoning. In the absence of another qualifying cutoff, later offers go back to 2,048. A cutoff on the last turn has no follow-up opportunity. Both launchers use a 256–4,096 adjustable range, 524,288 total tokens, four grants including the planner, four available slots and a two-hour outer limit per session. Local `qwen3.8-flash-next` uses a 131,072-token context, temperature 1.0, thinking on and xhigh reasoning. The explicit diagnostic limits differ from the 12,288-token default. Only one worker receives credit at a time in this diagnostic.

The [read-only audit](../experiments/world-search/observatory/deepswe/audit_cut_feedback.py) checks the actual grant, counted reserve, wire request, provider receipt, worker context, ledger, private history, command, digest, independent patch check and three-premise proof. Count every outcome. Compare full wall and first proof only on matched successes. Track actual opportunities to change the allowance, grants changed, calls, tokens, allocation and context time, model time, release, feedback and backjumps. Conditional outcomes depend on stochastic first replies. Five pairs cannot establish general reliability or a Heuristic speedup. No SCC or Autolith assignment.

[Source hashes](/home/lain/reports/lain-deepswe-20261225/generation-feedback/flash.sha256) for 639 files and [archive](/home/lain/reports/lain-deepswe-20261225/generation-feedback/flash.tar.gz) pin local changes on workspace base `55e2c88`. All hashes [matched at launch](/home/lain/reports/lain-deepswe-20261225/generation-feedback/launch-hashes.log). The embedded runtime remained clean at `9f8516b`. The process writes to its own private console file, independent of the launcher pipe.
