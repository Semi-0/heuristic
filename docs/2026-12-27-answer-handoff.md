# Does a short answer change the next worker action?

December 27, 12:48 CET. **A live Flash planner changed the allocation after a DDB rejection, and the newly dispatched Flash worker produced the verified repair while another worker was still running.** The handoff took 65.073 s from the failed check to the new command. Proof took 93.036 s from session start. Wall through provider release and account closure was 212.522 s.

[Interactive replay with two controls](/home/lain/reports/lain-deepswe-20261225/answer-handoff-20261227/replay.html) · [Live audit](/home/lain/reports/lain-deepswe-20261225/answer-handoff-20261227/live-audit.json) · [Terminal](/home/lain/reports/lain-deepswe-20261225/answer-handoff-20261227/live/terminal.json) · [Watchdog](/home/lain/reports/lain-deepswe-20261225/answer-handoff-20261227/live-watchdog.json) · [Source and result hashes](/home/lain/reports/lain-deepswe-20261225/answer-handoff-20261227/sources.sha256)

| Time from start | Event |
| ---: | --- |
| 25.346 s | Right’s scripted edit failed. DDB removed one supporting assumption at 26.011 s. |
| 27.702 s | The same decision granted Tool and the original planner a turn. |
| 28.032 / 28.372 s | Tool and the planner received the failure. No worker requested a review. |
| 62.183 s | The planner signaled `late` after 33.170 s of provider time. |
| 67.731 s | The continuation granted Late a slot, retaining Tool. The 5.548 s gap includes 5.310 s for the Lain decision. |
| 68.416 s | Late’s actual prompt carried the signal, the planner’s direction and the scoped refutation. |
| 90.419 s | Late launched its command and requested verification. The patch passed at 90.999 s. |
| 93.036 s | Three premises supported the verified solution. The ledger withdrew Tool’s outstanding request. |
| 212.167 s | Tool’s reservation settled 119.131 s after proof. Its reply was discarded at 212.253 s. All four slots returned. |
| 212.522 s | Account closed. The watchdog recorded 212.727 s through service exit. |

The [auditor](../experiments/world-search/observatory/deepswe/audit_answer_handoff.py) reconciled the five grants, recorded prompts, worker evidence, three metered Flash responses, charge records, lease retirement, patch bytes and proof. Two slots were used at peak. Tool overlapped the planner for 33.170 s and Late for 21.017 s. The three calls used 12,716 tokens, including 899 completion tokens for the planner, 578 for Late and 5,597 for Tool. The answer used the installed Lain continuation. The one logged revision was the scripted opening. No new source was needed during the handoff.

The [replay check](../experiments/world-search/observatory/deepswe/check_answer_handoff.clj) restored the accepted continuation before turn 13. It reproduced the logged offer and guidance on the same board. Removing the last event, changing its answer to `tool`, or attributing it to the worker each kept Tool alone. [Proposals](/home/lain/reports/lain-deepswe-20261225/answer-handoff-20261227/intervention.json) · [Evaluator receipt](/home/lain/reports/lain-deepswe-20261225/answer-handoff-20261227/intervention-watchdog.json). These are isolated decisions at fixed clocks. They establish the signal’s effect on allocation. The time a competing strategy would take to verify the repair remains unknown. The [browser checks](/home/lain/reports/lain-deepswe-20261225/answer-handoff-20261227/browser.log) covered all three recorded graphs, their source, signal, evidence and proof nodes, and the unused worker’s retirement.

This is a single local exercise. The initial failure, candidate expressions, incumbent ordering and meaning of each answer are supplied. The live planner and workers chose their own responses. The exercise cannot establish reliability, transfer to open-ended work, physical cancellation, or a matched speedup against Autolith. The separate SCC ledger is unchanged.

## Setup

December 27, 12:42 CET. Two [scripted paths](/home/lain/reports/lain-deepswe-20261225/answer-handoff-20261227/controls.log) started with the existing negative-count repair, fixed commands, a real DDB check and independent verification. The [exercise](../experiments/world-search/observatory/deepswe/answer_handoff.py) uses the [ordinary OpenSession adapter](../experiments/world-search/observatory/deepswe/task_adapter.py). The [test transport](../experiments/world-search/observatory/deepswe/participant_transport.clj) controls which grants use a fixture response. No model command executes as shell text. All edits are from a fixed lookup table in disposable checkouts.

The [Lain plan](../experiments/world-search/observatory/deepswe/answer_handoff.lain) starts Right, whose fixed expression fails, as in the [concurrent review](2026-12-27-concurrent-feedback.md). The incumbent order after rejection is Tool then Late, as in [the earlier review decision exercise](../experiments/world-search/observatory/deepswe/review_decision.lain). Tool is wrong on one example and Late passes. This known order gives the planner an opportunity to help. The earlier saved Flash plan already preferred Late. This exercise cannot show the advisability of review when the incumbent already prefers a passing candidate.

The new [plan:ask-during](../experiments/world-search/observatory/answer_handoff.lain) in the opt-in [answers profile](../experiments/world-search/observatory/portfolios/answers.toml) composes two handoffs with an existing short question. The first handoff starts work at the trigger. When capacity permits, the planner can signal, yield or replace the plan. The second handoff screens post-trigger architect events before applying an author-supplied successor. The [author guide](../experiments/world-search/observatory/answers.txt) describes the interface. All decisions stay in Lain.

With this fixture the signal `late` can offer Late immediately and attach guidance. The signal `tool` keeps the default order. No worker request for help is required. Count the handoff only if the answer changes the offer on the actual board, reaches the worker and results in a command. Distinguish that from a fallback after another rejection. Check proof, outstanding requests and release separately. A verified patch alone does not demonstrate a useful planner decision.

[Input pins](/home/lain/reports/lain-deepswe-20261225/answer-handoff-20261227/launch.sha256). Workspace base `55e2c888b9c5ddcfd344da0d9bb95767b8db8915` with local work and embedded cells `9f8516b3706a2eaa6b1f8816fc4395dc9ff4af16`. Four slots, nine possible grants, 90 s planner limit, 180 s per scripted session with character-counted fixture replies. The local watchdog allows 4,096 MiB and three CPUs. No SCC or Autolith assignment.

## Scripted controls and live checkpoint

Both scripted paths reached the same independently verified patch after checking Right, Tool and Late. The two rejections each removed one support. Late received its grant **before** the planner’s answer in both sessions. DDB and the incumbent continuation caused the grant. These are controls for fallback without an answer, even though a later observation carried a brief in the first session.

| Scripted signal | Grant to Late | Signal | Proof | Close |
| --- | ---: | ---: | ---: | ---: |
| [late](/home/lain/reports/lain-deepswe-20261225/answer-handoff-20261227/late/terminal.json) | 32.841 s | 33.730 s | 41.536 s | 41.771 s |
| [tool](/home/lain/reports/lain-deepswe-20261225/answer-handoff-20261227/tool/terminal.json) | 33.00 s | 33.921 s | 41.440 s | 41.660 s |

[Watchdog receipt](/home/lain/reports/lain-deepswe-20261225/answer-handoff-20261227/controls-watchdog.json). Both used the same two scripted workers after the initial rejection. There was no injected delay.

December 27, 12:44 CET. [One local Flash session](/home/lain/reports/lain-deepswe-20261225/answer-handoff-20261227/live.log) started with the same opening, the normal short question, one possible live review and up to two model turns per replacement worker. Only the scripted opening, initial rejected branch and any terminal leave responses are fixtures. The model is qwen3.8-flash-next at temperature 1, thinking on with xhigh effort, 131,072 context tokens and 12,288 completion tokens per call including reasoning, with a 1,179,648-token ceiling. The 7,200 s enclosing session limit is separate from the 90 s planner limit. Model service resources are separate from the watchdog. No benchmark or retry.
