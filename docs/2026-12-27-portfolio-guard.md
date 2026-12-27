# Keeping planner control across a strategy revision

[Follow-up with an installed query](2026-12-27-offer-session.md) preserved the accepted decisions and reduced measured wall on the same recorded revision. The measurements below describe the earlier evaluator.

**December 27, 14:44 CET. The guarded profile passed the client handoff and all nine controlled scheduling decisions.** The [client replay](/home/lain/reports/lain-deepswe-20261225/portfolio-guard-20261227/replay.html) verified the local patch in 100.755 s with the replacement's review and deadline in force. This was slower than the earlier unguarded revision. The separate [clock audit](/home/lain/reports/lain-deepswe-20261225/portfolio-guard-20261227/prefix-audit.json) confirms that the planner kept control on another change of worker. These are offline checks with no fresh inference or benchmark grade.

## Control across evaluator replacement

[Scheduled decisions](/home/lain/reports/lain-deepswe-20261225/portfolio-guard-20261227/prefix.jsonl) · [Per-process CPU readings](/home/lain/reports/lain-deepswe-20261225/portfolio-guard-20261227/prefix.jsonl.cpu) · [Service log](/home/lain/reports/lain-deepswe-20261225/portfolio-guard-20261227/prefix.log) · [Terminal receipt](/home/lain/reports/lain-deepswe-20261225/portfolio-guard-20261227/prefix-watchdog.json) · [Source and evidence hashes](/home/lain/reports/lain-deepswe-20261225/portfolio-guard-20261227/sources.sha256)

The scheduler starts on the actual revision board at 50,866 ms of solve time. The table uses an elapsed clock relative to that board. It extends the available simulated solve time to 2,400 s. The recorded answer proposes Late or Tool, one at a time. Subsequent observations and planner signals are controlled inputs. The fixture uses the real admission and retirement path with local queues.

| Relative time | Accepted decision |
| ---: | --- |
| 0 s | Late alone gets a turn, due at 900 s |
| 60, 61 s | The scheduler requests review. The planner pauses Late and the old turn retires |
| 120, 121 s | A fresh evaluator sees Late paused. The planner resumes it with the original 900 s deadline |
| 155 s | A refutation advances the scan. Tool and the planner receive concurrent grants. Tool is due at 1,055 s |
| 170 s | The restored continuation carries the planner's instruction to share partial evidence on Tool's task board, without another grant |
| 1,055 s | Tool expires. Its pending request is withdrawn and only the planner gets a grant |
| 1,056 s | Yield closes the team without new credits, grants or alarms |

The [audit code](../experiments/world-search/observatory/deepswe/guard_evidence.py) checked the original program digest, the nine decisions, seven grants, the two withdrawals, and numeric state transfer through the actual Python port. The final message was present in the task state. This fixture does not establish that a live worker read it mid-generation.

**Performance remains limiting.** Service wall was 442.435 s with 507.182 CPU seconds, including the controller. Six isolated child processes served the nine decisions. Median measured evaluation was 19.625 s. The maximum was 39.265 s. The evaluation phases totaled 236.899 s. The remaining 205.536 s include JVM launches, cold restoration, admission and shutdown. Individual process readings peaked at 97.530 of 100 CPU seconds. A longer history or slower evaluator can still fail within these limits. Timers use the sampled clock. Actual withdrawal can lag the deadline by the time required for a decision, and physical release can take longer. The next performance question is whether restoring the accepted search continuation can avoid re-evaluating old supervision decisions while preserving their effects and evidence. No matched speed result is available.

The [latest reproducible staged tree](/home/lain/projects/lain-guard-prefix-20261227/experiments/world-search/observatory/) includes the final cache changes. The previous workspace and live solver remain unchanged at their pinned paths. All 731 SCC digests and both local Flash manifests still match. No kernel changes, new campaigns, commits or pushes.

## Verified local repair

[Private goal graph](/home/lain/reports/lain-deepswe-20261225/portfolio-guard-20261227/replay.html) · [Audit](/home/lain/reports/lain-deepswe-20261225/portfolio-guard-20261227/handoff/audit.json) · [Task journal](/home/lain/reports/lain-deepswe-20261225/portfolio-guard-20261227/handoff/events.jsonl) · [Grants](/home/lain/reports/lain-deepswe-20261225/portfolio-guard-20261227/handoff/leases.jsonl) · [Watchdog](/home/lain/reports/lain-deepswe-20261225/portfolio-guard-20261227/handoff-watchdog.json)

The fixed opening selected Right with a three-minute step while Tool stayed idle. The first independent check failed. DDB retained the rejection and Right paused. The planner received the evidence and revised with its archived response. Late received the same scoped rejection and the revised program's identity. It submitted the same independently verified patch as the earlier replay. The accepted replacement order now has a 60,000 ms review and a deadline of 299,999 ms, bounded by the local session's remaining time. It did not need a second review before proof. Four grants, two plan installations, no new provider calls. The service exited 0 after 101.180 s with no interruption.

| Measure | [Original replay](2026-12-27-portfolio-session.md) | Guarded replay |
| --- | ---: | ---: |
| First planner grant | 19.894 s | 22.064 s |
| Backjump | 41.054 s | 61.430 s |
| Backjump to planner context | 8.888 s | 16.786 s |
| Backjump to replacement context | 11.479 s | 36.337 s |
| First proof | 55.508 s | 100.755 s |
| Wall through release | 55.739 s | 100.969 s |
| Five scheduling decisions | 30.864 s | 75.331 s |
| Scheduling fraction | 55.4% | 74.6% |

Of 45.230 additional seconds, 44.467 were in the measured order intervals. Both replays used the same saved planner text, patch, fixed world and local budget. This is a measured regression in this fixture. It does not isolate a causal cost of the new code because the guarded session ran concurrently with the scheduler check. The [projection](/home/lain/reports/lain-deepswe-20261225/portfolio-guard-20261227/projection.log) joined 44 events from 110 records. [Browser checks](/home/lain/reports/lain-deepswe-20261225/portfolio-guard-20261227/browser.log) covered both plans, the paused state, the replacement deadline, directed edges, proof and timeline at 390 and 1344 pixels.

## Endpoint check

The [OpenSession check](/home/lain/reports/lain-deepswe-20261225/portfolio-guard-20261227/handoff.log) started at 14:37 CET under `lain-test-90913dd977ae40ed9b45bbae84d09895.service`. It overlaps the isolated-clock check in a separate process. Both have a 4,096 MiB and three-CPU watchdog. The [client fixture](../experiments/world-search/observatory/deepswe/check_guarded_session.py) uses the same archived response, workspace commands, dry meter, four slots, nine grants, 131,072 context tokens, 12,288 output ceiling and 300 s local cap as its predecessor. It requires the same repair, real DDB evidence delivered to the planner and replacement, and an active deadline with a review alarm on the revised plan. All replies are fixed. Timings include interpreter startup and possible contention. The latest [fresh-build tests](/home/lain/reports/lain-deepswe-20261225/portfolio-guard-20261227/prefix-tests.log) cover the updated cache patch.

## First worker transfer and reconstruction failure

After three decisions, the [child ledger](/home/lain/reports/lain-deepswe-20261225/portfolio-guard-20261227/reclaim.jsonl.cpu) shows a new process. [Decision four](/home/lain/reports/lain-deepswe-20261225/portfolio-guard-20261227/reclaim.jsonl) still saw Late paused. The resume preserved due time 950,866 ms. At relative time 155,000 ms a refutation caused a fresh continuation and simultaneous grants to the planner and Tool, with no second grant to Late. That decision took 31.001 s of evaluation in addition to preparation. The next cold initialization attempted to reconstruct the opening and the changed callback in one query. It ended at the query deadline. The [watchdog receipt](/home/lain/reports/lain-deepswe-20261225/portfolio-guard-20261227/reclaim-watchdog.json) recorded exit 1 after the test failed. The [first cache patch](/home/lain/reports/lain-deepswe-20261225/portfolio-guard-20261227/reclaim.patch) remains available.

The [sequential reconstruction](/home/lain/reports/lain-deepswe-20261225/portfolio-guard-20261227/prefix.log) under `lain-test-417041e9a75c4b6da96851872c292623.service` keeps the same child CPU and query caps. It reconstructs the original plan, then each accepted callback using the old input and its actual prefix. Only the current decision may be submitted. No historical credit, worker action or inference is repeated. The [new clean build](/home/lain/projects/lain-guard-prefix-20261227/experiments/world-search/observatory/) matched the staged files, generated the archived input and passed the same 23 Python tests.

## How supervision composes

A plan supplies an opening network from a board to an offer and a continuation from rows and a board to a response. An offer transformation consumes rows, the current board and an offer, then returns an offer. This follows the higher-order composition in SICP §1.3 and SDF §2.1. The [existing mapping combinator](../experiments/world-search/observatory/route.lain) maps both the first offer and subsequent offers, including a new lexical continuation. The [Lain guard](../experiments/world-search/observatory/guard.lain) uses the [existing milestone clock and edits](../experiments/world-search/observatory/supervision.lain).

- The agent selects the proposed worker team and credit order. The guard intersects it with the current permissions. Only a planner review may add a new credit. A native supervised offer keeps its original task table.
- Each worker gets at most 900,000 ms on first selection within this policy. The remaining solve budget bounds that deadline. An in-flight operation contributes its observed age. Returning to an earlier worker keeps its clock. A pause is sticky, a resume keeps the original deadline, a focus signal starts a new five-minute assignment, and a stop is final for this plan.
- The planner can act on feedback or the one-minute review cadence, subject to physical slots. Its response window is two minutes. A worker signal cannot impersonate the planner. A refutation can advance the agent's own scan while the same guard continues to monitor its successor.
- An [observation port change](../experiments/world-search/observatory/deepswe/guard-registers.patch) preserves numeric columns after an accepted continuation change as well as a resampling decision. A new source still starts with fresh registers. Network closures, edits and selection stay in Lain.

The original declaration read its two ports from `plan` directly. The staged entry keeps the agent's text identical and uses the following composition.

```clojure
(define guard:program (plan:map-offers guard:policy plan))
(define accepted ((data:get guard:program :open) strategy:observations))
(define wake-on (data:vector))
(define on-wake (data:get guard:program :resume))
```

A worker outside the selected team being granted a turn would falsify the membership rule. A later due time after resume would falsify the deadline rule. The check also requires the rejected candidate to give way to a different worker on a fresh continuation and requires a final yield to end monitoring without another alarm.

## Offline reconstruction

[The builder](../experiments/world-search/observatory/deepswe/stage_guard.py) works on a new sibling of the frozen workspace. It packs only installed Lain modules at known top-level boundaries and preserves the agent input as a separate declaration. The resulting library occupies 28,417 of 32,768 UTF-16 code units. The [agent guide](../experiments/world-search/observatory/guarded.txt) describes the default signals, periodic reviews and optional custom supervision.

From the workspace root with the archived local files in place, the following commands construct a new candidate and reproduce the recorded input without starting a solver. The destination must be fresh. The [checked build](/home/lain/projects/lain-guard-release-20261227/experiments/world-search/observatory/) already exists separately.

```bash
set -euo pipefail
umask 077
python=/home/lain/.local/opt/harbor-eval/bin/python3
obs=experiments/world-search/observatory
stage=../lain-guard-review
"$python" -B "$obs/deepswe/stage_guard.py" "$stage"
cd "$stage/$obs/deepswe"
export PYTHONPATH=.:..
"$python" -B guard_evidence.py prepare \
  /home/lain/reports/lain-deepswe-20261225/portfolio-session-20261227/handoff ./probe.json
```

The [23 focused Python tests](/home/lain/reports/lain-deepswe-20261225/portfolio-guard-20261227/release-tests.log) passed. The [offline task bindings](/home/lain/reports/lain-deepswe-20261225/portfolio-guard-20261227/guarded-bindings.json) match the ten frozen pairs and both arm orders. Only assembly and policy settings differ in the [catalogue](/home/lain/reports/lain-deepswe-20261225/portfolio-guard-20261227/guarded-catalog.json). The catalogue specifies qwen3.8-flash-next with thinking on, xhigh effort, temperature 1, 131,072 context tokens, 32,768 output tokens per call, 512 calls, four slots, 67,108,864 aggregate tokens, a two-hour checkpoint, a three-hour assignment and a separate 30-minute verifier budget. No model was sampled by these checks.

The compact default reserves the offer brief for task state and review instructions. An author who needs a custom vocabulary can provide the full milestone supervisor. This is a cooperative policy interface. It does not sandbox malicious supervision claims, guarantee immediate release of an already running call or prevent an explicit new declaration from defining different task boundaries. The bindings alone do not prove a benchmark result.

## Resource boundary

The [child measurements](/home/lain/reports/lain-deepswe-20261225/portfolio-guard-20261227/cpu.jsonl.cpu) reached 29.48, 48.91, 67.15 and 84.34 cumulative CPU seconds. Exit 137 interrupted the fifth decision instead of the sixth. The [watchdog receipt](/home/lain/reports/lain-deepswe-20261225/portfolio-guard-20261227/cpu-watchdog.json) recorded no supervisor interruption. A 100-second child limit is consistent with the shifted failure and 98.700 s service wall. Exit 137 alone does not identify a signal sender.

The [staged isolation patch](../experiments/world-search/observatory/deepswe/guard-cache.patch) declines cache reuse when a child or its launcher has spent 55 CPU seconds. The 100 CPU-second process limit, 45-second per-query limit and eight-use maximum remain. On a cold continuation it first restores the accepted declaration and earlier wakes through the existing restore-only operation. Only the subsequent query gets the current board. Both operations consume session time. The resource threshold is conservative for one CPU and cannot guarantee completion for a multithreaded query. [The same clock sequence](/home/lain/reports/lain-deepswe-20261225/portfolio-guard-20261227/reclaim.log) started with `lain-test-af7c00365be54f2388dc12f6cc449768.service`.

## Child diagnostics

The [named bindings](/home/lain/reports/lain-deepswe-20261225/portfolio-guard-20261227/bindings.jsonl) did not materially reduce cost and the [child failed again](/home/lain/reports/lain-deepswe-20261225/portfolio-guard-20261227/bindings-watchdog.json) on the sixth decision. The [instrumented fixture](/home/lain/reports/lain-deepswe-20261225/portfolio-guard-20261227/cpu.log) under `lain-test-56ede0113ffc4ac5bf541347bf839da7.service` records cumulative process CPU time after each query and the exit value if the child has terminated. This observer is not on the solver path.

## Component timing

[Separate component readings](/home/lain/reports/lain-deepswe-20261225/portfolio-guard-20261227/profile.jsonl) cover the opening and one timer, under one process and with the warmed compiler shared. Reading seconds from the non-overlapping world, bindings, source and result phases gives these single observations.

| Diagnostic version | Opening | Wake |
| --- | ---: | ---: |
| Recorded strategy alone | 6.023 | 1.096 |
| Listener, fixed team, no offer intersection | 12.524 | 15.518 |
| Listener, dynamic membership, no offer intersection | 13.186 | 14.603 |
| Listener, fixed team, offer intersection | 13.117 | Failed |

The last observation failed inside the child even though the [diagnostic process](/home/lain/reports/lain-deepswe-20261225/portfolio-guard-20261227/profile-watchdog.json) exited normally. The small differences between individual timings cannot establish precise component costs. The slow wake persisted with both transformations removed. [Named bindings](/home/lain/reports/lain-deepswe-20261225/portfolio-guard-20261227/bindings.log) keep the listener's inputs independent of one large captured closure. The check started under `lain-test-55faca7b385d4017a721f3c9fc3fa5d8.service`.

## Disentangling the cost

The [split test](/home/lain/reports/lain-deepswe-20261225/portfolio-guard-20261227/split.jsonl) admitted five steps in 16.940, 17.972, 17.088, 15.841 and 16.408 evaluator seconds. The [watchdog](/home/lain/reports/lain-deepswe-20261225/portfolio-guard-20261227/split-watchdog.json) recorded exit 1 during the same change, with no error from the underlying Lain network. A [diagnostic](/home/lain/reports/lain-deepswe-20261225/portfolio-guard-20261227/profile.clj) now compares the same archived board and source on the same isolated evaluator, first alone, then with the listener and with each additional transformation. Only this diagnostic fixes the selected role for single-component timing. Unit `lain-test-5f3bb19179794fbf97e71b0c49581105.service` is separate from the acceptance test.

## Separate inputs

The [listener change](/home/lain/reports/lain-deepswe-20261225/portfolio-guard-20261227/listener-watchdog.json) still left the first result unresolved. [The next check](/home/lain/reports/lain-deepswe-20261225/portfolio-guard-20261227/split.log) binds the proposed team directly and separates the opening network from the later poll on the unmodified board. Unit `lain-test-7cb68454677c49d59bb70815d8ea47e9.service` uses the same limits and checks.

## Listener binding

The [first shared declaration](/home/lain/reports/lain-deepswe-20261225/portfolio-guard-20261227/shared-watchdog.json) failed with an unresolved plan before admission. [The next declaration](/home/lain/reports/lain-deepswe-20261225/portfolio-guard-20261227/listener.log) keeps the wrapper fixed, chooses the action on an offer instead of choosing between two compound plan records, and uses an explicit board binding. It started with `lain-test-70087eddd0cc4978aa7f188e00f28913.service`.

## Cost of rebuilding the listener

The [indexed test](/home/lain/reports/lain-deepswe-20261225/portfolio-guard-20261227/indexed.jsonl) reached five admissions. It started Late, admitted two reviews, withdrew the paused turn and resumed Late with its original deadline. The [watchdog](/home/lain/reports/lain-deepswe-20261225/portfolio-guard-20261227/indexed-watchdog.json) recorded exit 1 during the following transition. The first five evaluation phases totaled 86.293 s. The child has a 100 CPU-second lifetime limit. The isolated channel reported a failure without a child exit reason, so exhaustion is plausible and unconfirmed.

The [shared listener](/home/lain/reports/lain-deepswe-20261225/portfolio-guard-20261227/shared.log) receives the selected team as late-bound board data and keeps the original eight-use pool and time limits. It started in `lain-test-3e76aee0551b492cbd1a7912d57e69e3.service`.

## First grant and failed review

The [recursive version](/home/lain/reports/lain-deepswe-20261225/portfolio-guard-20261227/recursive.lain) scheduled only Late on the first board with a 60-second review and due time 950,866 ms. The [first wake failed](/home/lain/reports/lain-deepswe-20261225/portfolio-guard-20261227/elapsed-watchdog.json) after 45 seconds in the isolated evaluator. Total service runtime was 78.865 s. This check did not establish control after the initial grant. The [next version](/home/lain/reports/lain-deepswe-20261225/portfolio-guard-20261227/indexed.log) reuses the same tasks when membership is unchanged and selects per-role edits on demand in place of a recursive full rebuild. Unit `lain-test-14032ee6565142639b981030aa97450d.service` keeps the same limits.

## Preserving elapsed time

The [dependency-corrected launcher](/home/lain/reports/lain-deepswe-20261225/portfolio-guard-20261227/ledger-watchdog.json) failed to supply the sandbox's source root. The [next invocation](/home/lain/reports/lain-deepswe-20261225/portfolio-guard-20261227/controlled-watchdog.json) reached the isolated evaluator, which correctly rejected elapsed time zero with 6,543 ms of prior work. Neither run issued a grant. The [adjusted fixture](/home/lain/reports/lain-deepswe-20261225/portfolio-guard-20261227/elapsed.log) under `lain-test-4279a2c891084a86b10863929adebd50.service` keeps the original elapsed time of 50,866 ms. It allows enough remaining simulated time to cross a full 15-minute deadline and to observe closure.

## Launcher correction

The [initial watchdog receipt](/home/lain/reports/lain-deepswe-20261225/portfolio-guard-20261227/clock-watchdog.json) recorded exit 1. The test stopped during Clojure imports because the plain world alias lacked `org.clojure/data.json`. The [scheduler check](/home/lain/reports/lain-deepswe-20261225/portfolio-guard-20261227/ledger.log) under `lain-test-f04e79959e1b4a21b547d5a353864db0.service` uses the dependencies of the existing fixture bridge.

## Initial checkpoint

December 27, 14:15 CET. The [first scheduler check](/home/lain/reports/lain-deepswe-20261225/portfolio-guard-20261227/clock.log) started with controlled clocks and replies. It uses the [same Flash revision](2026-12-27-portfolio-session.md) that previously dropped the supervisory callback. The [test](../experiments/world-search/observatory/deepswe/check_guard.clj) requires the same worker selection, one-minute reviews, pause and resume without extending the deadline, a new worker on rejection, a planner reply after the decision changes, expiry and idle closure.

The [source tree](/home/lain/projects/lain-portfolio-guard-20261227/experiments/world-search/observatory/) is a separate copy of the staged client on workspace `55e2c88` with local work and embedded cells `9f8516b`. The real scheduler has four slots and 32 available grants. Its transport uses local queues. Watchdog `lain-test-6626770f53924e70bd74c92b22520680.service` has 4,096 MiB and three CPUs. No provider or benchmark.
