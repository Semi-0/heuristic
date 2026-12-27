# Checked promotion from a private workspace

The later [tool checks](2026-12-25-toolchains.md) cover all nine images and both layouts, including the failed compiler override. The current archive checker uses preserved snapshots for this report.

December 25, 23:37 CET. **The original SCC verifier awarded 1 to an archived patch after promotion through an isolated branch and collector.** It recorded 31 of 31 target tests and 286 of 286 existing tests passing. All 30,046 submitted bytes matched the archived reference. The timed control took 71.649 s including disk provisioning and cleanup. A separate forced exit recovered four branches with a file open and produced no grade.

[Private replay](/home/lain/reports/lain-deepswe-20261225/promotion/replay.html#event-19) · [Grading](/home/lain/reports/lain-deepswe-20261225/promotion/replay.html#event-44) · [Timing and receipts](/home/lain/reports/lain-deepswe-20261225/promotion/audit.json) · [Launch gates](2026-12-25-deepswe.md#proposed-controls-and-launch-gates)

**Zero of ten DeepSWE pairs.** The [fixed control](../experiments/world-search/observatory/deepswe/promotion_control.py) used the DDB transport with a trusted test process. No solving agent ran. Only the fixture installed a previously verified reference into a disposable repository. No patch or grader input went to a model, Lain policy or subsequent solver. No model calls, sampling, campaign or automatic retries.

## How a candidate reached the grader

1. The [Lain continuation](../experiments/world-search/observatory/workspace_checks.lain) took an ordered roster of immutable candidate identities. It excluded unrecognized and previously rejected identities. It suspended if eligible work was still in progress. The [policy](../experiments/world-search/observatory/deepswe/promotion.lain) supplied the resource request and composed acceptance with the existing [retain and publish continuations](../experiments/world-search/observatory/workspaces.lain).
2. The [temporary grant](../experiments/world-search/observatory/workspace_probe.py) moved three units from the collector to each candidate during its check. One unit represents 0.25 CPU, 1 GiB and 32 tasks. The port checked the committed snapshot before and after the operation and returned the grant when the tool completed. A busy tool retains its grant until cleanup. Five workspaces shared two CPUs, 8 GiB, 256 tasks, zero swap and 20,480 MiB of writable space.
3. The first diff was empty. The next observation still listed that candidate first. Lain skipped it and checked the second. Its offline Go build and patch applicability check passed. The toolchain used two Go build workers under a one-CPU grant, with the module proxy disabled, the toolchain pinned locally and temporary build files on the bounded disk. This validates compilation on one Go project under those settings.
4. Only then did Lain request retention, peer release and publication. A deliberately busy sibling still held a file on its private disk. Its command exited with code 137 after cancellation. The resource group was gone 55 ms after the release request. The [journal](/home/lain/reports/lain-deepswe-20261225/promotion/reference/owner/task/events.jsonl) records the full transition. The collector received the exact committed patch after the selected branch was removed.
5. The common [supervisor](../experiments/world-search/observatory/deepswe/task_owner.py) reconciled the worker exit and collected the patch. A separate, network-disabled verifier used the pinned original image with no workspace mounts. The [independent audit](../experiments/world-search/observatory/deepswe/audit_promotion.py) checked the input and output hashes, all 12,707,918 response bytes, raw reports, CTRF, [reward](/home/lain/reports/lain-deepswe-20261225/promotion/reference/owner/task/grading/verifier/reward.json), clocks, branch ownership and the detached accounting records. The earlier [clean negative](2026-12-25-forks.md#grading-boundary) had scored zero.

## Timing

| Milestone | Seconds from supervisor start |
| --- | ---: |
| Collector admitted | 0.516 |
| First Lain proposal, including cold startup | 9.212 |
| Empty diff rejected | 12.286 |
| Build and applicability accepted | 44.875 |
| Patch promoted | 45.902 |
| Worker submission | 46.034 |
| Collection, retirement and accounting complete | 46.411 |
| Graded | 70.899 |

The [outer clock](/home/lain/reports/lain-deepswe-20261225/promotion/reference/disks.jsonl) includes 0.558 s to provision five private disks and 0.192 s after supervision for release and the final integrity check. It starts with the sealed source and policy decision already available. Their [prior preparation costs](2026-12-25-forks.md#what-the-clock-measures) were 13.216 s and 7.033 s respectively. The control does not measure a fresh solver's end-to-end time.

The five Lain proposals took 0.790 s total, with four continuation reuses. The first and second tool checks took 0.215 s and 32.086 s respectively. Collection took 0.239 s. Independent grading took 24.484 s. These durations are included in the clock above. This single observation cannot estimate solver speed or compare DDB with either Autolith or historical Heuristic.

## Forced exit and trace integrity

In a separate [loss control](/home/lain/reports/lain-deepswe-20261225/promotion/loss/owner/lifecycle.jsonl), a trusted subprocess confirmed a live descriptor on the private disk and exited with code 73. The owner recovered all four branches in 0.313 s after exit. All five mounts closed. Wall time with provisioning and release was 3.687 s. The interrupted path has no submission, verifier or score. Across both controls, host inspection found none of the 11 containers, their cgroups or the private mounts.

The [original abort event](/home/lain/reports/lain-deepswe-20261225/promotion/loss/owner/task/events.jsonl) referred back to the clean collector, skipping two intervening resize events. The parent previously received the child's last event only through a normal handoff. The original trace is preserved and its gap appears in the replay. On interrupted paths the owner now follows complete, linked collector events after reaping the child. This restores trace continuity without granting submission authority. Broken records produce a gap event. The corrected logic recovered both links on the recorded prefix and passed fresh offline process-exit and partial-record tests. No second physical loss control ran.

## Coverage and limitations

[Additional isolated checks](/home/lain/reports/lain-deepswe-20261225/promotion/screen.log) exercised late arrival, a different selected role, rejection of both candidates, exhaustion and a closed cursor. The [first policy check](/home/lain/reports/lain-deepswe-20261225/promotion/policy.log) also ignored an unrelated identity. This combinator remembers refusals within one cursor. A revised candidate must get a new identity. These fixtures used public checks and preset inputs. They do not establish live strategy authorship, a TTMS explanation for every check, or generality across build systems. The policy is opt-in. The normal DDB strategy and default launch configuration are unchanged.

Heuristic 55e2c88 with local changes, Lain runtime 9f8516b, Wired a0ee540. The disconnected test meter allowed one call, four slots, a 131,072-token context, 12,288 completion tokens and a 32,768-token aggregate ceiling. All slots stayed idle. The [source manifest](/home/lain/reports/lain-deepswe-20261225/promotion/sources.sha256) includes pre-edit sources for the physical controls. [25 earlier manifests](/home/lain/reports/lain-deepswe-20261225/promotion/archived.log) reconciled. [170 DeepSWE and 17 Flash tests passed](/home/lain/reports/lain-deepswe-20261225/promotion/reg.log). The [redacted replay](../experiments/world-search/observatory/deepswe/promotion_replay.clj) passed [Firefox checks](/home/lain/reports/lain-deepswe-20261225/promotion/browser.log) at widths 1,344 and 390. No kernel changes.

```sh
cd experiments/world-search/observatory
root=/home/lain/reports/lain-deepswe-20261225/promotion
hpy=/home/lain/.local/opt/harbor-eval/bin/python3
cd deepswe
"$hpy" -B audit_promotion.py "$root" | cmp - "$root/audit.json"
python3 -B "$root/../assembly/check_archived.py" promotion
"$hpy" -B -m unittest -q test_promotion
```

## Initial record

December 25, 23:27 CET. The promotion control is checking forced retirement and delivery of a known nonempty diff. It has no agents, generation requests or new benchmark attempts.
