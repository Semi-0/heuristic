# DDB and Autolith reading a large command result

The [next paired check](2026-12-25-retained.md) uses equal inference ceilings and a hidden answer located outside DDB's original memory windows.

December 25, 2026, 19:01 CET. **Both agents received the same 512 bytes in one extra scripted turn, without repeating the command.** The line was near the beginning of a 50,348,053-byte result. Autolith retained the full merged log. DDB retained 131,072 bytes across two streams. This check covers a range available to both. The ten DeepSWE pairs remain unrun.

[Private replay at the read](/home/lain/reports/lain-deepswe-20261225/native-output/view/replay.html#event-7) · [Native audit](/home/lain/reports/lain-deepswe-20261225/native-output/audit.json) · [DDB audit](/home/lain/reports/lain-deepswe-20261225/streams/audit.json) · [Sources and evidence](/home/lain/reports/lain-deepswe-20261225/native-output/sources.sha256)

## What the scripts saw

Three [Autolith controls](../experiments/world-search/observatory/deepswe/native_output_control.py) used the same [commands](../experiments/world-search/observatory/deepswe/stream_sample.py), task checksum and committed 215-byte patch as [two DDB controls](2026-12-25-streams.md). All five received reward 1 in separate Harbor verifiers. The first command deliberately exited 7. Both long previews omitted the target line. Autolith offered a shell log reference and reported 50,342,053 bytes omitted from the 6,000-byte preview. The page script passed that reference to the native resource reader and recovered the line at byte 16,384. DDB read from the first retained stdout window, using a private observation supported by the shared command result.

Select **Autolith · Long with read** at event 7 or **DDB · Long output** at event 29. Advance to see the read in the prompt. Native evidence events use the time of the first model request containing the result. The 81 ms label measures the interval from prior settlement to that request. The DDB read label measures the observation operation itself. These clocks answer different questions. The replay withholds payloads, identifiers and log references.

The task statement already gave the target bytes. **Autolith · Long without read** also passed. Correct grading alone cannot establish that the agent used the feedback or could discover the answer. The [auditor](../experiments/world-search/observatory/deepswe/audit_native_output.py) checks the source, offset, exact page, command order, history, budget ledger, ACP events, task and committed bytes independently. [Nine altered copies](/home/lain/reports/lain-deepswe-20261225/native-output/faults.log) failed. Harbor again warned of overlapping artifact paths. The received patch and verifier report matched.

## Measured times

| Scripted check | Calls | Prompt tokens | Agent s | Handoff s | Verifier s | Full wall s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| DDB short | 5 | 2,416 | 24.449 | 10.741 | 11.671 | 47.887 |
| DDB long with read | 6 | 3,939 | 26.291 | 10.742 | 11.694 | 49.745 |
| Autolith short | 4 | 84,133 | 2.840 | 10.748 | 11.671 | 26.266 |
| Autolith long without read | 4 | 84,608 | 2.971 | 10.765 | 11.683 | 26.438 |
| Autolith long with read | 5 | 106,475 | 3.109 | 10.764 | 11.674 | 26.552 |

Harbor wall includes setup, agent startup, planning where present, tools, collection, transfer, grading and teardown. The long checks with reads differed by 23.193 s overall and 23.182 s in agent time. DDB opened a cold Lain session and coordinated an author and workers. Autolith used a single session. Each Autolith request included 73 native tools. The scripted replies exclude inference latency and can hide the cost of processing longer prompts. These one-off times establish neither a speed ratio for live agents nor a resolution rate on DeepSWE. The [native log receipts](/home/lain/reports/lain-deepswe-20261225/native-output/page-fwwlqmhg/autolith.json) do not independently hash every byte retained inside Autolith.

## Host limits and cleanup

The [adapter](../experiments/world-search/observatory/deepswe/acp_control.py) reuses Wired RPC handling. A [single reader](../experiments/world-search/observatory/deepswe/acp_stdio.py) services both pipes and stdin under the deadline. The local limits are 1 MiB per JSON message and accumulated text reply, 64 MiB total traffic across the three pipes, 100,000 inbound frames and 4,096 protocol events. The adapter retains the first and last 32 KiB of stderr and hashes the bytes it drains. An interrupted channel can have unread bytes. Invalid or partial frames fail the session. These limits apply to the ACP transport, separately from model requests or the native shell log. The native page case delivered 52 ACP frames, 23,474 bytes of stdout and a peak of 12,329 pending stdout bytes. That measures one buffer, excluding parsed objects, the child and the model gateway.

In two separate [metered interruption checks](../experiments/world-search/observatory/deepswe/meter_control.py), the owner confirmed removal 88 ms after timeout and 84 ms after disconnect. Both held 32,673 tokens at cutoff and settled after the scripted final response. A [third check](../experiments/world-search/observatory/deepswe/cancel_acp.py) observed cancellation after 21 ms and removal after 97 ms. [Docker and cgroup inspection](/home/lain/reports/lain-deepswe-20261225/native-output/cleanup.log) confirmed all three additional solver and verifier pairs absent. [76 focused tests](/home/lain/reports/lain-deepswe-20261225/native-output/unit.log) and [17 Flash regressions](/home/lain/reports/lain-deepswe-20261225/native-output/legacy.log) passed. The first replay export failed on an escaped Unicode separator. Writing UTF-8 directly fixed it. [Firefox](/home/lain/reports/lain-deepswe-20261225/native-output/firefox.log) checked all five histories at 1,344 and 390 pixels.

## Settings and remaining work

Heuristic 55e2c88 with local changes, runtime 9f8516b, Wired a0ee540 and the existing Autolith 0.77.3 release pinned at 17f2566. Harbor 0.24.0 on GX10. No kernel changes. Synthetic fixture only, deployed tokenizer, scripted replies with 40 simulated completion tokens per call, qwen3.8-flash-next profile, temperature 1.0, thinking on, xhigh, 131,072 context tokens and 12,288 maximum output tokens per call. Four slots, six-call ceiling and a 120 s control deadline. The grant shared two CPUs, eight GiB, 256 tasks and zero swap. The host and tokenizer sit outside the grant.

For this diagnostic I raised the native total token limit to 131,072 to allow four or five requests with the native tool list. The earlier DDB checks used 66,560. The [initial script](/home/lain/reports/lain-deepswe-20261225/native-output/before-native_output_control.py) supplied the short and long cases. The extension added the distinct page case. No campaign, retry or live generation was involved.

Before a live comparison, check independent terminal usage on the provider, bound aggregate disk use, decide how to handle log regions that only Autolith can access and freeze comparable budgets and strategies. The native metadata here advertises a 64 MiB capture limit. A byte near the middle of this result lies outside DDB's retained windows. Keep that difference visible. See the [pilot criteria](2026-12-25-deepswe.md#proposed-controls-and-launch-gates).

Read-only checks on the evidence host use Bash.

```sh
cd experiments/world-search/observatory/deepswe
v=/home/lain/reports/lain-deepswe-20261225/native-output
u="$v/../streams"
hpy=/home/lain/.local/opt/harbor-eval/bin/python3
"$hpy" -B audit_native_output.py "$v" "$u"/{short-bnuv1hw1,long-_ljat_q9} | cmp - "$v/audit.json"
python3 -B "$v/../assembly/check_archived.py"
```
