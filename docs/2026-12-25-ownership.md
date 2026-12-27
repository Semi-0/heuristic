# Deadline, lost stream and exhausted budgets

Follow-up on December 25. [Supervised recovery](2026-12-25-recovery.md) exercises a different request across actual process exit and a fresh session. The disconnected case below remains unresolved.

December 25, 18:08 CET. **Both interruptions stopped the live tool, retired four branch containers and left the collector unchanged.** Only one interruption returned terminal usage. The other kept a full model reservation outstanding. Both budget controls finished without a proof. These were scripted controls on the local GX10 with no benchmark assignments or live generation.

[Private replay](/home/lain/reports/lain-deepswe-20261225/ownership/view/replay.html) · [DDB audit](/home/lain/reports/lain-deepswe-20261225/ownership/audit.json) · [Container check](/home/lain/reports/lain-deepswe-20261225/ownership/physical.log) · [Successful fixtures](/home/lain/reports/lain-deepswe-20261225/ownership/proof/audit.json)

## DDB stops

The [control](../experiments/world-search/observatory/deepswe/stop_control.py) runs the same [OpenSession portfolio](../experiments/world-search/observatory/deepswe/combined_control.py) as the successful handoff. A separate disposable collector replaces Harbor for these negative cases. The script confirms a decoy file, a running sleep process and one held inference request before injecting either interruption.

| Case | Calls | Tokens charged | Held at cutoff | Held at exit | Closure s | Full s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| [Deadline](/home/lain/reports/lain-deepswe-20261225/ownership/timeout-aw9o3epn/attempt.jsonl) | 3 | 659 | 12,367 | 0 | 0.736 | 19.789 |
| [Provider disconnected](/home/lain/reports/lain-deepswe-20261225/ownership/disconnect-snwv6bxq/attempt.jsonl) | 3 | 540 | 12,367 | 12,367 | 0.750 | 19.648 |
| [Token limit](/home/lain/reports/lain-deepswe-20261225/ownership/tokens-marh5oc8/attempt.jsonl) | 1 | 421 | 0 | 0 | 0.461 | 18.736 |
| [Call limit](/home/lain/reports/lain-deepswe-20261225/ownership/calls-m9akbykq/attempt.jsonl) | 1 | 421 | 0 | 0 | 0.430 | 18.796 |

Closure runs from closing admission to owner exit after session, tool and transport cleanup. Full time includes collector creation, initialization, checking its unchanged Git state and confirming removal. No case submitted a candidate or received a grade.

- With the tool and request both active, the owner shortened the deadline to 250 ms from that point. The cutoff record followed the deadline by 0.83 ms. A late usage receipt charged 79 prompt and 40 completion tokens. No worker consumed the obsolete reply. A separate 120 s provider bound allowed the fixture to drain.
- The other injection closed the scripted provider socket without headers. The meter retained 79 prompt tokens plus the 12,288-token output reserve. No release can be inferred from local shutdown. Both interrupted tools exited 137. The [ledger replays](/home/lain/reports/lain-deepswe-20261225/ownership/replay.log) end at the last Lain scheduling observation with one busy lease. The separate meter journal records any later settlement. Neither interrupted cursor is reusable.
- The same [scripted replacement policy](../experiments/world-search/observatory/deepswe/guarded.lain) uses [allowance:hedge](../experiments/world-search/observatory/allowance.lain) to choose between two, one or zero new credits. Under a 15,000-token ceiling the author left 14,579 tokens, short of a full worker turn. Lain returned an empty offer. Under a one-call ceiling the author consumed the only call. The solve port reported exhaustion. Both paths reached the existing failure check with no verified objective.

## Shared owner and ordinary completion

The [attempt boundary](../experiments/world-search/observatory/attempt.py) enforces a monotonic deadline for admission. A timer closes the meter while the driver can be blocked. The [effect transport](../experiments/world-search/observatory/effect_port.py) rechecks admission after each resume, including the final one. The close handshake and [physical release](../experiments/world-search/observatory/workspaces.py) remain available. No allocation, proof or backjump choice moved out of Lain.

The [Autolith controls](../experiments/world-search/observatory/deepswe/meter_control.py) use the same owner with a disposable ACP client. A three-second prompt deadline and deliberate loss of its docker-exec client took 4.324 s and 1.649 s overall. Container removal followed cutoff by 82.6 and 83.4 ms respectively. Both still held 32,673 tokens at removal. Each provider delivered usage for 20,425 tokens afterwards. The [ordinary ACP control](/home/lain/reports/lain-deepswe-20261225/ownership/exit.log) completed two requests in 2.388 s. These interruptions retain a working provider, unlike the DDB provider fault.

Fresh [positive controls](2026-12-25-combined.md) delivered identical 215-byte committed patches and earned 1 on independent Harbor verification. Both DDB cases verified before their obsolete peer returned. The full clock includes setup, handoff, grading and teardown.

| Control | Calls | Agent s | Handoff s | Verifier s | Full s |
| --- | ---: | ---: | ---: | ---: | ---: |
| DDB left | 6 | 24.040 | 10.745 | 11.673 | 47.454 |
| DDB right | 6 | 24.249 | 10.707 | 11.671 | 47.656 |
| Autolith | 2 | 2.592 | 10.741 | 11.674 | 26.039 |

The scripts exercise different work. Both DDB controls include competition, repair, duplicate suppression and late withdrawal. Autolith executes one successful command. These durations cannot estimate real-agent speed or resolution. Harbor warned about overlapping artifact paths. The audit verified the delivered bytes, manifest and separate grades.

## Evidence and limits

Heuristic 55e2c88 with local changes, runtime 9f8516b, Wired a0ee540 and Autolith 0.77.3 at 17f2566. No kernel changes. Harbor 0.24.0. The Flash configuration used temperature 1.0, thinking on, xhigh, 12,288 tokens per completion and a 131,072-token context. Unless overridden above the synthetic ceiling was six calls, 66,560 tokens, four model slots and 15,000 tokens per DDB worker turn. Real local tokenizer counts and scripted 40-token completion receipts were used. Tool grants shared two CPUs, eight GiB, 256 tasks and zero swap. Host processes and the tokenizer are outside that limit.

The [audit](../experiments/world-search/observatory/deepswe/audit_stop.py) checks raw request digests, delivered replies, policy text, grants, cgroup limits and per-event accounting. Its initial balance check missed that cancellation already closes admission in the stop path. Correcting that ordering reproduced all four histories. [Twelve altered copies](/home/lain/reports/lain-deepswe-20261225/ownership/faults.log) were rejected. [52 focused tests and 17 Flash tests](/home/lain/reports/lain-deepswe-20261225/ownership/regression.log) passed. This was a targeted check. No full repository suite ran.

[Firefox checks](/home/lain/reports/lain-deepswe-20261225/ownership/browser.log) covered seeking, mobile layout, privacy and outstanding holds. The [older replays](/home/lain/reports/lain-deepswe-20261225/ownership/classic.log) passed with the updated renderer. The four stop views use the journal clock for work, the owner clock for cutoff and outer elapsed time for final container removal. These clocks start at different points. Use the table for closure intervals.

An owner can reject late results and stop new work. A blocked synchronous host operation can still delay teardown. These tests cover cooperative shutdown with an intact supervisor and a scripted provider. They do not prove recovery if the owner dies, a real provider loses contact, a tool produces unbounded output or the host runs out of storage. The disposable ACP fault controls own their containers directly. The successful Harbor control uses Harbor's normal lifetime. Before the [pilot](2026-12-25-deepswe.md#proposed-controls-and-launch-gates), test interruption under the intended live owner, preserve unresolved commitments across attempts, match tool visibility, cap output and storage and freeze budgets.

Read-only checks on the host use the private evidence directory.

```sh
cd experiments/world-search/observatory/deepswe
z=/home/lain/reports/lain-deepswe-20261225/ownership
hpy=/home/lain/.local/opt/harbor-eval/bin/python3
"$hpy" -B audit_stop.py "$z"/{timeout-aw9o3epn,disconnect-snwv6bxq,tokens-marh5oc8,calls-m9akbykq} | cmp - "$z/audit.json"
"$hpy" -B audit_combined.py "$z/proof"/{ddb-eodn2n_w,reverse-m514no_5,acp-vlgynfh_} | cmp - "$z/proof/audit.json"
"$hpy" -B "$z/check_exit.py" | cmp - "$z/exit.log"
python3 -B "$z/../assembly/check_archived.py"
```
