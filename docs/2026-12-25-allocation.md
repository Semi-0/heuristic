# Revising worker allocation during a solve

December 25, 09:15 CET. An isolated Lain author revised a retained strategy, requested cancellation of one worker, waited for its actual exit and redirected the slot to an alternative. A second worker continued and returned its original result. Under contention the policy later kept a ready worker idle with three turns left, then admitted it when contention fell.

## Evidence

These are deterministic offline controls on the local changes following `55e2c88` in Heuristic, using the existing `lain-embedded-cells` runtime at `9f8516b`. The two [author replies](../experiments/world-search/observatory/fixtures/allocate.lain) and [revision](../experiments/world-search/observatory/fixtures/reassign.lain) were scripted. The isolated worker ran the supplied Lain. Its comparison uses illustrative cost estimates. There were zero model calls. Sampling settings do not apply.

The [controlled transport test](../experiments/world-search/observatory/allocation_test.clj) starts with two slots, three eligible roles and six total turns. Latches control exit order. A worker deliberately catches interruption and waits for permission to exit. The test checks that the replacement cannot run early, that the late payload is discarded and that the independent result is accepted. Four turns were charged, including the cancelled one. Two remained unspent.

| Replay events | Observation |
| --- | --- |
| [2–3](/home/lain/reports/lain-allocation-20261225/view/index.html#event-3) | Uncertainty increased. The initial pair occupied both slots and the third worker waited. |
| [4–6](/home/lain/reports/lain-allocation-20261225/view/index.html#event-6) | An invalid proposal and a stale reply left the accepted strategy intact. The observer protected W2. |
| [7–8](/home/lain/reports/lain-allocation-20261225/view/index.html#event-7) | A new source rewrote the retained rule. W1 began stopping, W2 continued and W3 waited. |
| [9](/home/lain/reports/lain-allocation-20261225/view/index.html#event-9) | W1 exited. The matching receipt retired it and granted its slot to W3. |
| [10–12](/home/lain/reports/lain-allocation-20261225/view/index.html#event-12) | W3 completed a turn and needed fresh feedback before it became ready again. |
| [13–14](/home/lain/reports/lain-allocation-20261225/view/index.html#event-13) | One waiting request caused the callback to hold a slot idle. Once contention cleared the same policy gave W3 another turn. |
| [15–16](/home/lain/reports/lain-allocation-20261225/view/index.html#event-16) | W3 and W2 both returned usable results. All slots were free. |

The [allocation suite](/home/lain/reports/lain-allocation-20261225/offline-final.log) passed **101 assertions in eight tests** in 43.455 seconds including JVM startup and replay export. Other cases included widths 0, 1 and 3 under an eight-slot ceiling, a zero-delay wake while busy, a changed offer during cancellation, duplicate replies, invalid grants, capped turns and reconstruction after callback displacement. A deliberately changed credit balance failed replay as expected.

The [redacted ledger](/home/lain/reports/lain-allocation-20261225/view/1-allocation.jsonl) reconstructs the trusted decisions from accepted orders, observations and receipts. [Firefox](/home/lain/reports/lain-allocation-20261225/browser-index.log) verified the desktop replay, stopping and protected labels, release, idling, backward navigation and mobile width. The first browser check found a literal placeholder in the worker panel. The corrected export passed. The [existing graph checks](/home/lain/reports/lain-allocation-20261225/browser-regression.log) passed against a saved demo with the updated viewer.

## Remote release

The [loopback HTTP test](../experiments/world-search/observatory/allocation_remote_test.clj) exercised the shared chat client with a scripted server on an ephemeral loopback port. A [Lain callback](../experiments/world-search/observatory/fixtures/redirect.lain) changed the team during two running requests. The server kept generating a scripted reply after the client disconnected. Its separate receipt endpoint reported when the work ended. There were four grants and two physical slots.

| Replay event | Observation |
| --- | --- |
| [4](/home/lain/reports/lain-allocation-20261225/remote/view/provider.html#event-4) | W1 lost contact. One local worker thread remained, and the server still had two active jobs. The ledger kept both slots occupied. |
| [7](/home/lain/reports/lain-allocation-20261225/remote/view/provider.html#event-7) | W2 returned its result. W3 used that slot while W1 remained unconfirmed. |
| [8](/home/lain/reports/lain-allocation-20261225/remote/view/provider.html#event-8) | The server confirmed W1 had exited. W4 started. Peak server occupancy stayed at two. |

An unrelated ID, a running state and a repeated acknowledgement could not discharge a lease. An additional control let a withdrawn request finish normally and discarded its obsolete payload. A dropped connection without a release signal left one request unresolved at close. The [first check](/home/lain/reports/lain-allocation-20261225/remote/transport-1.log) exposed an attempt to update an opaque query argument. Passing the board and request directly fixed the issue. The [transport suite](/home/lain/reports/lain-allocation-20261225/remote/transport-2.log) then passed 160 assertions across 11 tests. The existing [HTTP contract](/home/lain/reports/lain-allocation-20261225/remote/http-contract.log) passed 23 assertions, including streaming. Firefox checked [provider release](/home/lain/reports/lain-allocation-20261225/remote/browser-provider.log) and [local allocation](/home/lain/reports/lain-allocation-20261225/remote/browser-index.log). These checks made no inference requests.

## Verification in an OpenSession

December 25, 09:34 CET. The [goal test](../experiments/world-search/observatory/allocation_test.clj) attached the allocator to the [SWE proof network](../experiments/world-search/observatory/swe/seek.lain) through the existing OpenSession API. Inputs were scripted proof receipts. No repository assignment, grader or model ran. This tests the relationship between search evidence and resource release.

1. A refuted assignment left a learned failure on the repair branch. The independent sibling kept its ticket. A stale submission failed, and the independent success alone left speculation running.
2. The repair completed the goal. Removing support from the recorded observations in a negative control left the allocation pending. The [trusted Lain witness](../experiments/world-search/observatory/leases.lain) required the current observation of the designated objective in the answer Situation to match the verified evidence.
3. [Search revision 3](/home/lain/reports/lain-allocation-20261225/remote/view/objective.html#event-3) verified the objective with two supporting premises. The active speculative worker received a stop request and the pending grant was cleared. Two unused turns remained. Both stale and fresh offers after verification failed to restart work. A separate check delivered a delayed provider release to a verified ledger and found no new dispatch.

The [first execution](/home/lain/reports/lain-allocation-20261225/remote/objective-1.log) exposed a collision between the replay statistic and the reserved support layer. The statistic now uses `:premise-count`. The [final suite](/home/lain/reports/lain-allocation-20261225/remote/objective-2.log) passed **193 assertions across 12 tests** in 63.223 seconds including JVM startup and isolated workers. [Firefox](/home/lain/reports/lain-allocation-20261225/remote/browser-objective.log) verified the verdict, support count, retirement and rewind. The redacted trace replays allocation consequences given the recorded verdict. Rechecking the original proof needs its private Situation.

## Allocation during verification

December 25, 09:51 CET. The [connected team tests](../experiments/world-search/observatory/allocated_team_test.clj) use scripted agent replies, isolated Lain evaluation, the existing OpenSession and the actual interaction and final verifiers. No inference or external grading ran. These tests are separate from the Flash study. The [team API](../experiments/world-search/observatory/allocation.md#allocate-workers-on-an-open-goal-graph) accepts a graph and a policy from the same architect reply. The existing worker retains the allocation network and passes updated observations to it.

The [private replay](/home/lain/reports/lain-allocation-20261225/team/view/index.html) has two views. The goal graph includes agent source. The separate [ledger](/home/lain/reports/lain-allocation-20261225/team/view/leases.jsonl) uses worker aliases. Event numbers below refer to the graph.

| Event | Observed behavior |
| --- | --- |
| [17](/home/lain/reports/lain-allocation-20261225/team/view/index.html#event-17) | The architect started the decoder and arithmetic author. A third ready author remained idle. |
| [47](/home/lain/reports/lain-allocation-20261225/team/view/index.html#event-47) | Both local checks passed. The combined expression returned 10 instead of 9. |
| [72–73](/home/lain/reports/lain-allocation-20261225/team/view/index.html#event-72) | DDB kept arithmetic and reopened the decoder. The policy admitted the symbol author alongside the repair. |
| [90](/home/lain/reports/lain-allocation-20261225/team/view/index.html#event-90) | The independent operator check passed while the decoder was still running. A latch prevented the repair from returning before that check. |
| [133](/home/lain/reports/lain-allocation-20261225/team/view/index.html#event-133) | All 18 checks passed. The owner confirmed six supporting premises and closed the ledger. Six scripted calls included the architect and one repair. Eighteen calls remained. |

The [graph journal](/home/lain/reports/lain-allocation-20261225/team/view/assembly.jsonl) recorded 15.945 s inside the solve. First admission was at 6.655 s, the failed interaction at 11.024 s, the next admission at 11.550 s and the final join at 15.636 s. Isolated allocation callbacks totaled 0.771 s, excluding the initial plan and trusted ledger work. One already finished arithmetic reply waited 1.420 s for the owner. These are diagnostic timings from a scripted test in a warm test process. They exclude preparation of the reusable libraries and do not estimate live speed.

In the [withdrawal case](/home/lain/reports/lain-allocation-20261225/team/view/withdrawal.jsonl), a zero-delay wake preceded dispatch. A policy asked to keep every worker. DDB invalidated an input to a running worker, so the trusted Lain ledger withdrew that ticket. The old worker returned a plausible but wrong implementation on interruption. Only the replacement reached the verifier. Its prompt contained the corrected dependency. Computational replay reproduced both the timer and the terminal receipt order.

The same adapter solved the fleet problem. Deliberately changing the expected held-out result caused integration to fail and left allocation unsealed. The unchanged default team path also replayed. The [connected suite](/home/lain/reports/lain-allocation-20261225/team/team-2.log) passed **46 assertions in four tests** in 111.364 s. The [allocation and loopback suite](/home/lain/reports/lain-allocation-20261225/remote/team-regression.log) passed **193 assertions in twelve tests** in 64.929 s. [Firefox](/home/lain/reports/lain-allocation-20261225/team/browser-index.log) checked idle capacity, remaining turns, selective repair, navigation between views and mobile width.

## Shared provider and queued feedback

December 25, 10:07 CET. A [process-local pool](../experiments/world-search/observatory/allocation_pool.clj) now keeps unresolved work across solve shutdown. The [trusted Lain ledger](../experiments/world-search/observatory/leases.lain) applies the provider's limit to the initial architect as well as implementation workers. A stale supply observation cannot spend a turn. The host checks and reserves the entire grant atomically before starting requests. The [API guide](../experiments/world-search/observatory/allocation.md#share-provider-capacity-across-solves) covers ownership and confirmation.

The [scripted HTTP team](../experiments/world-search/observatory/allocated_team_test.clj) sent ordinary chat requests through the completion client to an ephemeral loopback server. A first solve lost contact with its architect and stopped after one request. The server kept that request active. A separate solve with a three-slot ceiling used the same two-slot provider. Its [graph](/home/lain/reports/lain-allocation-20261225/feedback/view/shared-team.html#event-17) shows one available slot after accounting for the unresolved request. A trusted release woke the owner and the second author began before the first returned. The server observed at most two active requests. No provider request was repeated during replay.

The architect and five implementation replies were scripted. The fixture supplied synthetic usage of 11 tokens per reply. The solver performed the actual Lain checks, rejected the incorrect interaction, retained arithmetic, repaired the decoder and passed all 18 checks with six supporting premises. The provider requests used model name `fixture`. No model was loaded or sampled. These offline checks used the same runtime pin and local branch as the earlier controls.

The first [test launch](/home/lain/reports/lain-allocation-20261225/shared/team-http-1.log) stopped at a mismatched parenthesis in the fixture. The corrected [initial suite](/home/lain/reports/lain-allocation-20261225/shared/team-http-2.log) passed 67 assertions. An already completed reply spent 1.740 s waiting for the owner. The next control added an authored `:feedback-first` offer. [Event 34](/home/lain/reports/lain-allocation-20261225/feedback/view/shared-team.html#event-34) shows the owner consuming that queued receipt without another allocation callback. A pending stop or a withdrawn ticket still requires reconciliation.

| Scripted interaction | [Ordinary offer](/home/lain/reports/lain-allocation-20261225/shared/view/shared-team.jsonl) | [Feedback first](/home/lain/reports/lain-allocation-20261225/feedback/view/shared-team.jsonl) |
| --- | ---: | ---: |
| Time to first implementation admission | 11.577 s | 12.077 s |
| Allocation callbacks | 6 | 5 |
| Isolated callback time | 1.391 s | 1.154 s |
| Second reply's time in queue | 1.740 s | 1.335 s |
| Full solve through verification | 22.422 s | 22.817 s |

These are individual diagnostic observations. The first pair's reply order changed. The feedback option eliminated one decision, while the full solve took 0.395 s longer. Neither timing establishes a speed advantage. The [connected suite](/home/lain/reports/lain-allocation-20261225/feedback/team-feedback-1.log) passed 69 assertions in five tests in 150.444 s. Firefox checked the [local graph](/home/lain/reports/lain-allocation-20261225/feedback/browser-index.log) and [shared HTTP graph](/home/lain/reports/lain-allocation-20261225/feedback/browser-shared-team.log).

The [lease and provider suite](/home/lain/reports/lain-allocation-20261225/pool/lease-final.log) passed **268 assertions in 17 tests** in 71.016 s. Four concurrent owners sampled the same two free slots. Only one reserved its two-call order. Additional checks covered zero available slots, shutdown before consuming a disconnect, stale offers, cancellation with a live owner, duplicate confirmations and the queue rule's withdrawal guard. [Firefox](/home/lain/reports/lain-allocation-20261225/pool/browser-all.log) checked all four resource views. The [shared pool replay](/home/lain/reports/lain-allocation-20261225/pool/view/shared.html#event-2) shows the pending grant and the later confirmed reuse.

## Worker disconnection during search

December 25, 10:22 CET. In the [loopback tests](../experiments/world-search/observatory/loss_test.clj), a lost author supplied no proof and generated no refutation. Its turn remained spent and its physical slot remained occupied. The [Lain rules](../experiments/world-search/observatory/leases.lain) distinguished a lost active author from a cancelled one. The private goal graph and the redacted allocation ledger replayed separately. No live model or benchmark was involved.

| Case | Observed behavior |
| --- | --- |
| [Two slots](/home/lain/reports/lain-allocation-20261225/loss/view/loss.html#event-19) | At event 17 the client disconnected. At 19 the backup was running and neither slot was free. The backup passed four checks before the provider released the lost request. The solve used three calls including the architect, with zero backjumps and one supporting premise. |
| [One slot](/home/lain/reports/lain-allocation-20261225/loss/view/reassigned.jsonl) | The author selected the backup after seeing the unavailable role. At event 18 it had 22 turns left and no free slot. The exact release arrived at 19. At 20 the backup started with the peer's status in its prompt. It passed all four checks. Replacing the recorded lease version caused playback to stop. |
| [No alternative](/home/lain/reports/lain-allocation-20261225/loss/view/stranded.jsonl) | The sole worker disconnected. The solver stopped with `:provider-unconfirmed` after two calls, including planning. It issued no retry, recorded no failed check and never sealed the goal. |
| [Cancellation](/home/lain/reports/lain-allocation-20261225/loss/view/cancelled.jsonl) | Verification retired the other ticket. The ensuing disconnect left the proof intact and one request awaiting release. No author was classified as unavailable. |

The [first fixture](/home/lain/reports/lain-allocation-20261225/loss/loss-1.log) failed 13 assertions in the single-slot case because its isolated policy referenced a helper available only in the supervising library. The corrected policy uses the existing `data:empty?` primitive. The [final suite](/home/lain/reports/lain-allocation-20261225/loss/loss-final.log) passed 75 assertions across four tests, including playback from saved JSON. [Firefox](/home/lain/reports/lain-allocation-20261225/loss/browser-loss.log) checked the surviving peer, pending release, rewind, ledger and mobile width.

The [lease suite](/home/lain/reports/lain-allocation-20261225/loss-lease/lease-1.log) passed 299 assertions across 18 tests. A terminal receipt arrived before the owner consumed a disconnect. It could neither free a still-owned slot nor leak capacity through shutdown. The [team regression suite](/home/lain/reports/lain-allocation-20261225/loss-team/team-1.log) passed 69 assertions across five tests. These are focused offline checks with scripted authors. They do not measure throughput or prove availability of release notifications on Blazux.

## Choosing a repair author after a joint failure

December 25, 10:37 CET. The [same Lain policy](../experiments/world-search/observatory/fixtures/recovery.lain) chose different repair paths in two controlled problems. It used the real verifier, DDB and OpenSession, the existing World and Situation APIs and scripted authors. Inference, the live provider and benchmark campaigns were excluded. These local changes follow Heuristic `55e2c88` on runtime `9f8516b`. Both tests had 24 turns, a 600 s deadline and at most three simultaneous requests.

The policy starts one author per distinct ready goal. When a joint check fails, the policy compares two [source Situations](../experiments/world-search/observatory/orders.lain). The original offers the next repair to the previous producer. A rewrite excludes that producer. Each candidate receives the same producer ID and projects an order against the current roster. The policy maximizes eligible repair coverage and keeps the incumbent on ties. The retained Situation contains the winning source history. The temporary measurement stays in the child world. A later test restored the rewrite with a different producer ID.

### Interpreter timeline

| Private replay event | Seconds | Evidence |
| --- | ---: | --- |
| [22](/home/lain/reports/lain-allocation-20261225/recovery-final/view/recovery.html#event-22) | 9.977 | The architect started the decoder, operator and arithmetic authors. The alternative decoder waited. |
| [54](/home/lain/reports/lain-allocation-20261225/recovery-final/view/recovery.html#event-54) | 15.678 | The local decoder and arithmetic checks passed, but their public combination returned 10 instead of 9. |
| [84–85](/home/lain/reports/lain-allocation-20261225/recovery-final/view/recovery.html#event-85) | 17.870 | DDB kept arithmetic and reopened digits. Both policies could supply a repair. The original producer won the tie. |
| [87–89](/home/lain/reports/lain-allocation-20261225/recovery-final/view/recovery.html#event-89) | 20.187 | The repair lost its connection. Its slot remained occupied. The original policy could supply nobody. The rewrite selected offset. |
| [105](/home/lain/reports/lain-allocation-20261225/recovery-final/view/recovery.html#event-105) | 21.118 | The independent operator check passed while the replacement was running. The fixture held the replacement response until that check completed. |
| [126–127](/home/lain/reports/lain-allocation-20261225/recovery-final/view/recovery.html#event-127) | 22.708 | The replacement won promotion. The new joint check passed with the retained arithmetic implementation. |
| [149](/home/lain/reports/lain-allocation-20261225/recovery-final/view/recovery.html#event-149) | 25.323 | All 18 checks passed with six supporting premises. Seven requests included planning and the lost repair. One slot still awaited release. |

The backup saw the original producer, the diagnostic, the arithmetic source and the lost author's status. Previously the same shared diagnostic could label an untried alternative as having failed. The [prompt](../experiments/world-search/observatory/tasks.clj) now distinguishes the producer from the other eligible authors. No held-out expected values entered the prompt. The lost request caused no extra backjump. An independent loopback receipt cleared the slot after verification.

On the [vehicle problem](/home/lain/reports/lain-allocation-20261225/recovery-final/view/vehicles.jsonl) the producer remained available. The same policy retained it on the tie. The spare received no request, and the tricycle author ran once. Five checks passed with four calls including planning, one backjump and 16.063 s wall time. The new graph used different author and goal names.

### Where the callback time went

Each row is one scripted interpreter solve. Wall starts before the architect request and includes verification and cleanup. The process had already initialized the test environment. Callback time includes isolated policy evaluation and transport. It overlaps wall time. The two comparison calls are included in the callback total.

| Implementation | All callbacks, s | First comparison, s | After disconnect, s | Solve wall, s |
| --- | ---: | ---: | ---: | ---: |
| [Recursive coverage](/home/lain/reports/lain-allocation-20261225/recovery/view/recovery.jsonl) | 25.607 | Unmeasured | Unmeasured | 49.300 |
| [Ordered vector operations](/home/lain/reports/lain-allocation-20261225/recovery-orders/view/recovery.jsonl) | 14.486 | 3.209 | 6.472 | 37.708 |
| [Resample the same checkpoint](/home/lain/reports/lain-allocation-20261225/recovery-resample/view/recovery.jsonl) | 6.413 | 2.578 | 2.659 | 29.482 |
| [Project each order once](/home/lain/reports/lain-allocation-20261225/recovery-final/view/recovery.jsonl) | 4.665 | 1.710 | 1.765 | 25.323 |

The six timed callbacks in each instrumented run hit the declaration cache. The isolated result phase dominated. With chained callbacks, the two ordinary decisions after the comparison took 1.947 and 2.256 s. After the policy opted into `allocation:resample` they took 0.302 and 0.293 s. Each resample evaluates a fresh observation in a child of the same captured world. Ordinary continuations can still retain new bindings. The [final two selectors](../experiments/world-search/observatory/orders.lain) share their computed orders between ranking and reporting.

The first two model replies arrived in a different order in the final control. The JVM and machine load varied. These observations identify an expensive path and a cheaper implementation in this fixture. They cannot establish a live speedup or an optimal allocation rule. The objective here was coverage of eligible roles. No trial measured which repair was most likely to solve the problem.

### Recovery verification

The [recovery suite](/home/lain/reports/lain-allocation-20261225/recovery-final/focused.log) passed 61 assertions in three tests. It checked the two end-to-end outcomes, exact replay, retained source and detection of altered trial orders, recovery context and strategy actions. The [lease and provider suite](/home/lain/reports/lain-allocation-20261225/recovery-leases/final.log) passed 322 assertions in 20 tests. These included nested selectors, empty selectors, preservation of a previously captured input across fresh samples, and reconstruction after cache displacement. The [earlier graph](/home/lain/reports/lain-allocation-20261225/recovery-archive/assembly.log) replayed through its original trusted allocation library.

The [first Firefox assertion](/home/lain/reports/lain-allocation-20261225/recovery-resample/browser-recovery.log) looked for the desktop summary at mobile width. The [corrected check](/home/lain/reports/lain-allocation-20261225/recovery-final/browser-recovery.log) verified the pending worker in the mobile ledger and the aggregate after restoring desktop width. It also checked both strategy orders, retained source, failed check, prior decision, independent progress and redaction.

The [team regression suite](/home/lain/reports/lain-allocation-20261225/recovery-team/final.log) passed 69 assertions in five tests. [Disconnects](/home/lain/reports/lain-allocation-20261225/recovery-loss/final.log) passed 75 assertions in four tests. Across all four focused suites, **527 assertions in 32 tests passed**. [Six Firefox checks](/home/lain/reports/lain-allocation-20261225/recovery-final/browser-existing.log) and [the original team view](/home/lain/reports/lain-allocation-20261225/recovery-final/browser-team.log) also passed. All four timing controls agreed on admissions, dispatched revisions and joint outcomes. The earlier arrival of the decoder in the final control changed which alternative was held at the second decision.

## Using a verified repair on a second goal

December 25, 10:58 CET. The [same Lain author](../experiments/world-search/observatory/fixtures/learn-repair.lain) changed the next repair assignment after observing the result of its first choice. The [scripted comparison](../experiments/world-search/observatory/outcome_test.clj) changed only the first producer's repair answer. Both paths passed the public interactions and the integrated held-out suite. The policy used a real Lain continuation, two source Situations and the existing OpenSession verifier. No live model or benchmark was involved.

The [task](../experiments/world-search/observatory/tasks.clj) asks for bicycle and tricycle counts given a fleet size and wheel total. Each original author returned a constant that passed its local example, then failed on another input. Both repair authors remained available on the second goal. The policy had one physical slot, 24 turns including planning, a 600 s solve limit and a maximum of three requests per author. The single slot makes the choice of author directly observable.

| First repair result | Next bicycle action | Tricycle repair choice | Calls | Backjumps | Allocation, s | Solve wall, s |
| --- | --- | --- | ---: | ---: | ---: | ---: |
| [Corrected by original producer](/home/lain/reports/lain-allocation-20261225/outcomes-paired/view/incumbent.jsonl) | Keep original rule | Original producer `linear` | 5 | 2 | 11.150 | 36.139 |
| [Same failed source returned](/home/lain/reports/lain-allocation-20261225/outcomes-paired/view/transfer.html#event-177) | Try `missing`, retain its rule after a pass | Alternative `extra` | 6 | 3 | 21.489 | 48.920 |

Both paths had identical architect source, initial answers, tricycle failure, eligible tricycle authors and final implementations. The retained bicycle author and remaining budget differed as a consequence of the first repair. The checks returned the same held-out values `[4, 5, 19]` with four supporting premises. Each path made seven fresh checks. This controls the first repair reply and demonstrates transfer within a solve. It cannot tell us whether either rule is generally superior.

### Following the evidence

The [private replay](/home/lain/reports/lain-allocation-20261225/outcomes-paired/view/transfer.html#event-177) links each cited outcome to the check and to the lease that supplied each input. The [redacted ledger](/home/lain/reports/lain-allocation-20261225/outcomes-paired/view/transfer-leases.jsonl) omits names, policy source and diagnostics.

| Replay event | Elapsed, s | What changed |
| --- | ---: | --- |
| [68](/home/lain/reports/lain-allocation-20261225/outcomes-paired/view/transfer.html#event-68) | 23.555 | The original and revised policies both offered an eligible author. The original won the tie and `direct` received lease 5. |
| [108](/home/lain/reports/lain-allocation-20261225/outcomes-paired/view/transfer.html#event-108) | 25.403 | The author returned the same bytes. The local check was cached. DDB recognized the failed version and reopened bicycles without another joint check. The new lease identified the second attempt. |
| [109](/home/lain/reports/lain-allocation-20261225/outcomes-paired/view/transfer.html#event-109) | 30.898 | The policy cited event 108 and selected `missing` on lease 8. It did not repeat the losing comparison. |
| [126](/home/lain/reports/lain-allocation-20261225/outcomes-paired/view/transfer.html#event-126) | 31.630 | The new source passed the bicycle interaction. Its author, lease and check matched the pending choice. |
| [132](/home/lain/reports/lain-allocation-20261225/outcomes-paired/view/transfer.html#event-132) | 37.498 | The callback retained the successful rewrite and opened the other goal. |
| [177](/home/lain/reports/lain-allocation-20261225/outcomes-paired/view/transfer.html#event-177) | 47.573 | The new goal's original producer had failed. With both authors ready, the retained rule cited event 126 and selected `extra` on lease 14. |
| [200](/home/lain/reports/lain-allocation-20261225/outcomes-paired/view/transfer.html#event-200) | 48.920 | The integrated result passed. Eighteen turns remained. |

The [Firefox follow test](/home/lain/reports/lain-allocation-20261225/outcomes-paired/browser-follow.log) delivered successively longer prefixes of the recorded solve through the viewer's live event handler. It verified that the evidence appeared only after the outcome, that rewinding froze the view and that returning to live reached completion. This was an offline simulation. The viewer numbers events from one. The journal's `seq` and `basis` start at zero. The first bicycle pass is event 126 in the viewer and sequence 125 in the journal.

### Costs and verification

Solve wall includes planning, search, feedback, verification and cleanup after test initialization. The first implementation requests started at 16.102 s and 16.142 s respectively. The five callbacks on the replacement path took 0.710, 2.782, 4.972, 5.405 and 7.620 s. They used 43.9% of that solve's wall time. All nine callbacks across both controls hit the declaration cache. The isolated result phase accounted for 11.130 and 21.469 s respectively. It includes binding fresh observations, evaluating the callback and projecting the response. The individual measurements include JVM warmup effects and overlap with other offline checks. They do not isolate the cause of growth or predict a live speedup.

The [outcome suite](/home/lain/reports/lain-allocation-20261225/outcomes-paired/final.log) passed 64 assertions in four tests. A changed author, lease, peer version, goal list, check or stale event could not settle a pending claim. A fabricated citation stopped before implementation dispatch. Both accepted traces replayed and tampering with the recorded attribution was detected. The [first recovery regression](/home/lain/reports/lain-allocation-20261225/outcomes-recovery/run.log) exposed a protocol check that hid the reopened roles on version 3. After correcting that check, [recovery](/home/lain/reports/lain-allocation-20261225/outcomes-regression/final.log) passed 61 assertions in three tests. The [lease and provider checks](/home/lain/reports/lain-allocation-20261225/outcomes-leases/final.log) passed 322 assertions in 20 tests. The total is **447 assertions in 27 focused tests**. [Archived protocols 1 and 2](/home/lain/reports/lain-allocation-20261225/outcomes-archive/archive.log) both replayed. [Firefox](/home/lain/reports/lain-allocation-20261225/outcomes-paired/browser.log) checked the transfer and recovery views, including backward navigation, evidence links, mobile width and ledger redaction.

The [API](../experiments/world-search/observatory/allocation.md#learn-from-a-repair-outcome) carries up to 32 recent outcomes. The example tracks one repair at a time. It does not evaluate simultaneous overlapping repairs, learn across solves, or prevent a worker from generating identical bytes. DDB saved the redundant verifier call after those bytes arrived. The final held-out verdict never trains the callback.

## Two simultaneous repairs in either arrival order

December 25, 11:13 CET. Both scripted solves passed final verification and replay. Each needed seven scripted requests, reached two in flight, ran nine checks and took three backjumps. There were zero model calls. This work uses the same runtime and parent revision as the earlier controls. It is separate from the Flash experiment.

The [new task](../experiments/world-search/observatory/tasks.clj) adds a wheel tally that depends on both fleet counts. The [test](../experiments/world-search/observatory/pending_test.clj) delays replies until the journal shows the required peer progress. Both initial answers passed their local examples and failed different public checks. Each original author got a repair lease. The bicycle author repeated its bad bytes. The tricycle author fixed its implementation. The only change between controls was the release order.

The [authored policy](../experiments/world-search/observatory/fixtures/parallel-repair.lain) uses [two source Situations](../experiments/world-search/observatory/fixtures/repair-rules.lain). The [collection combinators](../experiments/world-search/observatory/pending.lain) match each decision to its own check, ordered goals, producer, turn and peer versions. A continuation retains successful rules by goal and carries unresolved claims. The runtime still sees one retained source and one optional citation per wake. No host policy, kernel change or editor connection was needed.

| Observation | Bicycle failure first | Tricycle pass first |
| --- | ---: | ---: |
| First implementation dispatch, s | 16.569 | 17.145 |
| Both repair leases dispatched by, s | 33.815 | 34.954 |
| Tricycle repair verified at, s | 50.214 | 35.727 |
| Bicycle replacement dispatched at, s | 49.422 | 62.573 |
| Both counts verified at, s | 66.636 | 63.405 |
| Complete solve including planning, checks and cleanup, s | 83.827 | 79.719 |
| Six allocation callbacks, s | 54.199 | 49.372 |
| Longest wait from worker completion to reply processing, s | 15.744 | 9.051 |

In the [failure-first replay](/home/lain/reports/lain-allocation-20261225/pending-initial/view/failure-first.html#event-159), DDB recognized the earlier refutation on a new lease. It skipped a second joint check on the repeated bytes. The policy started `missing` while `linear` was still running. In the [pass-first replay](/home/lain/reports/lain-allocation-20261225/pending-initial/view/pass-first.html#event-139), the policy retained the original tricycle rule while the bicycle claim remained pending. [Event 183](/home/lain/reports/lain-allocation-20261225/pending-initial/view/pass-first.html#event-183) shows the later failure switching only bicycles to a peer. Both controls retained the peer rewrite when it passed, then admitted the tally. The held-out answers were 4, 5, 19 and 23. Neither control relaunched the successful tricycle author or admitted its alternate.

### Cost of processing results

All twelve callbacks resumed cached declarations. The [worker](../experiments/world-search/observatory/worker.clj) measures four parts of the existing result phase with a monotonic clock. The table sums milliseconds from the two private journals. Host-side callback totals also include transport, cache lookup and other overhead. Solve times exclude the extra replay.

| Worker interval, ms | [Failure first](/home/lain/reports/lain-allocation-20261225/pending-initial/view/failure-first.jsonl) | [Pass first](/home/lain/reports/lain-allocation-20261225/pending-initial/view/pass-first.jsonl) |
| --- | ---: | ---: |
| Validate observations and prepare expression | 1.99 | 2.18 |
| Extend the child World and run the policy | 54,158.85 | 49,330.28 |
| Observe the reply cell | 4.13 | 3.94 |
| Validate and project the reply | 0.97 | 0.96 |

In the failure-first control the six callbacks took 0.661, 2.925, 6.803, 13.074, 15.177 and 15.559 s. In the other order they took 0.763, 3.077, 7.247, 8.503, 15.107 and 14.675 s. They consumed 64.7% and 61.9% of the respective solve times. World extension includes parsing, compilation, propagation and authored work. These measurements do not separate those costs. Callback inputs, work and history changed together. The controls overlapped other offline checks and include JVM warmup.

The largest waits occurred on decisions that started **no new worker**. The first [waiting reply](/home/lain/reports/lain-allocation-20261225/pending-initial/view/failure-first.html#event-184) finished near 50.215 s and was consumed at 65.959 s. The callback occupied 50.636–65.813 s. In the other order [event 141](/home/lain/reports/lain-allocation-20261225/pending-initial/view/pass-first.html#event-141) recorded a reply near 35.727 s, consumed at 44.778 s. The callback occupied 36.133–44.636 s. The queue snapshots were empty at both decision points. A completion can arrive after the queue snapshot. The recorded wait includes local transport cleanup and receipt processing. It overlaps callback time and must not be added to wall time.

### Verification of concurrent repairs

The [concurrent suite](/home/lain/reports/lain-allocation-20261225/pending-initial/first.log) passed 64 assertions in two tests. The [outcome suite](/home/lain/reports/lain-allocation-20261225/pending-outcomes/final.log) passed 69 assertions in five tests, including two live Lain closures sampled with a new input after their results arrived together. A stale lease left its own claim pending. A failure from another event did not select a retry. Four accepted journals reproduced their decisions and ledgers. These were focused tests.

The [first Firefox check](/home/lain/reports/lain-allocation-20261225/pending-initial/browser.log) found a 407 px document at a 390 px viewport. Allowing the run selector to shrink restored access to the download button. [Firefox](/home/lain/reports/lain-allocation-20261225/pending-initial/browser-final.log) then checked both new views and the earlier single-claim control, including mobile layout, callback timing, navigation to matching evidence and leases, and redaction. These are local exports. The [API guide](../experiments/world-search/observatory/allocation.md#track-concurrent-repairs) describes their construction.

The test demonstrates concurrent recovery on two independent goals. It leaves open how to retire superseded claims in long solves, handle conflicting successful strategies for the same goal and shorten the delay before consuming new results. No live speed or resolution claim follows from these examples.

## Waiting when active workers cover every ready goal

December 25, 11:25 CET. **Both grouped solves consumed the waiting reply in under half a second.** Combined solve wall fell from 168.386 to 147.660 s, or 12.3%. Each ordering skipped one allocation callback. The geometric mean of the two ratios of control to grouped wall was 1.14×.

The [ordinary policy](../experiments/world-search/observatory/pending_test.clj) invokes its allocator after every receipt. The [grouped policy](../experiments/world-search/observatory/coverage_test.clj) wraps the same offer builder in [`allocation:per-goal`](../experiments/world-search/observatory/coverage.lain). Both use the same seven scripted requests, two slots, 24-turn budget, 30 s wake delay, public checks and held-out task. The [author](../experiments/world-search/observatory/fixtures/parallel-repair.lain) can revise its groups at any decision. The [Lain lease rule](../experiments/world-search/observatory/leases.lain) allows the owner to keep listening after a receipt when every ready group still has a worker running. An uncovered group, withdrawal, draining call or fresh wake requires reconsideration. No turn is spent on the skipped decision.

These are new offline controls on the local changes following Heuristic `55e2c88` with runtime `9f8516b`. Both sides used the updated source and the same instrumentation. Times are seconds. Wall starts at solve entry and includes planning, implementation, checks, allocation and cleanup. The longest wait is the interval from a worker completing to the solver processing that reply. The overlap column counts the part of this wait inside allocation callbacks. Intervals overlap and must not be summed.

| First repair result | Policy | First worker | Callbacks | Callback time | Longest wait | Overlap | Wall |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Bicycle failure | [Ordinary](/home/lain/reports/lain-allocation-20261225/coverage-control/view/failure-first.html#event-182) | 16.961 | 6 | 55.872 | 16.610 | 15.916 | 86.590 |
| Bicycle failure | [Grouped](/home/lain/reports/lain-allocation-20261225/coverage/view/failure-first.html#event-182) | 18.041 | 5 | 43.433 | 0.452 | 0 | 75.406 |
| Tricycle pass | [Ordinary](/home/lain/reports/lain-allocation-20261225/coverage-control/view/pass-first.html#event-139) | 17.404 | 6 | 50.583 | 9.255 | 8.607 | 81.796 |
| Tricycle pass | [Grouped](/home/lain/reports/lain-allocation-20261225/coverage/view/pass-first.html#event-139) | 17.671 | 5 | 40.441 | 0.431 | 0 | 72.254 |

### Evidence after a deferred allocation

Both queue snapshots were empty. In the failure-first case, the ordinary decision took 15.916 s and started no worker. The grouped policy skipped it. At [event 206](/home/lain/reports/lain-allocation-20261225/coverage/view/failure-first.html#event-206) it retained both successful rules and launched the dependent tally. In the pass-first case, [event 183](/home/lain/reports/lain-allocation-20261225/coverage/view/pass-first.html#event-183) shows the original tricycle rule succeeding alongside the refutation that triggered the bicycle replacement. The two pieces of evidence have separate links. [Event 208](/home/lain/reports/lain-allocation-20261225/coverage/view/pass-first.html#event-208) records the successful replacement.

The earlier single citation per decision could hide a second successful rule. Protocol 3 now accepts an optional `:learned` vector on the private reply. Each claim projects its own source history, goal, role, lease and event. The supervisor checks these coordinates against a verified public pass. The [private view](../experiments/world-search/observatory/web/app.js) links to the source, lease and evidence. The [public ledger](../experiments/world-search/observatory/allocation_trace.clj) uses aliases for the groups and excludes the private claims. The [API guide](../experiments/world-search/observatory/allocation.md#wait-for-progress-on-covered-goals) describes how to compose these policies.

The [read-only comparison](/home/lain/reports/lain-allocation-20261225/coverage/check.py) checked each grant against the lease recorded for the outcome. It then compared the two policies for each ordering, allowing the wrapper expression, lease numbering and the grouping of citations to differ. The [audit](/home/lain/reports/lain-allocation-20261225/coverage/audit.log) matched the implementation sources, dispatches, admissions, trial orders, checks, supporting evidence, refutations, learned rules and held-out values. Both methods used nine checks and three backjumps per solve. No worker repeated the already verified repair.

The [lease and provider checks](/home/lain/reports/lain-allocation-20261225/coverage-leases/leases.log) passed 343 assertions in 21 tests. The [grouped suite](/home/lain/reports/lain-allocation-20261225/coverage/final.log) passed 105 assertions in three tests. The [control](/home/lain/reports/lain-allocation-20261225/coverage-control/final.log) passed 78 in two. All four traces replayed with matching decisions and ledgers. The [archive check](/home/lain/reports/lain-allocation-20261225/coverage-archive/archive.log) reproduced earlier protocol 1, 2 and 3 traces. [Firefox](/home/lain/reports/lain-allocation-20261225/coverage/browser-final.log) checked eight local exports, covering both orders, the earlier displays, source and lease links, mobile width and redaction. These were focused offline checks with no model requests.

### Limits of the timing comparison

The last failure-first callback grew from 16.294 to 18.579 s when it processed both passes. Across both grouped solves, 83.799 of 83.874 callback seconds went to extending the child World and running the policy. This includes parsing, compilation and propagation. We still need to distinguish costs from growing history and costs from the current input. A policy that groups two workers can also delay a useful alternative until the next wake. These controls covered only one task and two deliberately ordered arrival sequences. The JVMs ran under separate watchdogs and overlapped other offline checks. The measured ratios cannot predict live inference speed or resolution.

## Limits

The [adapter](../experiments/world-search/observatory/allocation_runtime.clj) joins each local transport thread before reuse. The [remote completion adapter](../experiments/world-search/observatory/allocation_remote.clj) normally drains through a terminal response. Early disconnect requires independent, trusted release evidence. We have no evidence that the actual Blazux deployment supplies a per-request release channel. The pool covers callers sharing one object in a single process. It cannot track independent clients or survive a restart. Losing the initial architect still stops planning. The [API guide](../experiments/world-search/observatory/allocation.md#continue-after-a-worker-disconnects) describes the contract and replay commands.

This work remains separate from the [paired Flash trials](2026-12-25-flash-slots.md#final-results). No Flash or SWE campaign used this allocator. The application must bind a trustworthy final objective and call the check after publishing receipts. The test does not authorize submission on the first public pass. Live model authorship, provider cancellation, end-to-end speed and resolution under this policy remain unmeasured.
