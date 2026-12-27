# Offline tools in the two workspace layouts

The later [shared portfolio controls](2026-12-26-assembly.md) preserved the original configuration and input bindings. The reproduction steps now resolve the pre-edit source snapshots.

The [December 26 follow-up](2026-12-26-pilot.md) binds both tool profiles to a supervised assignment with the same clock, limits and pinned initial strategy.

**Both layouts passed the offline project checks for all nine ARM64 images covering ten tasks.** The original matrix passed 16 of 18 checks. Both ytt commands rejected the forced Go 1.25.5 compiler. Separate checks passed with the project's already cached Go 1.25.7. No solver, model or private grading suite ran. The GX10 pilot remains at **0 of 10 pairs**.

[Private replay](/home/lain/reports/lain-deepswe-20261225/toolchains/replay.html#event-10) · [Initial results](/home/lain/reports/lain-deepswe-20261225/toolchains/initial.json) · [Complete audit](/home/lain/reports/lain-deepswe-20261225/toolchains/audit.json) · [Launch gates](2026-12-25-deepswe.md#proposed-controls-and-launch-gates)

## What ran

The [source preparation](../experiments/world-search/observatory/deepswe/tool_sources.py) checked the original image, solver layer, commit and repository and cache trees. Preparing eight new sealed disks took 238.616 s including reading the existing [SCC source](2026-12-25-forks.md), which originally cost 13.216 s. Nine source disks occupied 2,235,424,768 allocated bytes. One cold [Lain World](../experiments/world-search/observatory/deepswe/tool_admission.clj) admitted all nine disks through [storage:reuse](../experiments/world-search/observatory/scratch.lain) in 7.650 s.

The [matrix](../experiments/world-search/observatory/deepswe/tool_matrix.py) used the same non-login shell, clean working tree and [fixed probe](../experiments/world-search/observatory/deepswe/probe.py) on both sides, serially with the DDB layout first. Only loopback was available. No agent instructions or grader inputs entered the containers. Each side had 2 CPUs, 8 GiB, 256 process slots, no swap and 20,480 MiB of writable space in total.

- DDB opened a collector and four private workspaces. The [temporary grant](../experiments/world-search/observatory/workspace_probe.py) gave the tested branch 1 CPU, 4 GiB, 128 process slots, 3,640 MiB of disk and 456 MiB of temporary space. Four other workspaces stayed open.
- The native collector had 2 CPUs, 8 GiB, 256 process slots, 20,024 MiB of disk and 456 MiB of temporary space. Autolith setup ran with the real client mounts and a disconnected model socket.

## Measured times

Times in seconds. Tool time includes shell checks. Wall time includes disk provisioning, container setup, tool time and retirement. Both columns exclude shared source preparation and Lain admission. HTTPX covers two tasks on one image.

| Image | DDB tool | DDB wall | Native tool | Native wall | Result on both |
| --- | ---: | ---: | ---: | ---: | --- |
| SCC | 31.564 | 35.501 | 22.582 | 23.451 | Go build passed |
| HTTPX | 1.003 | 3.673 | 0.934 | 1.442 | Python checks passed |
| Anko | 24.728 | 27.582 | 18.172 | 18.808 | Go build passed |
| Optique | 0.428 | 4.554 | 0.380 | 1.144 | Node reporter and pnpm passed |
| CSSTree | 0.667 | 3.551 | 0.839 | 1.489 | Module, reporter and Mocha passed |
| gql | 0.922 | 3.730 | 0.877 | 1.427 | Python checks passed |
| Obsidian | 0.576 | 4.271 | 0.609 | 1.397 | Jest and reporter passed |
| ytt with forced local Go | 0.252 | 5.352 | 0.183 | 1.187 | Compiler too old |
| Wasmi | 69.864 | 81.079 | 61.633 | 63.934 | Rust test binaries compiled |
| ytt with cached project Go | 38.283 | 43.237 | 29.845 | 30.940 | Go build passed |

The [first matrix](/home/lain/reports/lain-deepswe-20261225/toolchains/matrix/terminal.json) took 284.824 s. The separate [compiler diagnostic](/home/lain/reports/lain-deepswe-20261225/toolchains/project-go/terminal.json) took 74.350 s. Only the diagnostic removed `GOTOOLCHAIN=local`. The proxy stayed off. The failed ytt rows remain visible. Rust compiled the same 54 packages in a different order with different elapsed times. Other paired streams were byte-identical. Python checks covered imports, pip dependency checks and pytest availability. No project test suite ran.

Summing the nine passing rows gives 168.035 s tool and 207.178 s wall for the DDB layout versus 135.871 s tool and 144.033 s wall for native. The differences between wall and tool time were 39.142 s and 8.162 s using unrounded values. This measures workspace overhead in a single fixed order. The active commands had different CPU grants and may have seen different cache warmth. It cannot establish a solver speedup or resolution rate.

## Shared tool information

All nine pairs agreed on paths or absence for 21 names. No image exposed `rg`. Only the two Python images exposed `pytest`. A generic [Lain network](../experiments/world-search/observatory/capabilities.lain) keeps the common present and absent names. Its [offline evaluation](../experiments/world-search/observatory/deepswe/tool_brief.clj) took 8.375 s cold for all nine and an asymmetric control. Unknown or conflicting names disappeared from the control. These observations describe PATH at setup. They do not prove every command operates identically through each client.

The opt-in [tool profile](../experiments/world-search/observatory/deepswe/tool_facts.py) requires passing observations from both layouts, equal paths, an exact command vocabulary and matching workspace identities. [Assignment](../experiments/world-search/observatory/deepswe/task_owner.py) and [verification](../experiments/world-search/observatory/deepswe/submission.py) use the same [task constructor](../experiments/world-search/observatory/deepswe/task_input.py). Only names enter the task. The prompt digest covers the new text. The original task body, collection command, deadline, base and grader image stay intact. Omitting the profile preserves the previous contract.

The [binding test](../experiments/world-search/observatory/deepswe/test_tool_facts.py) read the ten pinned instructions into memory and stopped each client before solver startup and each grading path before reading verifier inputs. All [twenty bindings](/home/lain/reports/lain-deepswe-20261225/toolchains/bindings.json) agreed across clients and after serialization and reconstruction. This checks the shared task text. Each client still constructs its own system and tool messages.

## Verification and limits

The [receipt audit](../experiments/world-search/observatory/deepswe/audit_tools.py) rechecked source digests, clean baselines, tool streams, disk ownership, all 60 tool retirements and zero calls. Read-only host inspection found no remaining control containers, resource groups or mounts. The [local replay](../experiments/world-search/observatory/deepswe/tool_replay.clj) passed [Firefox checks](../experiments/world-search/observatory/deepswe/tool_replay.cjs) at 1344 and 390 pixels. [Focused regressions](/home/lain/reports/lain-deepswe-20261225/toolchains/final-reg.log) passed 178 DeepSWE and 17 Flash tests. The [archive check](/home/lain/reports/lain-deepswe-20261225/toolchains/archived.log) verified 26 earlier manifests against preserved snapshots.

Heuristic 55e2c88 with local changes, Lain runtime 9f8516b, Wired a0ee540 and Autolith 0.77.3. [Source and receipt manifest](/home/lain/reports/lain-deepswe-20261225/toolchains/sources.sha256). No inference, context window, generation sampling or kernel changes were involved. Before the paired pilot, bind the selected DDB policy, both resource budgets and the common prompt to the same timed assignment path. Charge workspace startup, planning, feedback, collection and verification. The live strategy revision question remains open independently.

```sh
cd experiments/world-search/observatory
root=/home/lain/reports/lain-deepswe-20261225/toolchains
hpy=/home/lain/.local/opt/harbor-eval/bin/python3
cd deepswe
python3 -B "$root/../assembly/check_archived.py" toolchains
"$hpy" -B audit_tools.py "$root" | cmp - "$root/audit.json"
"$hpy" -B test_tool_facts.py "$root" | cmp - "$root/bindings.json"
python3 -B "$root/../assembly/check_archived.py" | cmp - "$root/../assembly/archived.log"
"$hpy" -B -m unittest -q test_tool_matrix test_tool_facts
```

## Initial record

December 25, 23:40 CET. The toolchain check is testing project tools in the two isolated workspace layouts. It uses no model, task prompts, hidden checks or solver attempts.
