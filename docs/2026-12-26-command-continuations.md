# Letting a worker request a check after a command

A [separate follow-up](2026-12-26-generation-feedback.md) tests whether the next grant can use measured token counts after a cutoff on five fresh repairs. It leaves the incomplete comparison below unchanged.

**One complete pair out of five planned.** Three sessions verified a patch. The fourth ended during dispatch. Flash chose `inspect+submit` in both completed sessions where it was available. Each edit reached a passing check in under a second without another model call. The only complete pair took **135.720 s longer** with the offer. This shows that Flash can use the continuation. It does not establish an overall speedup, a resolution rate, or a comparison with Heuristic. The planner was scripted and the tasks were controlled repairs.

[Private replay](/home/lain/reports/lain-deepswe-20261225/command-continuations/commands.html) · [Audited sessions](/home/lain/reports/lain-deepswe-20261225/command-continuations/audit.json) · [Read-only audit](../experiments/world-search/observatory/deepswe/audit_command.py) · [Watchdog receipt](/home/lain/reports/lain-deepswe-20261225/command-continuations/watchdog.json) · [Completion wake](/home/lain/reports/lain-deepswe-20261225/command-continuations/wake.log)

## Live results on December 26

All durations are seconds. Proof ends at the verified goal. Wall covers startup, planning, inference, coordination, independent patch verification and release. In the interrupted row it ends at provider settlement. The check interval starts at the first command output and ends at the passing check. It excludes time spent choosing that command. Model time includes all calls, including replies that produced no action.

| Repair | Offer | Result | Proof | Wall | Output to pass | Flash calls | Model | Allocation | Context | Total tokens |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Page count | Ordinary | Verified | 60.622 | 60.725 | 12.398 | 2 | 34.965 | 4.183 | 1.061 | 4,381 |
| Page count | Optional | Verified | 196.328 | 196.445 | 0.744 | 3 | 168.802 | 4.724 | 1.346 | 10,985 |
| Label | Optional | Verified | 38.697 | 38.813 | 0.699 | 1 | 14.475 | 3.663 | 0.838 | 1,999 |
| Label | Ordinary | Interrupted | — | 148.488 | — | 2 | 125.014 | — | — | 7,363 |

Both page-count sessions chose the blue command. The ordinary worker inspected the file, received its output and submitted separately. With the offer, the first two replies each spent the entire 2,048-token allowance on reasoning. The third requested the edit and submission together. That shortened the output-to-pass interval by 11.654 s, while total inference time rose by 133.837 s. One stochastic pair cannot explain why the generations differed. On the label task the optional worker chose amber and submitted in a single reply. The ordinary worker produced two reasoning-only replies, then the harness stopped before the third request. Cases three through five never started. There was no retry.

## Interruption and recovery

[Started](/home/lain/reports/lain-deepswe-20261225/command-continuations/flash.started) at 17:43:41 CET. The [launcher log](/home/lain/reports/lain-deepswe-20261225/command-continuations/flash.log) stopped before the service. Unit `lain-test-95031b9a25814c11abe3faed000a9c18.service` exited at 17:51:06 CET after about 7m 25s. The watchdog recorded exit 120 with no signals or watchdog interruption. There is no terminal receipt. The [journal](/home/lain/reports/lain-deepswe-20261225/command-continuations/flash/2/ordinary/events.jsonl) ends at the scheduler's order for worker grant 11. The [lease record](/home/lain/reports/lain-deepswe-20261225/command-continuations/flash/2/ordinary/leases.jsonl) has one outstanding assignment, with no matching model request. The [provider balance](/home/lain/reports/lain-deepswe-20261225/command-continuations/flash/2/ordinary/balance.json) closed with zero active or held resources. [Before](/home/lain/reports/lain-deepswe-20261225/command-continuations/flash/before.json) and [after](/home/lain/reports/lain-deepswe-20261225/command-continuations/flash/after.json) show an idle provider and a rise from 343 to 351 completed requests. The audit reconciled all eight calls and 24,728 tokens. The incomplete session has no grade.

The progress logger flushed to the launcher's pipe between recording the order and issuing the request. A [closed-pipe reproduction](/home/lain/reports/lain-deepswe-20261225/command-continuations/log-test.log) with no inference produced exit 120 at the same event. The live traceback was lost, so the cause remains an inference. The [worker launcher](../experiments/world-search/observatory/deepswe/worker_control.py) now gives the process and children a private console file. With the reader gone, the same control reached the request and exited zero. [140 focused tests](/home/lain/reports/lain-deepswe-20261225/command-continuations/after.log) passed. This fix has only been checked offline.

[All 633 archived source hashes](/home/lain/reports/lain-deepswe-20261225/command-continuations/final-hashes.log) matched before the follow-up edits. The read-only audit with `--interrupted` reproduces the saved result and the earlier five-pair worker audit is unchanged. The local replay rebuilt byte for byte. [Desktop and mobile checks](/home/lain/reports/lain-deepswe-20261225/command-continuations/browser.log) covered 19 entries including the interrupted grant, previous workers, handoff and controls.

## Question and conditions

[One worker repeated a correct edit](2026-12-26-worker-choices.md) after receiving its exact output and before seeing the sibling rejection. The synthetic timing gate kept the second reply from the runner until Right submitted. Generation had already finished. The later rejection cannot have caused that particular repeat. Is an extra model call necessary when a worker knows in advance which command should produce its candidate?

The [new diagnostic](../experiments/world-search/observatory/deepswe/command_control.py) gives Flash the same five tasks in both conditions. One scripted planner and one real worker participate. No scripted sibling, forced arrival order, delayed delivery or retries. Three fixed commands per temporary repository can select an expression to commit. A generated command name is never executed as code. Both conditions ask the worker to minimize time to a correct public submission. The optional condition offers two additional command forms in the guide. It also retains the existing command and separate submit actions. The [control program](/home/lain/reports/lain-deepswe-20261225/command-continuations/flash/programs.json) omits this offer and its handlers. The ordinary condition runs first on odd-numbered tasks.

The same Lain plan requests worker identity and exit status in the private catalog. Both conditions allow four grants including the planner, up to three real calls, a two-hour outer deadline, four physical slots and a 131,072 token context. Local Flash uses temperature 1.0, thinking on and xhigh reasoning effort. The short decision protocol caps each call at 2,048 tokens including reasoning, below the general worker default of 12,288. Count every final outcome and all charges. Compare time to proof and full wall, including planning, inference, Git operations, checks and release on matched successes. Track actual action choices separately. Each solve must have a verified goal with three premises and matching patch bytes on an independent checkout to count.

## Composition

The [runner](../experiments/world-search/observatory/portfolio_runner.lain) adds `dialogue:on-result` of type `(Receipt → Boolean, K, K) → K`, where `K` is a Lain continuation. The test receives the actual effect result. Only the chosen continuation runs. The result is itself a continuation and can occupy the same position in `dialogue:shell`, following closure in SICP §2.2.4 and procedure arguments in §1.3. The application supplies the mapping from names to handlers and lexical steps at the optional commands port. Existing plans retain the ordinary shell handlers.

```clojure
(define check (dialogue:on-result (network [code] (= code 0))
                (data:get actions "submit") again))
(dialogue:shell (network [role] (data:vector role)) check)
```

The [open application](../experiments/world-search/observatory/deepswe/open.lain) offers `inspect+submit` for private output and `share+submit` for team output. On exit zero, the next effect requests a snapshot. Empty patches, known refutations and rejected candidates still follow their existing recovery paths. On other exit codes, the original follow-up continuation remains in control. A signal can wake peers while the tool is outstanding. The [codec](../experiments/world-search/observatory/dialogue.py) checks the exact offered name and command envelope. The host cannot select the continuation by guessing a suffix. The [ordinary application check](../experiments/world-search/observatory/deepswe/task_adapter.py) establishes patch applicability only. Official grading is separate. This diagnostic additionally requires exact fixture behavior.

## Controls and source

[Seventeen cursor checks](/home/lain/reports/lain-deepswe-20261225/command-continuations/priority.log) exercised [the installed program](../experiments/world-search/observatory/deepswe/check_priority.clj), including failure, an empty patch, an independent winner and a shared command with a concurrent signal. [139 focused tests](/home/lain/reports/lain-deepswe-20261225/command-continuations/focused.log) passed. [Fixed replies](/home/lain/reports/lain-deepswe-20261225/command-continuations/dry.log) verified identical patches with two worker replies in 24.200 s in the ordinary condition and one in 22.678 s with a continuation. These include startup but no real provider. [Source inventory](/home/lain/reports/lain-deepswe-20261225/command-continuations/flash.sha256) and [archive](/home/lain/reports/lain-deepswe-20261225/command-continuations/flash.tar.gz) pin local changes on workspace base `55e2c88`, unchanged runtime `9f8516b`.
