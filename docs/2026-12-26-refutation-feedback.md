# Which candidate failed, and when did another worker learn about it?

The [next control](2026-12-26-selective-review.md) uses the public refutation event to reconsider one assignment. It checks the exact private rejection delivered to the replacement worker.

In the [five live worker pairs](2026-12-26-worker-choices.md), a scripted sibling submitted ten failed candidates. Only one of the 21 Flash prompts included a sibling's archived rejection. That prompt came **after** the repeated edit. Better attribution could have mattered on the last turn. It could not have prevented the repeat through that message.

[Private replay of the saved sessions](/home/lain/reports/lain-deepswe-20261225/refutation-feedback/flash-replay.html) · [Phone view of the miss](/home/lain/reports/lain-deepswe-20261225/refutation-feedback/final-views/journal-19-390.png) · [New scripted controls](/home/lain/reports/lain-deepswe-20261225/refutation-feedback/scoped.html) · [Independent audit](/home/lain/reports/lain-deepswe-20261225/refutation-feedback/scope-audit.log)

## The unverified repair

The [original journal](/home/lain/reports/lain-deepswe-20261225/worker-choices/flash/2/default/events.jsonl) records the following times from the start of the solver. Select **Normalize a label · Schedule first** in the replay. Follow **Peer refutation delivered** to Right's refutation, backjump and failed check.

| Seconds | What happened |
| ---: | --- |
| 29.619 | Tool's first edit returned the correct file. |
| 30.518 | Flash's second context included its own edit result. Right had yet to submit. |
| 38.438 | The public check rejected Right's candidate. |
| 39.181 / 39.195 | DDB backjumped and the goal journal saved the rejection. |
| 39.656 | The harness received the held reply to the second prompt. |
| 40.694 / 40.883 | The worker repeated the edit and received the same result. |
| 42.237 | The third context included both edits and the rejection. |
| 109.181 | Flash used the whole 2,048-token allowance for reasoning and returned no action. |

The old message identified the candidate by digest. Separate timeline data named the source of the event. The prompt did not explicitly join the two in that message. The operator can recover the link from the failed check, backjump and archive, without changing the saved prompt. The audit counts inclusion of the actual message, not every possible clue in the prompt. It cannot establish how the model interpreted those clues. In the other nine sessions the second response submitted the correct candidate.

The [read-only check](/home/lain/reports/lain-deepswe-20261225/refutation-feedback/scope_audit.py) reproduced the [worker audit](/home/lain/reports/lain-deepswe-20261225/refutation-feedback/audit.json) and the separate [generation audit](/home/lain/reports/lain-deepswe-20261225/refutation-feedback/cut-audit.json) as JSON values. The latter [five live pairs](2026-12-26-generation-feedback.md) tested a larger grant after a reasoning-only cutoff. Both policies verified 5/5, and the responsive policy won two pairs. Its mean wall was 120.142 s against 129.065 s steady. Neither live study used the new rejection message. Neither compared against historical Heuristic.

## What changes in a new solve

The [session](../experiments/world-search/observatory/solve_session.py) archives a single readable result containing the candidate ID, submitting worker, subject, reason and scope. The [task adapter](../experiments/world-search/observatory/deepswe/task_adapter.py) reports failure to apply the diff. The [repair fixture](../experiments/world-search/observatory/deepswe/question_control.py) reports a failed regression check. A worker can cite the result under the same reader rules as a command result. A different candidate still requires verification.

The [dialogue port](../experiments/world-search/observatory/dialogue.py) links a duplicate warning to its supporting rejection only if the submitting worker can retrieve it. Withdrawing the premise hides the dependent record. The existing [Lain context policy](../experiments/world-search/observatory/turn.lain) chooses what fits. Neither a grant nor an archive write guarantees delivery. The host supplies observations. No additional policy dictates who works next, forces a retry, or prevents a worker from repeating a shell action.

The [journal tree](../experiments/world-search/observatory/journal_tree.py) binds the receipt to the dispatch that owned the failed check even if the role is subsequently reassigned. [Live projection](../experiments/world-search/observatory/deepswe/observe_pilot.py) and [private replay](../experiments/world-search/observatory/deepswe/journal_replay.py) give it one numbered evidence entry at the original archive time. The [graph](../experiments/world-search/observatory/deepswe/pilot_view.html) links that entry to actual receiving contexts. It keeps private digests, reasons and prompt text out of the projection. Earlier sessions retain their original bytes and show inferred attribution separately.

## Delivery checks with fixed replies

The [scripted controls](../experiments/world-search/observatory/deepswe/policy_rescue.py) use the ordinary OpenSession path and [local transport](../experiments/world-search/observatory/deepswe/agenda_transport.clj). The transport compares exact observations **after** the request header. In the first two cases a missing or mismatched message leaves no matching scripted answer. The auditor separately checks the actual private messages, support order, grants, patch bytes and verified proof. All three controls used four grants including the scripted planner, up to four slots, a 131,072-token context, 256–4,096 generation bounds, synthetic counts and an outer deadline of 180 seconds per solve. No model or official grader ran.

| Scripted case | What had to happen | First proof | Full solver wall |
| --- | --- | ---: | ---: |
| [Duplicate](/home/lain/reports/lain-deepswe-20261225/refutation-feedback/witnessed/prune) | Tool received its own rejection, deliberately resubmitted it, then received the supported duplicate warning before returning a different candidate. Only two checks ran. | 29.049 s | 29.195 s |
| [Replacement](/home/lain/reports/lain-deepswe-20261225/refutation-feedback/witnessed/peer) | Late received Tool's rejection before returning the repair. Right's independent work survived the policy failure. | 28.500 s | 28.595 s |
| [Delayed decision](/home/lain/reports/lain-deepswe-20261225/refutation-feedback/witnessed/late) | The alternate recovered after two cut replies with no failed candidate or spurious rejection. | 32.348 s | 32.447 s |

All three verified with three premises and all twelve leases settled. [Audit](/home/lain/reports/lain-deepswe-20261225/refutation-feedback/witnessed-audit.log) and [log](/home/lain/reports/lain-deepswe-20261225/refutation-feedback/witnessed.log). An [earlier development check](/home/lain/reports/lain-deepswe-20261225/refutation-feedback/control.log) used unconditional replies. Its outcomes are excluded from this table. The scripted choices prove delivery and selective recovery. Whether the attribution helps a real worker choose a better next action remains open.

## Verification and limits

The workspace base was `55e2c88` with local changes and the unchanged runtime was `9f8516b`. [Source hashes](/home/lain/reports/lain-deepswe-20261225/refutation-feedback/checked.sha256) cover 23 relevant files. [215 focused checks](/home/lain/reports/lain-deepswe-20261225/refutation-feedback/focused.log) passed, including [attribution and access tests](../experiments/world-search/observatory/deepswe/test_refutation.py). The first focused pass exposed a test still expecting the old direct archive call. The [adapter assertion](../experiments/world-search/observatory/deepswe/test_command_continuations.py) now checks the worker, digest, failure reason and audience sent through the new method. The full suite was outside this check.

[Browser tests](../experiments/world-search/observatory/deepswe/journal_replay.cjs) covered the [31 prior replay entries](/home/lain/reports/lain-deepswe-20261225/refutation-feedback/final-views.log), [three earlier controls](/home/lain/reports/lain-deepswe-20261225/refutation-feedback/recheck.log) and [three new controls](/home/lain/reports/lain-deepswe-20261225/refutation-feedback/verified.log) at widths 1,344 and 390. To recheck the stored receipts locally from the Observatory directory, use the evaluation environment with `PYTHONPATH=deepswe:.` and run the [read-only check](/home/lain/reports/lain-deepswe-20261225/refutation-feedback/scope_audit.py). No provider calls, benchmark retries, kernel edits or changes to the earlier journals were needed.
