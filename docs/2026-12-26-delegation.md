# Recursive journals and timed handoffs

[Selective review](2026-12-26-selective-review.md) adds an optional early trigger and corrects deadline accounting for later runs. The original measurements below used the earlier timer.

Follow-up on December 26. [Finding evidence after compaction](2026-12-26-journal-index.md) asks Flash to choose an earlier record without supplying the ID. It uses two calls per arm and a different prompt budget. Keep the two sets of timings separate.

December 26, 2026. **Flash recovered the missing module in 5/5 handoffs when a Lain plan requested the earlier observation.** Without that request, the usual compacted view showed only the packaging success. Flash correctly abstained in all five cases, leaving the module unidentified. This is a test of retrieving a known reference. It leaves autonomous selection, task resolution and speed versus Heuristic open.

[Private audit](/home/lain/reports/lain-deepswe-20261225/delegation/audit.json) · [Ten terminal receipts](/home/lain/reports/lain-deepswe-20261225/delegation/flash/terminal.json) · [Audit code](../experiments/world-search/observatory/deepswe/audit_recall.py) · [Stopped SCC baseline](2026-12-26-open-blazux.md#stopped-by-request)

## Five matched pairs on local Blazux

The [probe](../experiments/world-search/observatory/deepswe/recall_control.py) supplies two synthetic records from a prior worker. The first is a build diagnostic with a fresh random module name. The second reports packaging success. The counted prompt fits one. The same worker task, two records, model, budgets and prior plan run in both arms. The intervention changes the plan's requested references from empty to `turn-1`. Each arm starts a fresh session. The pair order alternates, starting with the default. No model-selected command was executed. There was no planning call, review model, retry, task dataset, evaluator or official grade.

| Pair | First arm | Default wall | Recall wall | Default answer | Recall answer |
|---|---|---:|---:|---|---|
| 1 | Default | 27.817 s | 23.491 s | Unknown | Correct |
| 2 | Recall | 48.389 s | 27.170 s | Unknown | Correct |
| 3 | Default | 32.201 s | 21.738 s | Unknown | Correct |
| 4 | Recall | 26.519 s | 20.009 s | Unknown | Correct |
| 5 | Default | 27.619 s | 19.811 s | Unknown | Correct |

| Measurement | Default | Recall |
|---|---:|---:|
| Useful handoffs | 0/5 | 5/5 |
| Mean wall through settlement | 32.509 s | 22.444 s |
| Median wall | 27.817 s | 21.738 s |
| Range | 26.519–48.389 s | 19.811–27.170 s |
| Mean time to reply, from session start | 32.297 s | 22.226 s |
| Mean time spent holding a provider reservation | 15.643 s | 5.803 s |
| Mean wall outside the reservation | 16.865 s | 16.641 s |
| Mean runtime startup / allocation / context | 6.104 / 2.800 / 1.087 s | 5.811 / 2.810 / 1.240 s |
| Total tokens / completion tokens | 18,833 / 2,458 | 17,354 / 914 |

The time difference is mostly in model service. Setup and context measurements are components of the arm wall and must not be added again. The default arm spent more time deciding that information was missing. There are zero matched successes. A 10.065-second difference in mean wall does not estimate a repair speedup. Five random names exercise one constructed case. It does not show that the model will request the right evidence itself or that all context benefits from pinning.

The [watchdog log](/home/lain/reports/lain-deepswe-20261225/delegation/flash.log) for `lain-test-7fd14186a6294b258b63fb95191549c0.service` shows exit 0, 274.960 s service wall and 1.1 GiB peak memory. Launch was 13:44:51 CET. Blazux was idle before and after, with 244 → 254 completed requests. The audit independently replayed every raw stream, matched the selected observation bytes to the private journal, checked answer and usage against model traces, and reconciled leases, store ownership, meters and release. All ten calls settled. The original stopped trial remains ungraded.

Model `qwen3.8-flash-next`, temperature 1, thinking enabled, xhigh, 131,072 model context, 32,768 shared reasoning and output cap. Deliberately restricted worker context of 37,068 including the completion reserve leaves 4,300 prompt tokens. One granted turn per arm, four available slots, an outer 7,200 s ceiling per arm and a 120 s assignment estimate. Each answer arrived before the estimate. The single-turn probe does not exercise deadline cancellation. The watchdog ceiling was four CPUs and 6 GiB.

## Recursive storage and access

A [journal](../experiments/world-search/observatory/journal_tree.py) has the same fields for the root and every descendant. Its parent and dispatch IDs give provenance. It holds ordered event IDs, evidence IDs and child journal IDs. A role can have several assignments. A late reply or retirement is attributed to the issuing lease. Role-local `after` chains stay intact. The journal index reconstructs these links from accepted orders, direct starts and review origins. It does not infer a delegation from the preceding speaker.

The [solve boundary](../experiments/world-search/observatory/solve_session.py) saves each accepted memory entry under its content digest and records the digest with the archive receipt. [DDB](../experiments/world-search/observatory/deepswe/task_adapter.py) enables this storage for its counted solve. The original IDs, support IDs, reader grants, tool exits and text survive projection. The stored text is the observation accepted by the session, which can already be an excerpt. This does not restore unretained shell bytes. Files remain private. A digest detects altered payloads against the journal, which is itself trusted.

The [worker interface](../experiments/world-search/observatory/dialogue.py) lists the latest eight visible IDs and a count. An agent can page the index using `{"action":"inspect","output":"history","stream":"memory","offset":0}` and read a visible observation by substituting its ID for `history`. The current worker's reader identity comes from the grant. Missing and private keys produce the same diagnostic. Pages depend on their sources. Withdrawal removes an entry and its dependents from active recall while keeping historical records for audit. Visibility follows existing roles across assignments. Parentage never grants another role's private access.

A trusted local operator can use `History(path).walk()`, `history.recall(node, key)` and `history.turns(node)` after shutdown. The last joins private model prompts and delivered replies to request IDs. It is unavailable to model actions. No memory payload or transcript was added to the website. Reopening an archive does not restart a live interpreter.

The [read-only reconstruction](/home/lain/reports/lain-deepswe-20261225/delegation/history.log) of the cancelled SCC run found 1,767 events and 102 requests. It matched 99 delivered replies and the three unanswered requests on left, right and tool. The original journal SHA-256 remains `6843e3cfbac9db6d7329f3409ca3339d0477be17b6ca7d90833f8293128f8ddc`. Older journals have no new durable entry files. Their prompts can recover what each worker actually saw, with no fabricated memory for unobserved evidence.

## Timed Lain composition

The closed type is a plan with an opening network and a continuation. A plain `(plan:team (data:vector "left"))` chooses a team. The [delegation library](../experiments/world-search/observatory/delegation.lain) adds the following combinations.

| Operation | Contract |
|---|---|
| `delegation:job(board, id, worker, estimate-ms, milestone)` | Build an assignment using the sampled task clock, clipped to the remaining task budget. |
| `plan:delegate(jobs, seed, remember, review)` | Return a plan. Fold fresh public rows with `remember(state, rows, board)`. On expiry call `review(expired, state, board)` for replacements. |
| `plan:recall(refs, plan)` | Return a plan with advisory context pins, preserving the timed continuation. The outer request sets the recall field. |

As with the painter operations in SICP §2.2.4, the combination accepts an object that can be used again in the same position. As in §1.3, the caller supplies the procedures for retaining evidence and revising work. The state can remain a live Lain network. Only bounded offers, clocks and evidence cross the boundary. The reader still checks access. The [manifest](../experiments/world-search/observatory/portfolios/delegated.toml) and [author instructions](../experiments/world-search/observatory/deepswe/delegated_prompt.txt) reuse the ordinary OpenSession endpoint. No kernel changes.

A minimal rewrite keeps the original worker, adds a time limit and makes the older reference available.

```clojure
(define scout (delegation:job strategy:observations "measure" "left" 10000 "Read the input"))
(define keep-value (network [state rows b] state))
(define stop-here (network [expired state b] (data:vector)))
(define timed-scout (plan:delegate (data:vector scout) false keep-value stop-here))
(define plan (plan:recall (data:vector "turn-1") timed-scout))
```

[Clock checks](../experiments/world-search/observatory/deepswe/check_delegation.clj) on [recorded boards](/home/lain/reports/lain-deepswe-20261225/delegation/final2/check.log) exercise the laws. A repeated observation cannot renew a deadline. At 3 and 4 seconds a 10-second job had 7 and 6 seconds left. At 10 seconds a second 25-second job kept its original due time and 15 seconds of remaining work. An expiry without a new report still chose the recovery branch. A 1.2-second remaining budget clipped a longer estimate. Missing, zero and negative estimates, repeated IDs and roles, and unknown workers failed to produce valid grants. A recall wrapper preserved the replacement job and also worked on a plain team.

## Scripted controls and limits

The [controls](../experiments/world-search/observatory/deepswe/delegation_control.py) use disposable Git repositories, fixed local actions and synthetic model replies. The verifier applied the submitted patch to a clean copy and checked that only `result.txt` changed and the product was 42. Every row ended verified. These timings include interpreter startup, policy, verification and release. They are functional controls with different actions and some concurrent offline checks.

| Path | Model grants | First evidence | Verified | Wall | Orders, total time |
|---|---:|---:|---:|---:|---:|
| Shared handoff | 5 | 19.150 s | 41.166 s | 42.272 s | 5, 14.338 s |
| Private, replacement probes independently | 7 | 19.241 s | 43.844 s | 44.061 s | 7, 14.615 s |
| Worker delegates to another worker | 6 | 19.535 s | 33.892 s | 34.042 s | 6, 11.961 s |

The [timeline](/home/lain/reports/lain-deepswe-20261225/delegation/timeline.log) shows a due time of 26.334 s in the shared case. The timer arrived at 28.579 s, the replacement grant at 32.905 s and the original inference retired at 42.165 s. A successful shared observation let the replacement avoid a second probe. When private, the same lookup failed at 31.292 s and the replacement had to measure again. In the nested case the actual chain was goal → architect → left → right. Right read the original entry at 25.726 s. The [independent replay](/home/lain/reports/lain-deepswe-20261225/delegation/controls/replay.log) rebuilt continuations and checked all 18 orders and 62 lease ledger rows.

These deadlines wake the policy. They do not enforce a hard physical interrupt. The policy clips jobs against task time. A fresh worker-authored plan can still change its own limits. It does not automatically inherit every intermediate ancestor's earlier deadline. Direct command starts and arbitrary policies can bypass the timed constructor. A timeout alone supplies no DDB contradiction. The tests do not establish safe cancellation of arbitrary shell work, automatic recovery of a suspended process, automatic evidence ranking, or a full recursive self-improvement loop. The next comparison should let the orchestrator locate the relevant record without a supplied ID and test competing evidence, withheld records, stale supports and real overlapping work.

## Reproduction and corrections

The worktree was based on Heuristic `55e2c88` plus local work and runtime `9f8516b`. [The 597-file live manifest](/home/lain/reports/lain-deepswe-20261225/delegation/flash.sha256) has SHA-256 `77a9818828cb2644b6c7c534495e721451920e6abdb26486b453b56370383324`. Its [private source snapshot](/home/lain/reports/lain-deepswe-20261225/delegation/flash.tar.gz) preserves the exact probe code. The [audit](../experiments/world-search/observatory/deepswe/audit_recall.py) uses the existing stream, message and provider supply checks without new inference.

Early scripted plans failed to resolve a selected branch and an expiry wake. A dry probe also collided with the existing name `job`. Those failures preceded live inference. Selecting callable branches and folding only admitted rows fixed the continuation. After the live probes, a retraction fixture exposed missing optional storage on a partial client. A general recall wrapper also needed an explicit default when an offer had no brief. The final code adds private transcript lookup, the missing-brief fix and a fallback for an oversized advisory projection while its grant is still pending. [285 offline tests](/home/lain/reports/lain-deepswe-20261225/delegation/final/python.log) passed, including [reader and ancestry checks](../experiments/world-search/observatory/deepswe/test_journal_tree.py). The live figures belong to the frozen version. A [final scripted projection](/home/lain/reports/lain-deepswe-20261225/delegation/dev/dry3.log) reproduced both evidence choices. No further Flash calls were made for these later changes.
