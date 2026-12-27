# How quickly can a worker act on planner feedback?

December 27, 11:52:54 CET. **Fast delivery is only the first step.** In the [live Flash session](2026-12-27-concurrent-feedback.md), DDB supplied the same public refutation to the worker in 1.512 s and to the planner in 2.091 s. The worker acted under an earlier plan. The planner's new reply came after proof and changed no action.

[Live graph](/home/lain/reports/lain-deepswe-20261225/concurrent-feedback-20261227/replay.html) · [Scripted decision graph](/home/lain/reports/lain-deepswe-20261225/review-choice-20261227/replay.html) · [Session audit](/home/lain/reports/lain-deepswe-20261225/review-choice-20261227/rechecked.json) · [Policy timings](/home/lain/reports/lain-deepswe-20261225/review-choice-20261227/reuse.json) · [Source and evidence hashes](/home/lain/reports/lain-deepswe-20261225/review-choice-20261227/sources.sha256)

## The feedback loop

The failed check, public refutation and first command are different events. In that live session the failed check occurred at 24.700 s. DDB removed one assumption at 25.370 s. The worker got context at 26.882 s and started the command at 104.148 s. **77.266 of the 79.449 seconds** from failed check to command passed after the worker had the evidence. The two calls overlapped for 75.691 s. Proof took 106.610 s, the planner reply was retired at 362.770 s and the account closed at 363.007 s. Review did not delay proof, but its provider reservation lasted 256.068 s after proof.

The missing demonstration is a worker observation that prompts a useful planner decision while there is still time to act on it. Track evidence availability, planner receipt, accepted revision, the affected worker's next action, verification and slot release separately. Link the revision to its evidence and to the changed action. A preauthorized fallback, a grant issued alongside a review and a discarded reply each answer different questions.

## What the optional decision does

The [Lain combinator](../experiments/world-search/observatory/review_choice.lain) lets an author choose whether to request additional review when handing work to another plan. The new plan first offers workers. The selector sees whether any worker, active call or pending tool has work and can consult the current board. An invitation is valid only on that turn and respects the existing capacity checks. The selected child program can be retained. No worker depends on a voluntary request for review in this fixture.

The [fixture](../experiments/world-search/observatory/deepswe/review_handoff.lain) preserves the [earlier Flash program](2026-12-27-plan-transfer.md#one-live-planner-check) for Late followed by Tool. The trigger, two rules and scoring function are experimenter-written. The [Lain comparison](../experiments/world-search/observatory/deepswe/compare_reviews.lain) forks an isolated Situation with a rule that invites the planner only when idle, then revises that rule to invite the planner alongside work. These are two proposed orders. Neither trial calls a model.

The [input adapter](../experiments/world-search/observatory/deepswe/review_choice.py) rechecked the [December 26 records](2026-12-26-live-review.md), omitted the target repair and supplied six columns in milliseconds and pass indicators. Cases 1, 2, 4 and 5 matched by patch. Both alternatives solved 4/4. The earlier scripted workers alone averaged 30.952 s to proof and 31.070 s to close. With concurrent Flash review they averaged 33.718 s and 146.004 s. These earlier timings are observations about those sessions. They do not measure the performance of the two new rules.

The Lain comparison prefers more successes, compares proof time only for identical solved sets and uses full wall to break a proof tie. Otherwise it keeps the incumbent, including on missing columns. The target's own earlier plan is reused, so this is not a test of solving an unseen task.

## What was measured offline

The [OpenSession check](../experiments/world-search/observatory/deepswe/check_review_session.py) replayed the negative-count repair with scripted replies and real dispatch, DDB, commands and independent patch checks. The planner opened the session, Right failed and the decision admitted only Late. Its context contained the scoped refutation, both proposals and the retained rule marker. Late's patch matched the two earlier sessions byte for byte. Three of nine grants were used. The clocks include the scripted opening and exclude the original Flash run that produced the saved plan.

| Scripted session | Decision after rejection | Failed check to command | Proof from start | Full wall |
| --- | ---: | ---: | ---: | ---: |
| [Fixed concurrent review](/home/lain/reports/lain-deepswe-20261225/concurrent-feedback-20261227/control-audit.json) | 1.064 s | 3.219 s | 29.183 s | 29.393 s |
| Compare both rules and retain one | 6.668 s | 8.497 s | 34.272 s | 34.510 s |

Comparing on the critical path was slower in this observation. The [reuse check](../experiments/world-search/observatory/deepswe/check_review_reuse.clj) then used the retained source from the admitted decision in fresh evaluators. It replayed the same three boards in each evaluator, alternating comparison, reuse, reuse and comparison. Both variants produced the same opening, Right resample, Late grant proposal and retained source. Reuse supplied the prior and omitted the comparison program, so the times reflect both changes.

| Mean of two evaluator replays | Opening | Resample | Handoff | Sum of calls |
| --- | ---: | ---: | ---: | ---: |
| Compare both rules | 7.042 s | 0.609 s | 6.562 s | 14.212 s |
| Restore the selected rule | 7.184 s | 0.609 s | 1.269 s | 9.063 s |

These are times around individual evaluator calls. No worker ran in this timing check. The 5.293 s reduction is relative to recomputing the comparison. It does not establish a faster live handoff or a faster result than the fixed rule. Restoring a child reconstructs its source in a fresh evaluator. It does not resume a suspended agent.

## Verification and limits

The [14 proposal checks](../experiments/world-search/observatory/deepswe/check_review_choice.clj) cover the recorded observations and synthetic changes to scores, available slots, readiness and a second rejection. The idle rule invited the planner when no candidate was ready. Under changed scores the revised rule offered review alongside work. With a single slot the worker retained priority. A second refutation advanced to Tool. [Results](/home/lain/reports/lain-deepswe-20261225/review-choice-20261227/activation.json) include both retained lineages. Early isolated probes left a wake pending when a computed load was passed directly into the child. Selecting a callback first and passing a scalar zero or one fixed this case. No kernel cause was established.

Workspace base `55e2c88` plus the linked pins, embedded runtime `9f8516b`, recovery profile, four slots, 180 s scripted session limit and character-counted fixtures. The [proposal](/home/lain/reports/lain-deepswe-20261225/review-choice-20261227/activation-watchdog.json), [session](/home/lain/reports/lain-deepswe-20261225/review-choice-20261227/session-watchdog.json) and [reuse](/home/lain/reports/lain-deepswe-20261225/review-choice-20261227/reuse-watchdog.json) watchdogs each allowed three CPUs and 4,096 MiB and exited cleanly. The [private graph](/home/lain/reports/lain-deepswe-20261225/review-choice-20261227/render.py) uses the offline Observatory renderer. [Browser checks](/home/lain/reports/lain-deepswe-20261225/review-choice-20261227/browser.log) verified the two alternatives, actual grant, proof, source and replay order at 1,344 and 390 pixels.

No new inference or official task was run. Archived Flash calls used local qwen3.8-flash-next with temperature 1, thinking on, xhigh effort and 131,072 context tokens. The earlier four paired comparisons capped output at 4,096 tokens. The later live handoff used 12,288. The active solver, hosted SCC view, 731 frozen inputs, kernel and provider were unchanged. The new comparison remains opt-in. There is no evidence here of a Flash-authored selection rule, an adopted live correction or a DeepSWE advantage over Autolith.
