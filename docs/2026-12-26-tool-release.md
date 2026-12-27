# Following a tool from dispatch to release

[Single-receipt dispatch](2026-12-26-ordered-selection.md) compares this protocol with the same commands and a new Lain receiver. The timings and replay below keep the original sequence.

December 26, 2026. **The winning worker finished while three other shell processes were still alive.** A real Docker check through the default DDB endpoint verified the product, withdrew all three pending receipts and reclaimed the workspaces. The one-command case took 21.959 seconds and the four-command case took 23.490 seconds. In both, the fast command was supplied in advance. The extra commands had no opportunity to improve the answer.

[First confirmed release](/home/lain/reports/lain-deepswe-20261225/tool-release/replay.html#event-29) · [Graph on mobile](/home/lain/reports/lain-deepswe-20261225/tool-release/release-390.png) · [Timeline on desktop](/home/lain/reports/lain-deepswe-20261225/tool-release/timeline-1344.png) · [Timeline on mobile](/home/lain/reports/lain-deepswe-20261225/tool-release/timeline-390.png) · [Measurements](/home/lain/reports/lain-deepswe-20261225/tool-release/results.json) · [Audit](/home/lain/reports/lain-deepswe-20261225/tool-release/verified.txt)

## What ran

The [earlier direct work check](2026-12-26-direct-work.md) held back prepared results. This [control](../experiments/world-search/observatory/deepswe/process_control.py) used the same [open portfolio](../experiments/world-search/observatory/portfolios/open.toml), [Lain runner](../experiments/world-search/observatory/portfolio_runner.lain), [solve endpoint](../experiments/world-search/observatory/deepswe/task_adapter.py) and real [workspace owner](../experiments/world-search/observatory/workspaces.py). The only model responses were a fixed starting assignment and Late's submit action. No worker was required to propose a policy, perform a strategy experiment or request help.

Both sessions opened four network-isolated worker containers and a collector. The one-command script selected Late. The other selected Left, Right, Tool and Late. Late read two inputs and committed 42. A 750 ms observation window in the fast command was identical on both arms. Each competing command made a private decoy commit and then replaced its shell with a 120-second sleep. All five commands across the two cases ran through the production process and pipe handlers. No benchmark tasks were involved.

Acceptance required the same clean committed patch, a successful public check, three supporting premises, a private result for Late alone, no other tool output in evidence, matching grant and continuation replays, and physical release of every container and cgroup. The parallel case additionally required evidence that every command had started before Late finished and all three decoy processes survived the successful check.

## Where the time went

Seconds from the session start unless the row says duration. Durations overlap the cumulative timestamps. Full wall includes initialization, planning, tools, the measurement probe, verification, transfer and removal. The final independent absence check is shown separately.

| Observation | One command | Four commands |
| --- | ---: | ---: |
| Author reply | 15.751 | 16.276 |
| Reply to first launch, duration | 1.037 | 1.804 |
| Opening ticket processing, duration within that interval | 0.424 | 1.176 |
| First command launched | 16.788 | 18.080 |
| Result recorded for Late | 17.616 | 18.937 |
| Result to next model request, duration | 0.780 | 0.796 |
| Product check passed | 19.796 | 21.194 |
| Process observation, duration | 0.051 | 0.202 |
| Three peer releases, duration | 0.188 | 0.174 |
| Policy decisions, total duration | 2.185 | 2.264 |
| Verified handoff | 21.738 | 23.270 |
| Full wall | 21.959 | 23.490 |
| Final absence checks completed | 22.007 | 23.532 |

The observed 1.531-second wall difference includes 0.525 seconds already present at the author's reply, 0.768 more seconds between that reply and first launch, and 0.151 more seconds of instrumentation. The four-command opening delivered five scalar receipts instead of two. Their combined processing time grew by 0.753 seconds. The extra work includes constructing independent continuations before launch. The two policy decisions cost 0.078 seconds more in aggregate. The three peers took 0.014 seconds less to release. One sample per configuration cannot isolate causal costs.

## Physical evidence

[Four-command journal](/home/lain/reports/lain-deepswe-20261225/tool-release/four/events.jsonl) · [One-command journal](/home/lain/reports/lain-deepswe-20261225/tool-release/one/events.jsonl) · [Decisions](/home/lain/reports/lain-deepswe-20261225/tool-release/orders.log) · [Effect replay](/home/lain/reports/lain-deepswe-20261225/tool-release/effects.log)

- The fixture recorded monotonic time inside each worker. The latest start preceded Late's finish by 767 ms. After checking the patch, the owner sampled the other processes and their private Git heads. All three still reported `sleep 120` and the decoy content. Late and the clean collector contained the product. This measures overlapping lifetimes. CPU parallelism and gains on unknown tasks need separate evidence.
- The successful check retired all three continuations at 21.822–21.823 seconds. Their Docker clients returned exit 137 during removal. Left, Right and Tool were released at 21.927, 21.988 and 22.045 seconds. Only the original winner's output reached a worker context. The workspace owner increased Late's grant after the last peer was gone. Publication then released Late and restored all eight resource units to the collector.
- The owner checked the live cgroup allocations at every change. An initial worker had 0.25 CPU, 1 GiB, zero swap and 32 processes. The collector retained four units. Each solve finished with an independent check for all five IDs and their cgroup paths. Both ended with four idle inference slots. No ID was reused.

## Replaying the evidence

In the [viewer](../experiments/world-search/observatory/deepswe/pilot_view.html) choose **Timeline** to see time before the first decision, policy work, model requests, active tools and cleanup. Select a cleanup bar and follow **Tool withdrawal**, **Discarded result** and **Release confirmed**. The first ends the solver's interest, the second marks settlement without evidence, and the third confirms capacity can return. The [projector](../experiments/world-search/observatory/deepswe/observe_pilot.py) sends event positions, durations, role names and exit codes. Container identities, commands, private output and process samples stay out of the feed. The private fixture page includes scripted Lain source. [Firefox](/home/lain/reports/lain-deepswe-20261225/tool-release/browser.log) checked both recordings and intercepted refreshes at 390 and 1344 pixels. No hosted deployment.

The [independent audit](../experiments/world-search/observatory/deepswe/audit_process.py) checks process times, deliveries, resource changes and both final patches. The Lain replays matched 31 receipts, three withdrawals, four decisions and 16 lease events. All 168 recorded journal prefixes matched the final projections. [Twenty altered records](/home/lain/reports/lain-deepswe-20261225/tool-release/negative.log) were rejected. The [252 Python checks](/home/lain/reports/lain-deepswe-20261225/tool-release/final-suite.log) passed.

- Heuristic base `55e2c88` plus [local files](/home/lain/reports/lain-deepswe-20261225/tool-release/sources.sha256), runtime `9f8516b` clean, zero kernel changes. [Receipt hashes](/home/lain/reports/lain-deepswe-20261225/tool-release/receipts.sha256) include both arms. The cached [ARM64 base](../experiments/world-search/observatory/deepswe/arm64.py) resolved to image ID `sha256:12b4433edbd403cd190cecb6c2fd19c8615b9a103df5f4efceb0fdbfa50eb489`.
- Four inference slots, 24 calls maximum, 150 seconds, simulated 24 × 131,072 tokens and 12,288 reserved for each response. The scripted transport counts JSON characters. The unchanged [configuration](/home/lain/reports/lain-deepswe-20261225/tool-release/open.json) specifies Flash temperature 1, thinking on and xhigh for live use. No sampling, provider, official grade, campaign or retry. All [20 endpoint bindings](/home/lain/reports/lain-deepswe-20261225/tool-release/bindings.json) match the previous snapshot. SCC stays interrupted.
- Both sessions used the standard task sandbox with fixed inputs and an extra check of the committed product. They did not exercise a live meter, supervisor recovery, disk volume layout or independent benchmark grader. Autonomous strategy choices, time to first verified solution versus Heuristic and overall resolution remain open.

Recheck the receipts and private replay without Docker, inference or another solve.

```sh
bash /home/lain/reports/lain-deepswe-20261225/tool-release/check.sh
```
