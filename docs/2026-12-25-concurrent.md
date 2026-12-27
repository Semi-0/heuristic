# Concurrent ranking and solver turns

[Worker-first opening](2026-12-26-foreground.md) separately tested overlap with an allocation proposal. This earlier report covers ranking review.

Later [disk-backed workspace checks](2026-12-25-volume.md) used the same supervisor for synthetic delivery. They did not exercise a live reviewer.

December 25, 2026. A [scripted comparison](../experiments/world-search/observatory/deepswe/concurrent_control.py) started at 22:26:21 CET. The goal is to deliver a missed diagnostic while a separate author is still working, preserve the provider budget, validate any rule on a fresh observation, and allow verification to retire an outstanding review. This uses synthetic inputs with a local tokenizer. No live model or benchmark task.

**Completed offline on December 25.** The solver delivered its first answer while a separate ranking proposal was pending. Its second request began before the reviewer finished. Three correct answers and verification took 35.190 s with parallel review, 41.034 s with serial review, and 33.768 s when Lain declined the extra work. There is no live speed result. Zero of ten [DeepSWE pairs](2026-12-25-deepswe.md#proposed-controls-and-launch-gates) have run.

[Private replay](/home/lain/reports/lain-deepswe-20261225/concurrent/replay.html#event-8) · [Clocks](/home/lain/reports/lain-deepswe-20261225/concurrent/time-1344.png) · [Audited results](/home/lain/reports/lain-deepswe-20261225/concurrent/audit.json) · [Synthetic grade](/home/lain/reports/lain-deepswe-20261225/concurrent/delivery.json)

## What the controls establish

The [last live author](2026-12-25-transfer.md) occupied a reservation for 313.925 s before the solver could proceed, and the proposed rule failed. The new control tests whether a solver can use missing evidence immediately, stay within the same limits and withhold promotion until a fresh comparison succeeds.

| Cold control | First reservation | First correct answer | Local proof | Wall through close | Calls | Tokens | Time outside reservations |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Parallel review | 23.870 s | 25.861 s | 35.190 s | 35.403 s | 4 | 3,593 | 28.344 s |
| Serial review | 24.063 s | 32.816 s | 41.034 s | 41.272 s | 4 | 4,554 | 32.452 s |
| Solver only | 23.995 s | 26.036 s | 33.768 s | 34.001 s | 3 | 3,288 | 28.583 s |
| Early proof, one answer | 24.545 s | 26.571 s | 27.116 s | 27.701 s | 2 | 1,401 | 25.129 s |

Each of the first three controls saw three failed observations interleaved with successful distractors. Only one large observation fit beside the pinned messages. The solver returned all three expected words. The control checks the exact answers before resuming the local proof continuation. The proof has two premises. These synthetic checks do not certify a repository fix.

* The first parallel solver recovered E1 on the original turn. The reviewer began at 24.418 s. At 27.318 s the solver began its next request with E3 while the reviewer remained charged until 27.822 s. The ranking rule then won on E1 at cursor 2 and E5 at cursor 6. Only the latter authorized version 1. Serial review promoted the same rule on E3.
* The parallel first answer arrived 6.954 s earlier and verification finished 5.844 s earlier (14.2%). Only 1.762 s of reservations overlapped. Outside all reservations the difference was 4.108 s through close. That interval includes startup, input preparation, allocation, comparisons, synchronization and shutdown. Training and validation occurred at different points. The delegated author used 265 input tokens versus 1,226 serially. The solver used 1,056 per call in both. The controls ran once each in a fixed order with artificial delays. Concurrency alone cannot explain the difference.
* With width one, Lain declined two invitations and protected the final solver call. The same three answers verified 1.422 s earlier than parallel review. This short task rewarded immediate recovery and gave little opportunity to amortize a better ranking.
* In the separate stop control a barrier held the reviewer through verification. The lease was still draining with 12,553 tokens reserved at proof. Its late completion cost 305 tokens. The result was retired without publishing its contents or promoting a rule. The ledger returned to four idle slots. This checks late retirement with a cooperating endpoint. Live cancellation latency is unmeasured here.

## How it works

[turn:revision and turn:review](../experiments/world-search/observatory/turn.lain) choose an invitation, a pending review or an ordinary turn. The solver can recover a missed failure immediately using the current reader's existing visibility and support rules. The [Lain allocation policy](../experiments/world-search/observatory/front.lain) can leave slots idle. The default width policy limits supplementary work to one grant per offer and checks that two windows remain affordable. A [boundary check](/home/lain/reports/lain-deepswe-20261225/concurrent/gates.log) admitted two calls at 27,776 tokens and declined at 27,775, one call, or one remaining grant.

The [effect driver](../experiments/world-search/observatory/effect_port.py) forwards eligible invitations through the existing [SolveSession](../experiments/world-search/observatory/solve_session.py) order with active work protected. [The port](../experiments/world-search/observatory/solve_port.clj) checks the source lease, reviewer and single use. [Turn state](../experiments/world-search/observatory/turn.clj) binds a proposal to its reader and version. The delegated prompt contains the revision contract, rule and failure metadata. Raw observations, task text and solver updates are excluded. [The task plan](../experiments/world-search/observatory/deepswe/combined.lain) names optional reviewers. These use the existing deadline, ledger and provider, with no extra workspace. A caller without reviewers keeps serial behavior.

## Supervised delivery

The [scripted delivery control](../experiments/world-search/observatory/deepswe/concurrent_delivery.py) used the timed DDB task path and network-disabled ARM64 fixture. The architect selected a Lain policy. One worker saw the failed shell result despite a later distracting log. A separate reviewer received no raw shell output. The last context reported a stale comparison. This case demonstrates delivery and a successful patch, without a new retained rule. The six scripted calls used 6,238 tokens under a seven-call ceiling and a 14,208-token context limit. Submission took 29.267 s including startup and planning. Collection took 0.074 s, removal finished by 29.503 s and the fresh grader took 0.267 s. The total was **29.771 s, synthetic reward 1**. There was no paired Autolith attempt here.

## Evidence and checks

Heuristic 55e2c88 with local changes, Lain runtime 9f8516b, Wired a0ee540. No kernel changes. The [source and artifact manifest](/home/lain/reports/lain-deepswe-20261225/concurrent/sources.sha256) covers the checkout inputs and local receipts. [Snapshots](/home/lain/reports/lain-deepswe-20261225/concurrent/before) allow all 22 earlier manifests to verify. The controls used the local tokenizer for qwen3.8-flash-next with temperature 1, thinking enabled, xhigh, 12,288 completion tokens reserved and 40 completion tokens simulated per reply. Each cold control had four slots, four calls, 131,072 total tokens, a 13,888-token turn limit, 150 s deadline, a 1.8 s solver delay and a 3.4 s author delay except for the barrier. No generation request went to Blazux. Afterward its health check returned 200, with zero running or waiting requests, 105 completed requests unchanged and no workspace containers left.

The [first offline attempt](/home/lain/reports/lain-deepswe-20261225/concurrent/parallel.log) failed at the initial order because the isolated strategy lacked two data operations. The [next attempt](/home/lain/reports/lain-deepswe-20261225/concurrent/paired.log) tried a map membership check on a continuation step. Both closed with zero calls. A pattern match on the board and direct access to an explicit review field fixed these paths. The first audit incorrectly compared two separately started clocks as identical. Their proof timestamps differed by less than 0.1 ms. The revised check enforces order within the journal and agreement within 1 ms across clocks. The browser check initially expected a signed time gap. The displayed value is absolute.

[The independent audit](../experiments/world-search/observatory/deepswe/audit_concurrent.py) reconciled all 13 calls against normalized packets, token charges, grants, receipts, observations and redacted events. [Replaying the ledgers](../experiments/world-search/observatory/deepswe/concurrent_replay.clj) returned four idle slots in each case. The [local browser checks](/home/lain/reports/lain-deepswe-20261225/concurrent/browser.log) passed nine views at widths 1,344 and 390. [23 context tests, 309 assertions](/home/lain/reports/lain-deepswe-20261225/concurrent/context.log) and [148 DeepSWE plus 17 Flash tests](/home/lain/reports/lain-deepswe-20261225/concurrent/final-reg.log) passed. Coverage is focused.

```sh
cd experiments/world-search/observatory
root=/home/lain/reports/lain-deepswe-20261225/concurrent
hpy=/home/lain/.local/opt/harbor-eval/bin/python3
cd deepswe
"$hpy" -B audit_concurrent.py "$root" | cmp - "$root/audit.json"
"$hpy" -B concurrent_delivery.py --audit "$root/delivery" | cmp - "$root/delivery.json"
python3 -B "$root/../assembly/check_archived.py" concurrent
python3 -B -m unittest -q test_concurrent
```

A successful live ranking proposal, comparable [disk-backed storage](2026-12-25-storage.md#remaining-limits), broader tool parity and final frozen settings remain open. No campaign is running or scheduled.
