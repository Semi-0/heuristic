# Giving Flash timing observations at the opening grant

December 26, 23:41:49 CET. **Zero of five openings produced a usable plan.** Each Flash response reached the generation limit with all 12,288 completion tokens counted as reasoning. The first grant never produced actionable source. No worker was dispatched, no candidate was checked and no plan was eligible for transfer. The watchdog exited successfully after 33 min 36.011 s. All five solves were unsuccessful.

[Terminal outcomes](/home/lain/reports/lain-deepswe-20261225/measured-opening/flash/terminal.json) · [Audit](/home/lain/reports/lain-deepswe-20261225/measured-opening/audit.json) · [Timing](/home/lain/reports/lain-deepswe-20261225/measured-opening/timing.log) · [Local session inventory](/home/lain/reports/lain-deepswe-20261225/measured-opening/inventory.log)

| Repair and private context replay | Prompt tokens | Planner request to receipt, s | Full owner wall, s |
|---|---:|---:|---:|
| [Page count](/home/lain/reports/lain-deepswe-20261225/measured-opening/flash/1/replay/74c46047-f71a-47b3-b3c2-69e1c335ee1f/replay.html) | 3,574 | 391.846 | 413.579 |
| [Normalize a label](/home/lain/reports/lain-deepswe-20261225/measured-opening/flash/2/replay/7fbb3227-cca4-4cba-b8da-04fc36e7b578/replay.html) | 3,565 | 375.395 | 397.606 |
| [Handle negative counts](/home/lain/reports/lain-deepswe-20261225/measured-opening/flash/3/replay/7fab8c44-bc7a-4380-a16f-506c6b173daa/replay.html) | 3,584 | 374.409 | 395.850 |
| [Keep a suffix](/home/lain/reports/lain-deepswe-20261225/measured-opening/flash/4/replay/48ce2c02-87c6-4a29-89c0-1144e583f8b3/replay.html) | 3,558 | 385.239 | 407.072 |
| [Convert seconds](/home/lain/reports/lain-deepswe-20261225/measured-opening/flash/5/replay/dfe8c7dc-cb9c-4148-b9e9-9df697603b27/replay.html) | 3,587 | 379.611 | 401.526 |
| **Mean** | **3,573.6** | **381.300** | **403.126** |

Each session made one live call. Lain rejected the empty source received after truncation. The correction grant received a scripted yield, which is invalid as an opening declaration. With two rejected grants the initial policy stopped. The harness therefore tested a single live author attempt per problem. It cannot establish how Flash would handle a live correction or whether a different prompt would avoid truncation. There is no time to verified solution. The study also cannot establish that the planner used the observations.

The [audit](../experiments/world-search/observatory/deepswe/audit_measured_opening.py) matched all five opening prompts to the archived observations and provider streams. The five owners settled 79,308 tokens, including 61,440 reasoning tokens. The provider was idle at both endpoints and the completion counter rose from 426 to 431. All [744 frozen files](/home/lain/reports/lain-deepswe-20261225/measured-opening/terminal-hashes.log) matched when the live run ended. The watchdog started at 23:08:12 CET under `lain-test-fa7651bfc50847a798cc3f27d133fe89.service`.

After termination the [replay checker](../experiments/world-search/observatory/deepswe/check_timer.clj) gained support for an unsuccessful opening with no worker grant. It checks the rejected author’s receipt chain and requires the explicit negative outcome. [Fresh evaluators](/home/lain/reports/lain-deepswe-20261225/measured-opening/openings-rebuilt.log) reproduced the five unverified sessions, including 15 scheduled orders and 65 lease events. No model was called during reconstruction.

## Scope of the local work

From the first delegation diagnostic to this run, 16 local *flash* directories account for 122 metered sessions, including 117 that used the model and five controls. The 187 model calls reconcile with the provider counter increase from 244 to 431. Session walls sum to 3 h 57 min 8 s. The sum includes setup, local work and waiting. It excludes time between experiments. There are 119 result files. Three interrupted sessions settled their usage but lack a final result. This inventory excludes separate offline checks and earlier provider tests.

The five-trial request was intended to provide quick feedback from the actual model. Experiments on memory, time limits, worker feedback and planner review expanded the scope beyond that purpose. Repeated variants on local tasks provide no evidence about performance on SWE-bench or DeepSWE. The local series ends here. The next research milestone is a measured, comparable real-task result using the same DDB endpoint. No campaign was launched.

## Question and method

A [separate decision after a failed candidate](2026-12-26-review-decision.md) cost 111–118 s on average. Can the planner instead author a policy during its opening grant and leave the subsequent choices to Lain? Can the same source solve a second problem with no additional inference?

The [fixture](../experiments/world-search/observatory/deepswe/measured_opening.py) gives Flash the current repair, regression examples and three named expressions. It can write arbitrary Lain plans through the installed delegated interface. It chooses the order and concurrency. The first grant alone reaches the provider. The workers use their fixed expressions and submit their own patches. Additional planner invitations consume grants and receive scripted yields. A correction request after an invalid opening also gets the fixture response and cannot call Flash again. The host never evaluates model text as shell or Python. All candidate expressions are predeclared and checked through fixed functions, Git snapshots and clean reapplication.

For case *i* reserve the next case cyclically for transfer. Both are excluded from the three earlier repairs whose measurements reach the planner. The columns hold planner duration, delay from backjump to worker with or without a planner decision, and the earlier fixed plan's proof and wall time in milliseconds. There are no winner labels, patches or prior task text. The planner is free to use or ignore the observations. Timing delivery by itself cannot establish use. Each verified opening is eligible for a fresh offline session on the reserved case with unchanged source. Count every opening and every eligible transfer. Report unresolved sessions, matched timings including planning and settlement, and any changed grants. These comparisons change the author and budget relative to the prior study.

## Controls

[The fixed Lain program](../experiments/world-search/observatory/deepswe/measured_opening.lain) reads the measurements from the opening Situation and again from the board on a later wake. Swapping the two synthetic cost values changed the dispatch after Right failed. [Tool then Late](/home/lain/reports/lain-deepswe-20261225/measured-opening/final/tool) verified at 28.973 s with four grants. [Late first](/home/lain/reports/lain-deepswe-20261225/measured-opening/final/late) verified at 26.134 s with three. The [parallel control](/home/lain/reports/lain-deepswe-20261225/measured-opening/final/parallel) issued all three workers and verified at 27.133 s. The [invalid control](/home/lain/reports/lain-deepswe-20261225/measured-opening/final/invalid) remained unverified at 23.240 s. These check dispatch and verification behavior with scripted replies. The numeric inputs did not delay the tools. [An earlier pair](/home/lain/reports/lain-deepswe-20261225/measured-opening/restore.log) also reconstructed the two orders of candidates in replacement evaluators.

The first Python test pass had one error because a mock session omitted the counted-mode acknowledgement. After correcting that mock, [266 focused tests](/home/lain/reports/lain-deepswe-20261225/measured-opening/final-focused.log) passed. The [child boundary test](/home/lain/reports/lain-deepswe-20261225/measured-opening/codec.log) rejected 16 malformed inputs. No kernel changes.

## Reproduction

The original four-slot Blazux instance was idle at 426 completions. [First request](/home/lain/reports/lain-deepswe-20261225/measured-opening/first.log) used local `qwen3.8-flash-next`, 131,072 context, thinking on, xhigh effort, temperature 1.0, 12,288 generation tokens. Six total grants per session, including fixtures, with a ceiling of 786,432 aggregate tokens. Two hours per owner. The resource watchdog limits are 6,144 MiB and four CPUs. One pass, no retries.

Workspace base `55e2c888b9c5ddcfd344da0d9bb95767b8db8915` plus local work. Runtime `9f8516b3706a2eaa6b1f8816fc4395dc9ff4af16` clean. SHA-256 for the [744-file manifest](/home/lain/reports/lain-deepswe-20261225/measured-opening/flash.sha256) is `7bd0d983e6ce5fd5b90c5f9f6982960aa8dfc9179f7048bae3ad4c2d106cbac4`. SHA-256 for the [source archive](/home/lain/reports/lain-deepswe-20261225/measured-opening/flash.tar.gz) is `90366e5c976833d092b356f75f62879f6e1efa6f2e38dbf5d9c4dab3e2dc5eda`. The [watchdog log](/home/lain/reports/lain-deepswe-20261225/measured-opening/flash.log) and [completion wake](/home/lain/reports/lain-deepswe-20261225/measured-opening/wake.log) are private.
