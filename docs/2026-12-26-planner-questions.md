# Short answers to a running Lain plan

[Follow-up on a late report](2026-12-26-reactive-plans.md) exercised the real endpoint during a live Flash consultation. A parallel attempt verified a repair. The wait policy failed in the first pair and the comparison stopped. The new report includes the corrected scripted control.

[Started](/home/lain/reports/lain-deepswe-20261225/consultations/flash.started) on December 26, 2026 at 16:14:15 CET. [Finished](/home/lain/reports/lain-deepswe-20261225/consultations/flash.log) at 16:25:44 CET, exit 0. [All five pairs](/home/lain/reports/lain-deepswe-20261225/consultations/flash/terminal.json) completed. The early planner verified 4/5 repairs. The full planner verified 5/5. The early arm was faster on all four matched successes but missed one solution.

## Results

[Private replay](/home/lain/reports/lain-deepswe-20261225/consultations/questions.html) · [Measured results](/home/lain/reports/lain-deepswe-20261225/consultations/audit.json) · [Read-only verifier](../experiments/world-search/observatory/deepswe/audit_questions.py) · [Example graph](/home/lain/reports/lain-deepswe-20261225/consultations/journal-4-1344.png) · [Browser checks](/home/lain/reports/lain-deepswe-20261225/consultations/browser-questions.log)

Each session used one live Flash decision. The plan and workers were scripted. Early review cut mean wall time by **45.306 s on four matched successes**. It also left a repair unresolved. This fails the goal of maintaining resolution.

Times are seconds from session start. Proof is the first verified goal in the journal. Wall includes startup, planning, observations, verification, independent patch checking and release. A dash means no proof.

| Repair | Early choice and outcome | Early proof | Early wall | Full choice and outcome | Full proof | Full wall |
| --- | --- | ---: | ---: | --- | ---: | ---: |
| Page count | Tool passed | 37.066 | 37.189 | Tool passed | 81.674 | 81.831 |
| Normalize a label | Right passed | 38.175 | 38.279 | Right passed | 86.527 | 86.653 |
| Handle negative counts | Right failed, Late passed | 48.467 | 48.631 | Late passed | 85.890 | 86.016 |
| Keep a suffix | No answer, no candidate tried | — | 92.181 | Late passed | 84.069 | 84.200 |
| Convert seconds | Right passed | 41.615 | 41.735 | Right passed | 92.410 | 92.557 |

Flash selected a correct first patch in 3/5 early reviews and 5/5 full reviews. Four early repairs reached proof before the delayed results were due, by 13.134 s on average. Each withdrew the pending reporter receipt. Both arms checked five patches in total.

In [case three](/home/lain/reports/lain-deepswe-20261225/consultations/flash/3/early/events.jsonl) Flash chose Right at 35.057 s. Its patch failed at 40.906 s. DDB backjumped over the failed assignment at 41.699 s. Lain granted Tool and Late together at 42.496 s. Late passed at 46.723 s. The runner withdrew the reporter and Tool, then verified the goal at 48.467 s. It never tried Right again or asked Flash another question.

In [case four](/home/lain/reports/lain-deepswe-20261225/consultations/flash/4/early/events.jsonl) the planner requested a turn at 25.238 s and received a fixed prompt with the first example. The other results arrived at 54.232 s. The reporter published the full signal at 59.909 s. The next decision at 61.332 s retained the pending planner and selected the reporter. Flash spent all 2,048 output tokens on reasoning and returned no answer at 90.198 s. At 91.449 s the plan saw the cutoff. It still preferred the reporter, which had left. Right, Tool and Late were ready, yet the plan granted none of them. The 90 s invitation did not expire. The generation limit ended the call.

## Where the time went

Across the four matched successes, mean proof time was 41.331 s early versus 86.625 s full. Mean wall was 41.458 s versus 86.764 s. The median paired wall saving was 46.508 s with a range of 37.385–50.822 s. Across all five attempts mean wall was 51.603 s versus 86.251 s, including the unresolved attempt. Only the matched comparison measures time to a solution.

| Consecutive phases on matched successes, mean seconds | Early | Full |
| --- | ---: | ---: |
| Session start to first shared example | 24.287 | 24.775 |
| First example to planner request | 1.158 | 33.050 |
| Request to planner action | 6.823 | 12.304 |
| Action to first candidate grant | 2.758 | 0.955 |
| First grant to verified goal | 6.305 | 15.541 |
| Proof to session close | 0.128 | 0.139 |

The fixture deliberately delayed the remaining examples by 30 s. Each full session also restored its evaluator once, with a mean recorded wait of 4.397 s across all five. Early sessions had no restores. On matched successes allocation took 10.756 s early versus 24.388 s full and inference reservations lasted 6.388 s versus 11.834 s. These measurements overlap the phases above. The difference in wall time includes waiting, restoration and variable model time.

| All five attempts per arm | Early | Full |
| --- | ---: | ---: |
| Orders / grants including scripted turns | 34 / 33 | 45 / 40 |
| Live calls | 5 | 5 |
| Prompt / completion tokens | 4,568 / 2,939 | 5,184 / 2,015 |
| Reasoning tokens within completions | 2,881 | 1,953 |
| Mean inference reservation, seconds | 18.047 | 11.296 |
| Mean allocation time, seconds | 11.525 | 24.551 |
| Mean context projection time, seconds | 1.972 | 2.120 |

The ten sessions totalled 689.271 s. The watchdog recorded 689.456 s elapsed, 783.604 CPU seconds, 986.2 MB peak memory and zero swap. The provider was idle [before](/home/lain/reports/lain-deepswe-20261225/consultations/flash/before.json) and [after](/home/lain/reports/lain-deepswe-20261225/consultations/flash/after.json), with its completed count rising from 310 to 320. All grants settled. The private replay passed desktop and mobile checks over 40 entries.

These are five different small repairs, one sample per condition on each. Scripted workers, known candidates and simulated observation latency limit the conclusions. Only the short planner decision used live inference. The test demonstrates a recovery within an existing plan. It supplies no estimate of autonomous policy writing, real worker cancellation, performance on DeepSWE or speed relative to historical Heuristic.

## What the plan could have done

The [allocation check](../experiments/world-search/observatory/deepswe/check_questions.clj) feeds the same saved observations to the isolated evaluator. It checks the original library hash and rebuilds the continuation up to each decision. An [initial attempt](/home/lain/reports/lain-deepswe-20261225/consultations/reactions-prefix.log) counted a resample as a new continuation. The check now skips those repeated samples, as the [live allocator](../experiments/world-search/observatory/allocation_runtime.clj) does. No workers or inference calls run in this check.

The [two alternative Lain rules](../experiments/world-search/observatory/deepswe/question_alternatives.lain) use the existing selection interface. Each changes the original plan at a different point. The [six checks](/home/lain/reports/lain-deepswe-20261225/consultations/reactions.log) reproduced the original offer and tested the following alternatives.

- Responding to the reporter’s full signal would have offered Right, Tool and Late at the decision recorded at 61.332 s. The planner retained its slot and the same 54.037 s remaining on its timer. With one free slot the offer included only Right alongside the planner. A signal attributed to Tool left the original offer unchanged.
- Waiting for the planner cutoff instead would have offered all three at the decision recorded at 91.449 s.
- The first rule preserved the decision after the refutation in case three. Only Tool and Late were offered.

These are separate proposals at recorded decision points. None of the hypothetical workers ran. The checks cannot establish whether the suffix repair would have passed or how much time it would have taken. Neither rule was installed as a default.

To reproduce from the Observatory directory with the [saved configuration](/home/lain/reports/lain-deepswe-20261225/consultations/decision2-config.json) and [journals](/home/lain/reports/lain-deepswe-20261225/consultations/flash), use the matching runtime and the two paths as arguments.

```sh
bash swe/interpreter.sh "$PWD/deepswe/check_questions.clj" "$config" "$journals"
```

## Question and acceptance criteria

Can the original planner use a short answer to change ongoing work, and can DDB recover from a bad choice without spending another planner turn? The [earlier author test](2026-12-26-turn-limits.md) asked for complete Lain source under short generation limits. All ten calls ran out of tokens during reasoning. Here the plan already has alternatives. The author can signal a choice, yield or write a new plan.

Five new pairs use the [five regression examples](2026-12-26-partial-progress.md). One arm invites the planner as the reporter starts a 30 s wait for the rest of the observations. The other invites it after receiving the complete results. The order alternates, starting with early. Each session has a fresh runtime and private Git checkouts. The early prompt must contain the first example and no future evidence, even if the remaining results arrive during inference. The full prompt must include all examples.

The [fixture](../experiments/world-search/observatory/deepswe/question_control.py) supplies the initial Lain plan, reporter, candidate return expressions and test vectors. Only the returning planner calls Flash. It gets one decision with the same model, cap and sampling on each side. The [controlled transport](../experiments/world-search/observatory/deepswe/review_transport.clj) rules out a second inference. The other tickets carry scripted replies. The reporter records private tool results and shares a separate addressed note. The public signal carries only a label. A label has no proof authority.

Count all ten attempts, abstentions, cutoffs and failures. Check the first selected patch separately from eventual verification. Trace each rejected patch to a backjump and the next granted roles. Require the exact committed patch to apply to an independent clean checkout and match an implementation that satisfies every test. Measure time to proof and total wall through independent checking and release. Compare times on matched successes and keep model, allocation and waiting time visible.

## A short answer in a Lain continuation

The [planner interface](../experiments/world-search/observatory/deepswe/delegated_prompt.txt) now offers [plan:ask-once](../experiments/world-search/observatory/delegation.lain). The plan supplies a trigger, a budget in milliseconds, a network that writes a public question and the plan to continue. Only an actual credit to the architect evaluates the question. A signal, abstention and complete policy replacement remain separate actions.

```clojure
(define checkpoint (plan:seen (data:record :source "left" :kind "signal-checkpoint")))
(define expand (plan:seen (data:record :source "architect" :kind "signal-expand")))
(define parallel (plan:team (data:vector "left" "right")))
(define decide (plan:when expand (plan:always parallel) (plan:always :stay)))
(define team (plan:dispatch (data:vector "left")))
(define ask (plan:always "Signal expand if a second worker would help. Otherwise yield."))
(define plan (plan:ask-once checkpoint 90000 ask (plan:route team decide)))
```

The example keeps using the first worker until the planner signals. [plan:route](../experiments/world-search/observatory/route.lain) can transfer the continuation to a new plan and its own future choices. The selection above lives in Lain. Any plan with the same ports can take the place of the parallel plan. This follows SICP §1.3 for higher-order procedures and §2.2.4 for transformations that preserve the input type.

The [offer transformer](../experiments/world-search/observatory/history.lain) preserves the dispatch brief. [The grant](../experiments/world-search/observatory/effect_port.py) binds the invitation to the current revision. [The codec](../experiments/world-search/observatory/dialogue.py) returns an authenticated public label. The [runner](../experiments/world-search/observatory/portfolio_runner.lain) resumes the plan with its observations. Another worker cannot claim the planner’s identity. The reviewer has no command, direct launch, peer message or submission port. A truncated, invalid or superseded answer cannot select a branch. No raw model output becomes a shell command or a source of proof.

## Controls

[The first isolated test](/home/lain/reports/lain-deepswe-20261225/consultations/decision1-check.log) exposed a pending wake. [A minimal comparison](/home/lain/reports/lain-deepswe-20261225/consultations/second.log) showed that a top-level name such as `team` could collide with a local name in the review. The review now binds its local cells explicitly. The [isolated controls](/home/lain/reports/lain-deepswe-20261225/consultations/decision2-check.log) cover a question based on new events, a matching signal from the wrong worker, a plan switch and another observation after the switch. [Focused Python checks](/home/lain/reports/lain-deepswe-20261225/consultations/focused.log) passed 302 tests. These are targeted checks.

The [correct scripted choice](/home/lain/reports/lain-deepswe-20261225/consultations/early1/result.json) led to a verified patch. In the [wrong-choice control](/home/lain/reports/lain-deepswe-20261225/consultations/counter1/events.jsonl) the first patch failed. DDB recorded a one-assignment conflict. Lain dispatched both remaining workers in one grant decision. A second rejection preserved the independent solution. Three different patches were checked, two refuted and one verified. [Abstention](/home/lain/reports/lain-deepswe-20261225/consultations/abstain/result.json) left the task unverified. These controls use a character counter and scripted answers. The first two preceded removal of the worker command guide from short consultations. [Eight altered copies](/home/lain/reports/lain-deepswe-20261225/consultations/negative.log) were rejected by the audit.

## Conditions

Local `qwen3.8-flash-next`, 131,072 context tokens, temperature 1.0, thinking on with xhigh reasoning effort. Both arms explicitly use 2,048 output tokens including reasoning, overriding the 12,288 default. Four provider slots, 14 total grants including scripted requests, 1,835,008 aggregate token ceiling, 7,200 s owner bound and a 90 s planner invitation. The artificial delay affects observation availability. It does not delay an independent patch check, which can use the entire fixture suite immediately.

Workspace at `55e2c88` with local changes, runtime `9f8516b` clean, zero kernel changes. [Launch archive](/home/lain/reports/lain-deepswe-20261225/consultations/flash.tar.gz), [618 checksums](/home/lain/reports/lain-deepswe-20261225/consultations/flash.sha256), manifest SHA-256 `fa98531faabc92a9dbbc1e61589e46115709a9f5e0badbeeaef38bec1d6aa917`. [Watchdog](/home/lain/reports/lain-deepswe-20261225/consultations/flash.log) `lain-test-6314010eff184a20a0fcefb385a25036.service`, 6,144 MiB and four CPUs, with a [completion wake](/home/lain/reports/lain-deepswe-20261225/consultations/wake.log). No campaign, pilot restart or automatic retry.
