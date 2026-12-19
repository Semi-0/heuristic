# Flash solo, December 18–19, 2026

**No Heuristic speedup replicated across the six matched assignments.** All five profiles use the same local Flash model in fresh checkouts. Autolith passed all six frozen releases. In the four blocks where both it and baseline Heuristic passed, Autolith finished sooner four times, with a geometric mean baseline-to-Autolith ratio of 3.37×.

| Workflow | Correct files | Exact delivery | Median on correct files | Output tokens | Output limit hits |
|---|---:|---:|---:|---:|---:|
| Heuristic baseline | 4/6 | 4/6 | 36m 22s | 373,781 | 29 |
| Heuristic shared | 4/6 | 4/6 | 41m 52s | 722,078 | 78 |
| Heuristic typed actions | 4/6 | 3/6 | 35m 08s | 303,315 | 6 |
| Wired Pi | 5/6 | 1/6 | 6m 08s | 102,602 | 0 |
| Autolith | 6/6 | 4/6 | 5m 56s | 145,061 | 1 |

A correct release passed every public and held-out check. Exact delivery additionally required a normal exit, no terminal error and exactly the word `ready`. The two Autolith format misses included that word alongside a report. Wired Pi provided extra text three times and hit two assignment deadlines. Medians condition on correct releases, so consider the success counts alongside them.

## Protocol

Two passes used the same three Python library assignments, Aplenty, Snailfish and Almanac. The second pass reversed the client order within each task. This is a solo comparison. Sampling was xhigh thinking, temperature 1 and 8,192 output tokens per request. Each fresh actor had 7,200 seconds including repairs. Heuristic disabled thinking on a single retry after reaching the length limit. A clock runs from launch through public freeze. Hidden scoring and retrospective replay are outside it.

The original window closed after 28 runs. The remaining two used a later last-start cutoff with the same task and runtime fingerprints. Replay reproduced all 30 scorecards without exclusions. No failed run was replaced. The separate direct-command trial uses an explicit shell tool and allowed read batches. It was designed after observing a first-pass failure and contributes no rows to this result.

## What changed

Shared removed the baseline's 2,048-token thinking limit. On 78 length-limited calls it spent 19,421 of its 21,865 elapsed seconds. Typed actions exposed named tools that compile to Lain. It stopped before editing twice when it tried a directory listing alongside a read through a script-path function. On both Almanac attempts, full replay first passed within four minutes but the workers took 13m 30s and 50m 41s to finish. Earlier public success alone was an unsafe stopping rule on Aplenty. Both baseline attempts passed all public checks and failed held-out cases.

All 18 Heuristic sessions closed cleanly. All 100 CLI outputs, including 40 nonzero exits, appeared intact in later requests. Of 734 provider requests, 733 completed and one recorded a failure at the task deadline. The shared output token total is a lower bound. Of 128 native peer shell calls, 126 had results in following model requests. The two missing calls were Pi loops on Snailfish. A separate scripted test replayed both stalled commands with a 60-second default timeout. Each returned an error and accepted another command. The timeout extension is opt-in.

Exact-delivery comparisons qualified only two of six blocks for each Heuristic change. Baseline divided by shared averaged 1.53× geometrically and baseline divided by typed actions 0.96×. In each comparison the new profile won one of the two. The predeclared rule required every matched run to deliver, every pair to improve and the geometric mean to reach 1.10× across all three projects. Client prompts and toolsets differ, and two repeats per project give limited evidence about reliability elsewhere.

## Reproduction

The first five profiles are in [Wired 4e38154](https://github.com/Semi-0/The-Wired/tree/4e38154c7fdd4166eefb32d86d1d692746e23422) and [Heuristic 6f9c693](https://github.com/Semi-0/heuristic/tree/6f9c693866a4d7ef4f382fcffb9effece4922abe). The compiler and runtime pin was `9f8516b3706a2eaa6b1f8816fc4395dc9ff4af16`. Wired Pi used 1.4.0, Autolith used v0.76.0 with prepared dependency images, and the model was `qwen3.8-flash-next`. The release manifest records pre-commit file hashes. Fresh checkouts record new Git commit IDs. Use a new private report directory. Raw prompts, journals and workspaces are kept private.

[Wired results and reproduction](https://github.com/Semi-0/The-Wired/tree/research/flash-solo-20261219/benchmarks/goal-replication/results/2026-12-18-flash) · [Action translation](../src/lain_harness/action_tools.clj) · [Completion transport](../src/lain_harness/completion.clj)
