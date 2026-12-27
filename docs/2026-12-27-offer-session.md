# Reusing a Lain supervisor across search decisions

[The subsequent live consultation](2026-12-27-planner-context.md) gives Flash the current rejection and an installed Lain reference while keeping the opening and worker actions fixed.

**December 27, 14:54 CET. The recorded repair verified at 65.507 s and released all four slots at 65.743 s.** The new profile reused the installed Lain supervisor while the agent's strategy continued in its own isolated world. The [private replay](/home/lain/reports/lain-deepswe-20261225/offer-session-20261227/replay.html) shows the backjump, pause, review, revised source, replacement and proof. This check made zero provider calls.

## Time to feedback

| Controlled repair | [Unsupervised replacement](2026-12-27-portfolio-session.md) | [Guard in evaluator](2026-12-27-portfolio-guard.md) | Reused query |
| --- | ---: | ---: | ---: |
| First planner grant | 19.894 s | 22.064 s | 22.904 s |
| Backjump | 41.054 s | 61.430 s | 44.132 s |
| Backjump to planner context | 8.888 s | 16.786 s | 8.901 s |
| Backjump to replacement context | 11.479 s | 36.337 s | 18.417 s |
| Five scheduling decisions | 30.864 s | 75.331 s | 38.189 s |
| Verification | 55.508 s | 100.755 s | 65.507 s |
| Wall through release | 55.739 s | 100.969 s | 65.743 s |

The earlier guarded check shared the machine with a scheduler check. The new repair ran after its scheduler check. These single observations cannot isolate a causal speedup. Scheduling took 58.1% of the new wall. The replacement order took 8.472 s including 6.971 s in the supervisor. Relative to the first replay the added wall was 10.004 s. The planner received the refutation within 0.013 s of the first replay's delay. The replacement received it 6.938 s later.

[Session audit](/home/lain/reports/lain-deepswe-20261225/offer-session-20261227/handoff/audit.json) · [Journal](/home/lain/reports/lain-deepswe-20261225/offer-session-20261227/handoff/events.jsonl) · [Slot ledger](/home/lain/reports/lain-deepswe-20261225/offer-session-20261227/handoff/leases.jsonl) · [Watchdog receipt](/home/lain/reports/lain-deepswe-20261225/offer-session-20261227/handoff-watchdog.json) · [Comparison](/home/lain/reports/lain-deepswe-20261225/offer-session-20261227/verified.log)

The [fixture](../experiments/world-search/observatory/deepswe/check_milestones.py) provides the opening, commands and submission actions. The archived Flash revision selects one worker from Late and Tool. All three cases selected Late and verified the same patch. Four grants and two revisions used a dry meter with four slots, a nine-grant ceiling, 131,072 context tokens, 12,288 output tokens per call and a 300 s local cap. Sampling did not run. The review was due 60 s after the replacement board sample. Its deadline was clipped to 299,999 ms by the session budget. The separate clock check exercises a full 15-minute interval. Neither check measures how often a fresh planner intervenes in time.

## How the query is installed

The [offline builder](../experiments/world-search/observatory/deepswe/stage_offer.py) installs a separate `monitored` profile in a new sibling tree. It links the [Lain entry](../experiments/world-search/observatory/offer_query.lain) to [existing supervision](../experiments/world-search/observatory/supervision.lain) and the [guard](../experiments/world-search/observatory/guard.lain). The [adapter patch](../experiments/world-search/observatory/deepswe/offer-session.patch) binds a hash-checked installed module. Only the child reads an agent program. The session compiles the installed query once. Its inputs are the public opening and current boards and the validated offer. The query consumes the current timeline with its accepted cursor. Validation runs again before normal version, slot and budget admission. Callback reconstruction replays the author's accepted inputs without recomputing historical supervision. The installed query is a separate network and cannot access private lexical state in the agent world.

The current adapter reserves the numeric supervisor fields and recognizes a native supervised offer by `save-due-ms`. A custom plan may supply its own supervision. Arbitrary custom briefs, overlapping changes beyond the current event window and hard interruption of an already running tool are outside these checks. A stop withdraws grants. A stream may still need settlement. A new source resets the registers. The 15-minute bound applies to each supervised assignment.

A [fresh build](/home/lain/projects/lain-offer-release-20261227/experiments/world-search/observatory/) reproduced the installed module and changed adapter files byte for byte. Switching back to a legacy profile removed the offer binding. All [20 client bindings](/home/lain/reports/lain-deepswe-20261225/offer-session-20261227/monitored-bindings.json) preserved the frozen task pairs, budgets, topology, grader and model settings at the 32,768 output configuration. This was an offline catalog check. No DeepSWE job used the new code. The [projection](/home/lain/reports/lain-deepswe-20261225/offer-session-20261227/projection.log) joined 44 events from 110 records. The [browser checks](/home/lain/reports/lain-deepswe-20261225/offer-session-20261227/browser.log) covered both plans, directed edges, deadlines, pause, proof and timeline at 390 and 1344 pixels. This is a private file replay.

[Source and evidence hashes](/home/lain/reports/lain-deepswe-20261225/offer-session-20261227/sources.sha256) · [Read-only comparison script](/home/lain/reports/lain-deepswe-20261225/offer-session-20261227/verify.sh). All three service receipts show normal exit without interruption. The 731 frozen SCC entries, earlier supervision and portfolio archives and kernel checkout remain unchanged. The [DeepSWE result](2026-12-27-scc-pair.md) is still ungraded.

## Controlled scheduler result and client checkpoint

December 27, 14:52 CET. The [receipt](/home/lain/reports/lain-deepswe-20261225/offer-session-20261227/ledger-watchdog.json) recorded exit zero with no signals. [Nine scheduler decisions](/home/lain/reports/lain-deepswe-20261225/offer-session-20261227/ledger.jsonl) match the [earlier ledger](/home/lain/reports/lain-deepswe-20261225/portfolio-guard-20261227/prefix.jsonl) field for field after excluding timings and the evaluator cache flag. Late was paused at 61 s, resumed at 121 s with its original deadline, then replaced by Tool on refutation at 155 s. The planner sent a hint at 170 s. Tool expired at 1,055 s, 900 s after assignment. At 1,056 s the planner yielded and no wake remained. Both clocks are relative to the original board, with 2,400 s of simulated solve time at the start.

| Nine samples | Guard inside each evaluator | Reused query |
| --- | ---: | ---: |
| Service wall | 442.435 s | 73.258 s |
| Sum of timed decision phases | 236.899 s | 50.327 s |
| Median | 19.625 s | 4.665 s |
| Maximum | 39.265 s | 10.362 s |
| Evaluator processes sampled | 6 | 2 |
| Highest observed child CPU | 97.530 s | 20.380 s |

[Audit](/home/lain/reports/lain-deepswe-20261225/offer-session-20261227/ledger-audit.json) · [CPU samples](/home/lain/reports/lain-deepswe-20261225/offer-session-20261227/ledger.jsonl.cpu). Timed phases add world, bindings, source, result and the new query. Nested timings within result are excluded. The query accounts for 40.940 s of that 50.327 s. The wall also includes JVM startup, query preparation, transport, child replacement, ledger and cleanup. The process count and CPU peaks are observed at query boundaries.

[OpenSession service](/home/lain/reports/lain-deepswe-20261225/offer-session-20261227/handoff.log) `lain-test-0f334a828df54aae82e223a9b77c3b57.service` started at 14:52 CET. Require the previous repair, plan digest, replacement grant, evidence recall, deadline, proof and clean exit on recorded answers. No provider calls.

## Scheduler checkpoint

December 27, 14:51 CET. [Service log](/home/lain/reports/lain-deepswe-20261225/offer-session-20261227/ledger.log) for `lain-test-7cd708738f7c4fd48bdd3719a297c7b0.service`. Require all nine decisions including deadline inheritance during pause, expiry and retirement, a successful receipt and comparison of the accepted plans, briefs, alarms, grants and cancellations. The clock and model responses are scripted. The same 4,096 MiB and three CPUs apply.

## Fixed-proposal result

The [watchdog receipt](/home/lain/reports/lain-deepswe-20261225/offer-session-20261227/direct-watchdog.json) recorded exit zero with no signals. Compilation with library preparation took 3.079 s. The nine calls took 41.137 s in all, with 48.961 s service wall. Each [result](/home/lain/reports/lain-deepswe-20261225/offer-session-20261227/direct.jsonl) matched the corresponding earlier plan, brief, alarm and idle flag. This diagnostic scripts the underlying team and credits, uses simplified readiness and clocks and bypasses admission. No end-to-end speed claim follows.

## Initial checkpoint

December 27, 14:47 CET. [The previous guarded revision](2026-12-27-portfolio-guard.md) preserved worker control but doubled much of the decision time. Its isolated evaluator rebuilt the monitor while restoring older strategy closures. The [first timing probe](/home/lain/reports/lain-deepswe-20261225/offer-session-20261227/timing.clj) supplies the public board and fixed proposal directly to a reusable Lain query. It checks which costs survive without the search continuation. It does not activate workers. [Watchdog log](/home/lain/reports/lain-deepswe-20261225/offer-session-20261227/direct.log) for `lain-test-197df165c2e2436d990ca11c810aaa11.service`. Local staging uses the workspace at `55e2c88` with local work and embedded cells `9f8516b`, a 4,096 MiB memory cap and three CPUs. No provider or benchmark.
