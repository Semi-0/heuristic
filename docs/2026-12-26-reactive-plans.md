# Starting work during a planner consultation

[Follow-up on the 16-second submission delay](2026-12-26-verification-priority.md) removed one scheduling decision in a scripted pair. The original Flash results below are unchanged.

**Interrupted during the first pair. Zero of five pairs completed.** The watchdog exited with status 1 after 150.679 seconds. The progress arm verified a repair. The comparison arm failed on its sixth scheduling decision while the planner was busy. The provider settled both calls. No paired speed estimate or retry.

[Started](/home/lain/reports/lain-deepswe-20261225/reactive-plans/flash.started) on December 26, 2026 at 16:44:02 CET. [Watchdog](/home/lain/reports/lain-deepswe-20261225/reactive-plans/flash.log) `lain-test-4520fce89b2a4ddba0e5ea7a7e4711eb.service`. [Completion wake](/home/lain/reports/lain-deepswe-20261225/reactive-plans/wake.log).

## What the two live calls established

[Private replay](/home/lain/reports/lain-deepswe-20261225/reactive-plans/handoff.html) · [Measured results](/home/lain/reports/lain-deepswe-20261225/reactive-plans/audit.json) · [Read-only audit](../experiments/world-search/observatory/deepswe/audit_reactive.py) · [Progress graph](/home/lain/reports/lain-deepswe-20261225/reactive-plans/journal-0-1344.png) · [Stopped decision](/home/lain/reports/lain-deepswe-20261225/reactive-plans/journal-1-390.png)

Both archived Flash streams selected Tool, the correct patch for the page count example. Neither choice controlled the solve. The [progress session](/home/lain/reports/lain-deepswe-20261225/reactive-plans/flash/1/progress/events.jsonl) launched work on a report while Flash was busy and discarded the answer when the goal was verified. The [waiting session](/home/lain/reports/lain-deepswe-20261225/reactive-plans/flash/1/answer/events.jsonl) stopped before Flash finished. The serving layer finished generating after the client disconnected. That completion is visible only in the provider archive.

| Measured event or resource | Work on report | Wait for planner |
| --- | ---: | ---: |
| First addressed example | 26.356 s | 26.175 s |
| Planner request | 28.109 s | 27.903 s |
| Remaining results arrived | 32.561 s | 32.382 s |
| Reporter signaled completion | 39.360 s | 39.339 s |
| First candidate grant | 42.157 s | None |
| First patch checked | 60.970 s | None |
| Provider usage settled | 63.478 s | 68.154 s |
| Goal verified | 82.236 s | Interrupted at 40.132 s |
| Total wall through release | 82.340 s | 68.158 s |
| Allocation decisions / cumulative time | 13 / 41.255 s | 6 / 15.777 s |
| Context projection time | 4.379 s | 1.905 s |
| Inference reservation | 35.175 s | 40.055 s |
| Grants including scripted work | 11 | 5 |
| Live calls | 1 | 1 |
| Prompt / completion / reasoning tokens | 1,225 / 1,105 / 1,093 | 1,225 / 1,244 / 1,232 |

Times are seconds from session start. Allocation, projection and provider time can overlap. The interrupted wall time includes waiting for the provider to release the cancelled request. It cannot be used as a solution time. No other repair started.

### The successful handoff

The model saw one example in its fixed prompt. The second report remained accessible to the architect in the journal. Only its arrival signal affected the plan. The progress policy granted Right, Tool and Late together, using the three remaining slots. Right failed at 60.970 s. At 62.337 s DDB backjumped over a single assignment. It preserved Tool’s work. Tool passed at 80.238 s and the runner proved the goal with three premises. The exact patch applied cleanly to the independent checkout. The late worker and planner replies were discarded. One Flash call and six scripted candidate grants were charged.

The [runner used during this comparison](/home/lain/reports/lain-deepswe-20261225/verification-priority/original.lain) restored a deferred scheduling decision before interpreting the returned worker action. Tool’s reply arrived at 63.571 s. The next order consumed 15.380 s and issued zero grants. The [isolated evaluator](../experiments/world-search/observatory/isolate.clj) reported 10.203 s of restore wait within that interval. Tool’s submit action reached the runner at 79.597 s. The measured gap was 16.027 s. Its recoverable portion is unknown. A safe change must preserve ownership of the outstanding scheduling request and avoid double spending.

### Why the comparison stopped

The waiting policy used `data:includes?` to detect the active reviewer. That operation belongs to the [search extension](../experiments/world-search/search/adapter.clj). The [ordinary isolated planner](../experiments/world-search/observatory/worker.clj) had no binding for it. Earlier wakes did not need this predicate and the progress arm short-circuited it. The initial scripted controls covered the progress path and an immediate revision. They missed the delayed waiting path.

When the report arrived, that expression left the wake unresolved. The client cancelled at 40.138 s. Its final solver ledger still shows one outstanding planner request and no retirement receipt. The [independent provider account](/home/lain/reports/lain-deepswe-20261225/reactive-plans/flash/1/answer/balance.json) held the reservation until it finished at 68.154 s, then showed zero held or busy capacity. The [original provider counters](/home/lain/reports/lain-deepswe-20261225/reactive-plans/flash/before.json) and [final counters](/home/lain/reports/lain-deepswe-20261225/reactive-plans/flash/after.json) show 320 to 322 completions and idle at each boundary. No result or patch was fabricated for that arm.

The corrected [policy](../experiments/world-search/observatory/deepswe/reactive.lain) uses the ordinary planner’s `data:exclude` and `data:empty?`. The [regression check](../experiments/world-search/observatory/deepswe/check_handoff.clj) reproduces the failure with the original source and evaluates the changed expression on the same board. [Eight probes](/home/lain/reports/lain-deepswe-20261225/reactive-plans/decision.log) cover the failing source, preserved review with 76.773 s left, parallel dispatch, cutoff, single choice, parallel choice, yield and a wrong sender. A [full scripted waiting session](/home/lain/reports/lain-deepswe-20261225/reactive-plans/corrected/events.jsonl) subsequently honored a deliberately wrong first choice, backjumped once and verified Tool at 78.292 s. It closed at 78.389 s with four slots idle. The corrected comparison has no live result. The launch archive remains unchanged.

### Reconciliation and scope

The watchdog recorded 150.679 s wall, 188.927 CPU seconds, 998.3 MB peak memory and no swap. All launch hashes matched at termination. The [auditor](../experiments/world-search/observatory/deepswe/audit_reactive.py) checks the original policy from its pinned archive, actual model inputs, role-specific evidence, grant histories, provider streams, committed patch and failure receipts. It rejected [nine altered copies](/home/lain/reports/lain-deepswe-20261225/reactive-plans/negative.log). The previous five-pair result still reproduces byte for byte. [119 focused tests](/home/lain/reports/lain-deepswe-20261225/reactive-plans/focused.log) passed. [Firefox](/home/lain/reports/lain-deepswe-20261225/reactive-plans/browser-handoff.log) checked all 42 replay entries at desktop and mobile widths, including seeking back before the late evidence, the links from the report to three independent branches and provider settlement after the interrupted decision.

From the Observatory directory with `root` pointing to the [private diagnostic folder](/home/lain/reports/lain-deepswe-20261225/reactive-plans) and the existing evaluation environment active, the following commands read the saved run and reconstruct only isolated policy decisions.

```sh
PYTHONPATH=deepswe:. python3 -B deepswe/audit_reactive.py --interrupted "$root/flash"
bash swe/interpreter.sh "$PWD/deepswe/check_handoff.clj" "$root/config.json" "$root/flash/1/answer/events.jsonl"
```

## Question and conditions

[One prior consultation](2026-12-26-planner-questions.md) ran out of tokens with three candidates still waiting. The reporter had already delivered new evidence. Can a Lain plan use the arrival to start independent work while the original planner is still thinking? Does that help after including verification and retirement costs?

The two policies differ in one boolean in the [Lain fixture](../experiments/world-search/observatory/deepswe/reactive.lain). Both ask Flash for a decision after one example. It can name a single first choice, ask for all three candidates, yield or write a new Lain policy. Both offer parallel work on a cutoff or invalid action. The progress arm can also offer it when the reporter signals that all examples are available while Flash remains busy. The answer arm waits for the planner. The fallback width in this fixture is a test condition. The general library imposes no such width.

The [driver](../experiments/world-search/observatory/deepswe/reactive_control.py) runs five counterbalanced pairs, progress first in odd pairs. Each uses the same repair, checkout, candidates and 6 s artificial delay within the pair. One real Flash consultation per session. The original Lain plan, reporter and workers are scripted. The same [solve path](../experiments/world-search/observatory/deepswe/question_control.py) checks Git snapshots, rejects bad candidates and reapplies a winning patch on an independent checkout. The artificial delay controls when observations arrive. The verifier can check the full suite immediately.

Count every attempt. Compare full wall and first verified goal on matched successes, verified totals across all sessions, model time, grants, backjumps, extra work, first handoff and release. Separate progress before an answer from progress after a cutoff. Distinguish an accepted Flash revision from the scripted fallback. A signal about a report can trigger work without revealing its contents to an in-flight model request. This test cannot establish a DeepSWE result, an autonomous team result or speed relative to Heuristic.

The [source archive](/home/lain/reports/lain-deepswe-20261225/reactive-plans/flash.tar.gz) covers 624 files in the Observatory at `55e2c88` with local changes. [Manifest](/home/lain/reports/lain-deepswe-20261225/reactive-plans/flash.sha256) SHA-256 `ea107b95db6d40c87c462d77955d1ff375d533ad70523f1a781a3f36884ac052`. Runtime `9f8516b`, clean. Local `qwen3.8-flash-next`, 131,072 context tokens, temperature 1, thinking on with xhigh reasoning effort. Both arms use a 2,048 output cap including reasoning in place of the 12,288 default. Four slots, 14 grants including scripted turns, 1,835,008 aggregate token ceiling, 90 s planner invitation and 7,200 s session limit. Watchdog budget 6,144 MiB and four CPUs. No campaigns or automatic retries.

## How the planner can change course

The [existing delegation checks](/home/lain/reports/lain-deepswe-20261225/reactive-plans/delegation.log) passed with the updated library. They covered 30 proposals including simultaneous deadlines, re-entering the same question, recall, invalid budgets and duplicate assignments.

The [public Lain operations](../experiments/world-search/observatory/delegation.lain) take and return ordinary plans. As in SICP §2.2.4, a composite has the same interface as a primitive. The branch builder is a network, following SICP §1.3. It can wait for observations before producing a successor. The [history networks](../experiments/world-search/observatory/history.lain) track state across callbacks. The [planner instructions](../experiments/world-search/observatory/deepswe/delegated_prompt.txt) describe the choices.

- `plan:handoff test build current` preserves the opening offer. At a wake, `test(rows, board)` decides whether to resume the current plan or invoke `build(rows, board)` for a successor. An unchanged callback can resample. A new callback keeps the guard. On transfer the successor owns subsequent decisions.
- `plan:attempt width names` is a plan for fixed, independent candidates. It maintains an ordered prefix of the alternatives that have not been refuted during this plan. A refutation advances the next candidate. Permanent exclusion by role is inappropriate when a worker can repair a failed patch.
- The [dispatcher](../experiments/world-search/observatory/agenda.lain) still controls slot accounting and retains live work. Worker identity and provider settlement stay at the existing effect boundary.

```clojure
(define complete (plan:seen (data:record :source "left" :kind "signal-full")))
(define pool (data:vector "right" "tool" "late"))
(define continue (plan:attempt 2 pool))
(define plan (plan:handoff complete (plan:always continue)
               (plan:team (data:vector "left"))))
```

[Thirteen isolated proposals](/home/lain/reports/lain-deepswe-20261225/reactive-plans/rules.log) checked the [continuation](../experiments/world-search/observatory/deepswe/check_reactive.clj) on a saved opening board. A wrong sender preserved the original offer. A correct sender switched after earlier progress. A refutation remained effective after more than eight events. One available slot bounded a two-worker preference. The first [test input](/home/lain/reports/lain-deepswe-20261225/reactive-plans/missing-ms.log) lacked timing. A [subsequent check](/home/lain/reports/lain-deepswe-20261225/reactive-plans/pending.log) exposed a pending false branch. Selecting the reply as a record kept its continuation available.

In the [scripted slow case](/home/lain/reports/lain-deepswe-20261225/reactive-plans/progress/events.jsonl) Lain granted all three at 37.66 s. Right failed, DDB backjumped and Tool won. Verification took 70.63 s and the planner retired at 70.68 s. One order alone took 16.51 s. A [scripted revision](/home/lain/reports/lain-deepswe-20261225/reactive-plans/revision/events.jsonl) installed a two-worker plan, reached proof at 34.24 s and completed at 34.40 s. Neither control measured live model performance.
