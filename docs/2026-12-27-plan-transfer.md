# Recovery when a saved plan runs out of work

December 27, 11:13:30 CET. **Two of four transferred plans found a passing patch on their own. All four did with an optional Lain fallback.** The two recoveries cost one extra candidate check each. An ordinary fixed order would also cover these repairs in six checks. This establishes recovery on these inputs. It gives no live speed estimate.

[Private comparison with Lain source and hashes](/home/lain/reports/lain-deepswe-20261225/plan-transfer-20261227/comparison.html) · [Results](/home/lain/reports/lain-deepswe-20261225/plan-transfer-20261227/comparison.json) · [Proposals](/home/lain/reports/lain-deepswe-20261225/plan-transfer-20261227/proposals.json) · [Source and evidence pins](/home/lain/reports/lain-deepswe-20261225/plan-transfer-20261227/sources.sha256)

## What was transferred

The [five previous reviews](2026-12-27-checkpoints.md#live-planner-check) produced four accepted programs. Review 1 expired without an action. Reviews 2 and 5 produced the same program, leaving three distinct programs. All requested one worker at a time. No inference, solver sessions or worker grants occurred in the transfer check.

The [audit](../experiments/world-search/observatory/deepswe/plan_transfer.py) reproduced the prior Flash audit, checked the exact author source against its digest and retained its recorded decision board. Each showed a refuted Right and three ready workers. The [existing cyclic rule](../experiments/world-search/observatory/deepswe/measured_opening.py) assigns each saved program to the next repair, wrapping from case 5 to 1. This was a retrospective diagnostic with known cases. Its coverage excludes the missing plan for 1 → 2.

| Saved plan | Next repair | Original offer path | With recovery | Prior passing patch |
| --- | --- | --- | --- | --- |
| 2 · Normalize a label | 3 · Handle negative counts | Tool failed, stopped | Tool failed → Late passed | Exact match |
| 3 · Handle negative counts | 4 · Keep a suffix | Late passed | Late passed | Exact match |
| 4 · Keep a suffix | 5 · Convert seconds | Late failed, stopped | Late failed → Tool passed | Exact match |
| 5 · Convert seconds | 1 · Page count | Tool passed | Tool passed | None available |

The [isolated evaluator](../experiments/world-search/observatory/deepswe/check_transfer.clj) computed the opening and the response to a hypothetical refutation in both arms. Lain saw only the source and donor observations. The second proposal used a synthetic one-millisecond clock step, a new turn, one fewer grant and a refutation for the first choice. The original board retained the donor's readiness and planner duration.

After recording proposals the audit applied fixed diffs in fresh temporary Git repositories and checked exact bytes with the independent [fixture functions](../experiments/world-search/observatory/deepswe/question_control.py). It counted the second proposal only after a failed first patch. Right's original failure matched the target digest in all four cases and is excluded from both check counts. A fixed Tool-then-Late order would take two checks on repairs 3 and 4 and one each on 5 and 1, also six total.

## Policy and limits

The [recovery assembly](../experiments/world-search/observatory/portfolios/recovery.toml) adds [plan:when-idle](../experiments/world-search/observatory/recovery.lain) to the grace library through the existing OpenSession endpoint. The program and initial checkpoint policy are unchanged. The [author instructions](../experiments/world-search/observatory/recovery.txt) describe the option. Both arms use that same library. Only the composed source differs.

As in SICP §2.2.4, the compound has the same interface as either plan. It preserves the opening. On each wake the primary continuation runs first. New grants, a remaining team, active or draining models, pending worker tools, an alarm, an explicit restart or an exhausted grant budget suppress replacement. On a quiet wake the author may return `:stay` or another plan. The successor starts at the current event boundary.

The [fixture](../experiments/world-search/observatory/deepswe/transfer.lain) embeds the exact Flash source in a lexical scope. The additional choice to try an unrefuted Tool or Late is ours. It relies on one immutable candidate per worker. The API prescribes no roles, width or trigger. The fixture sees up to eight recent events since entry. Long-running programs need persistent state for earlier refutations.

## Offline verification

- Workspace base `55e2c88` plus the linked pins, embedded runtime `9f8516b`. [Library package](/home/lain/reports/lain-deepswe-20261225/plan-transfer-20261227/package.json) contains 31,867 UTF-16 library units. Both isolated checks used a 4,096 MiB watchdog, three CPUs, a 768 MiB JVM heap and at most eight uses per cached evaluator. All 731 frozen SCC inputs and the nine archived Flash input pins matched.
- [Proposal log](/home/lain/reports/lain-deepswe-20261225/plan-transfer-20261227/proposals.log) and [watchdog receipt](/home/lain/reports/lain-deepswe-20261225/plan-transfer-20261227/proposals-watchdog.json) cover 16 proposals. The first [continuation test setup](/home/lain/reports/lain-deepswe-20261225/plan-transfer-20261227/edges.log) requested 16 evaluator uses and failed before querying. The [corrected test](../experiments/world-search/observatory/deepswe/check_idle.clj) used eight. [All 13 checks passed](/home/lain/reports/lain-deepswe-20261225/plan-transfer-20261227/limits.log) with a [clean receipt](/home/lain/reports/lain-deepswe-20261225/plan-transfer-20261227/limits-watchdog.json), including a zero-age pending tool, preserved primary backups, no repeated rejected role, spent budget, resampling, a timer and a restart.
- From the observatory's `deepswe` directory, check the linked pins with `sha256sum --strict --check`. To verify proposals put a copy of the pinned `inputs.json` in an empty private directory and run `plan_transfer.py ARCHIVE DIRECTORY --results PROPOSALS` with the evaluation Python and `PYTHONPATH=.:..`. ARCHIVE is the [checkpoint directory](/home/lain/reports/lain-deepswe-20261225/checkpoint-20261227), PROPOSALS is the saved JSON linked above. The tool refuses to overwrite an existing comparison.
- [Browser checks](/home/lain/reports/lain-deepswe-20261225/plan-transfer-20261227/browser.log) covered all four pairs, eight source sections and ten patch hashes at 1,344 and 390 pixels. The private page loads local data only.

## One live planner check

December 27, 11:18:18 CET. **The feedback reached Flash, but no replacement command ran for 146.525 s after the failed check.** The planner's response accounted for 139.227 s, or 95.0% of that interval. Flash received the new library reference and chose an ordered pair in one accepted revision.

```lisp
(define candidates (data:vector "late" "tool"))
(define plan (plan:attempt 1 candidates))
```

Only Late ran. Its context included the same rejection and the exact accepted policy. The candidate matched the previous passing patch byte for byte. The independent clean check verified three supporting premises. Neither `plan:when-idle` nor [delayed review](2026-12-27-review-delay.md) was chosen. The [auditor](/home/lain/reports/lain-deepswe-20261225/plan-transfer-20261227/feedback.py) recognizes only single-expression source shapes in its optional plan field. The [replay check](/home/lain/reports/lain-deepswe-20261225/plan-transfer-20261227/feedback_view.py) independently matched the two-line program above to the stored digest and accepted grant.

[Private feedback graph](/home/lain/reports/lain-deepswe-20261225/plan-transfer-20261227/feedback.html) · [Measured intervals](/home/lain/reports/lain-deepswe-20261225/plan-transfer-20261227/feedback.json) · [Verification pins](/home/lain/reports/lain-deepswe-20261225/plan-transfer-20261227/feedback.sha256) · [Terminal](/home/lain/reports/lain-deepswe-20261225/plan-transfer-20261227/live/terminal.json) · [Watchdog](/home/lain/reports/lain-deepswe-20261225/plan-transfer-20261227/live-watchdog.json)

| Event | Seconds from session start |
| --- | ---: |
| Scripted planner request | 17.223 |
| Right's first command | 20.338 |
| Failed regression | 24.443 |
| Public refutation | 25.205 |
| Planner context ready | 27.937 |
| Flash replied | 167.163 |
| Accepted revision and Late request | 169.222 |
| Late received context | 169.769 |
| Late started the next command | 170.968 |
| Independent verification | 172.981 |
| Solver returned | 173.075 |
| Provider account closed | 173.103 |

The [single call](/home/lain/reports/lain-deepswe-20261225/plan-transfer-20261227/one.py) used the unchanged [negative-count fixture](../experiments/world-search/observatory/deepswe/checkpoint_flash.py). Only the consultation used local qwen3.8-flash-next. The opening and workers were scripted. The task gave examples of `plan:attempt` and allowed any revision. The worker roles had fixed expressions. After Right's check failed, Right left and no alternative had an active assignment during review.

The review limit was 300 s within a 7,200 s session, four slots, nine possible grants, 1,179,648 total tokens, 131,072 context tokens and a 12,288-token response limit. The captured request used temperature 1, thinking enabled and xhigh effort. Actual usage was 2,922 input and 4,386 output tokens including 4,348 reasoning tokens. Flash inference occupied 139.095 s. Five grant requests included four scripted turns. Five policy decisions took 10.336 s in total. These intervals are already included in wall time. The [account](/home/lain/reports/lain-deepswe-20261225/plan-transfer-20261227/live/recovery/balance.json) closed with no outstanding charges or calls and the provider returned idle. [Browser checks](/home/lain/reports/lain-deepswe-20261225/plan-transfer-20261227/graph.log) covered the new and earlier 48-event replays, paired navigation, evidence links and accepted plans on desktop and mobile.

## Where the feedback loop stalls

In the [earlier five automatic reviews](/home/lain/reports/lain-deepswe-20261225/plan-transfer-20261227/prior-feedback.json), the four that dispatched a replacement averaged 202.383 s from failed check to next command. The mean comprised 3.558 s for delivery, 194.940 s for the planner response, 2.127 s to adoption and 1.759 s to the next command. The missing fifth review never dispatched a replacement. No alternative started during any of those five consultations. The earlier run of this same repair took 156.230 s from check to command. The new 146.525 s observation alone cannot distinguish planning improvements from model variation.

The [separate December 26 study](2026-12-26-live-review.md) provides the paired evidence. The [new audit](/home/lain/reports/lain-deepswe-20261225/plan-transfer-20261227/prior_actions.py) matched all 15 archived sessions and checked the delivered refutation in every replacement worker's saved context. These sessions used **4,096** output tokens and a 180 s review window. Compare within that study only. All arms found the same passing patch for each task. The [measured intervals](/home/lain/reports/lain-deepswe-20261225/plan-transfer-20261227/prior-actions.json) are means in seconds across five repairs per arm.

| Plan | Failed check to next command | First proof from start | Proof to close | Full wall |
| --- | ---: | ---: | ---: | ---: |
| Wait for review | 121.991 | 148.773 | 0.125 | 148.898 |
| Keep working during review | 5.319 | 35.126 | 111.938 | 147.064 |
| Skip review | 4.323 | 31.776 | 0.125 | 31.901 |

Continuing work reached a new command and proof earlier in all five pairs. The pending review accounted for 111.810 s on average after proof. This reduced the mean full-wall gain to 1.834 s. The workers were scripted throughout. One live review tests delivery and enactment. An improvement with live workers, voluntary preauthorization of independent work, timely retirement of outstanding inference and a matched DeepSWE speed comparison remain open. No new SCC or Autolith assignment was started. All 731 frozen inputs still match.
