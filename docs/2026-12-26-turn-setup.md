# Preparing private turn context during the first decision

The [later startup controls](2026-12-26-startup.md) kept the default setup order fixed and compared JVM compilation settings across six pairs.

The later [direct opening](2026-12-26-direct-work.md) changed the first response options and preserved the historical startup checks below.

Later on December 26 the [peer note controls](2026-12-26-peer-notes.md) extended the runner and guide. Their verification script also checks the preserved opening measurements below.

December 26, 2026. **Keep the existing startup order by default.** Overlapping context setup with opening workspaces and computing the first grant brought the first worker forward in eight out of eight pairs. Six pairs finished sooner. With the regular compiler settings the two more complex scripts finished 4.476 and 5.685 seconds later. Each pair is a single local observation. No benchmark or live model ran.

[Private replay with compiler settings](/home/lain/reports/lain-deepswe-20261225/turn-setup/compiled/replay.html#event-6) · [Lightweight replay](/home/lain/reports/lain-deepswe-20261225/turn-setup/replay.html#event-6) · [Desktop](/home/lain/reports/lain-deepswe-20261225/turn-setup/setup-1344.png) · [Phone](/home/lain/reports/lain-deepswe-20261225/turn-setup/setup-390.png) · [Verification](/home/lain/reports/lain-deepswe-20261225/turn-setup/verified.txt)

## Strategy remains the author's choice

The [open endpoint](2026-12-26-endpoint.md) gives the author a goal, a resource budget and a [reference for available tools](../experiments/world-search/observatory/deepswe/open.lain). The [instruction](../experiments/world-search/observatory/deepswe/open_prompt.txt) asks it to minimize time to verification. It can submit a short assignment, define its own networks, change its mind, or keep the same plan. This experiment changes when a private context becomes available. It leaves the strategy and dispatch contract intact.

The same [four scripted answers](../experiments/world-search/observatory/deepswe/open_control.py) exercised distinct choices on the same local repair. All 16 repairs passed the clean base, product and transfer checks with the same patch producing 42.

- **Direct** assigned one worker and left three slots unused.
- **Roster** assigned all four. All four started before the first reply. Proof cancelled the remaining three.
- **Compose** let a worker replace the plan. A peer signalled for help and two more workers became eligible.
- **Recover** changed worker after a failed check, pruned a duplicate and accepted an independent repair.

One charged author call precedes work. The author releases its slot before the workers start. An initial Lain definition is still required. Strategy experiments, use of all slots and revisions are optional. These controls demonstrate the choices the system executes. What Flash would choose unaided remains unmeasured.

## What moved

An [instrumented cold opening](/home/lain/reports/lain-deepswe-20261225/turn-setup/profile/prefix.log) spent 1.192 seconds loading the turn namespace, 0.839 preparing the Lain selection and 0.355 creating the private archive. The same [process on reuse](/home/lain/reports/lain-deepswe-20261225/turn-setup/profile/prefix/events.jsonl) spent about 0.041 seconds on these steps combined. The first grant took 14.415 seconds cold and 3.555 seconds from the reused opening.

The [Lain meter](../experiments/world-search/observatory/meter_limits.lain) composes an eligibility predicate with a resource record using `schedule:prepare`. The shipped record in `meter:prepare` requests only early evaluator preparation. The [tested alternative](/home/lain/reports/lain-deepswe-20261225/turn-setup/concurrent/experiments/world-search/observatory/meter_limits.lain) requests `(data:record :prepare-allocation true :prepare-turns true)` there. This is a startup choice made before a plan exists. Renewal prepares the evaluator separately. Neither choice consumes a model slot.

When requested, the [bridge](../experiments/world-search/observatory/swe/bridge.clj) starts the counted turn port on the existing solve executor after opening the solve session. It joins that job before publishing the first grant, accessing context directly or closing the session. A grant is a promise until the explicit start operation. An abandoned opening creates no private archive. The owner handles publication and shutdown, including startup failure. The [opening tests](../experiments/world-search/observatory/swe/opening_test.clj) cover a delayed opener, direct access, cancellation, failure, missing capability and cleanup.

A [serialized prefix](/home/lain/reports/lain-deepswe-20261225/turn-setup/inline/prefix/events.jsonl) and [overlapped prefix](/home/lain/reports/lain-deepswe-20261225/turn-setup/concurrent/prefix/events.jsonl) passed the same recorded inputs through the regular [bridge launcher](../experiments/world-search/observatory/swe/bridge.sh). Each went through a cold opening, an abandoned one and a reused one. Each produced three distinct scopes, six tickets and two private contexts. We cancelled after the first grant in the two active scopes. No model request started.

| Seconds | Serialized | Overlapped |
|---|---:|---:|
| Cold to first grant, including JVM | 14.060 | 12.769 |
| Reused opening to first grant | 3.795 | 3.848 |
| Entire sequence through exit | 18.500 | 17.289 |

Cold context work took 2.436 and 2.571 seconds respectively. The overlapped grant waited 0.645 seconds for the context. Reuse paid about 1.75 seconds waiting for the evaluator in both cases. Treating all setup work as time saved would overstate the improvement.

## End to end

Each cell shows serialized → overlapped seconds. Author and worker are the first request times from the start of the recorded solve. Proof includes planning, workspaces, tools and verification. Wall includes retirement and patch collection. Policy is total decision time already included in wall. Differences use unrounded times.

| Launcher and script | Scripted calls each | Author | Worker | Proof | Wall | Policy | Wall change |
|---|---:|---:|---:|---:|---:|---:|---:|
| Light direct | 3 | 14.976 → 13.927 | 17.441 → 16.436 | 21.315 → 20.472 | 21.425 → 20.576 | 3.126 → 4.775 | −0.849 |
| Light roster | 6 | 14.111 → 12.452 | 16.825 → 14.994 | 21.235 → 19.310 | 21.531 → 19.658 | 3.385 → 4.764 | −1.874 |
| Light compose | 6 | 14.060 → 13.503 | 16.567 → 16.008 | 23.744 → 23.369 | 23.909 → 23.607 | 4.958 → 6.489 | −0.301 |
| Light recover | 7 | 14.436 → 13.190 | 17.142 → 16.013 | 28.131 → 27.087 | 28.284 → 27.191 | 5.882 → 7.516 | −1.093 |
| Compiled direct | 3 | 14.639 → 12.533 | 17.161 → 15.021 | 20.954 → 18.823 | 21.154 → 19.020 | 3.173 → 3.694 | −2.135 |
| Compiled roster | 6 | 13.899 → 12.143 | 16.485 → 14.804 | 20.608 → 19.027 | 21.007 → 19.413 | 3.436 → 4.134 | −1.594 |
| Compiled compose | 6 | 13.956 → 12.204 | 16.507 → 16.037 | 23.470 → 27.825 | 23.748 → 28.224 | 5.005 → 7.270 | +4.476 |
| Compiled recover | 7 | 14.264 → 12.235 | 17.177 → 16.208 | 27.879 → 33.537 | 28.096 → 33.782 | 5.983 → 8.278 | +5.685 |

Summing per-solve wall gives 95.150 → 91.032 seconds for the [light controls](/home/lain/reports/lain-deepswe-20261225/turn-setup/results.json) and 94.005 → 100.438 for the [compiled controls](/home/lain/reports/lain-deepswe-20261225/turn-setup/compiled/results.json). The paired processes ran concurrently, so those sums describe work across solves. They do not measure elapsed time for the batch.

### Where the extra time went

In the light controls the decision waited under one millisecond for context, but 1.267–1.500 seconds for the evaluator. Requesting the decision earlier gave the evaluator less time to start. With the compiler settings, evaluator waits were about two milliseconds and context waits were 0.315–0.624 seconds. Waiting for setup counts in first-decision time when overlapped. Serialized context work precedes that decision.

[After the first author request](/home/lain/reports/lain-deepswe-20261225/turn-setup/verified.txt), the following intervals account for the two regressions. Receipts measure handling results at the bridge. The remainder includes context delivery, scripted replies, other effects and cleanup. The observations localize the delays. The cause of the slower later processing is unknown.

| Compiled script | Earlier author | Extra receipt time | Extra later decisions | Extra remainder | Wall change |
|---|---:|---:|---:|---:|---:|
| Compose | 1.752 | 3.265 | 1.380 | 1.582 | +4.476 |
| Recover | 2.029 | 4.168 | 1.633 | 1.913 | +5.685 |

## Controls and replay

The [scripted transport](../experiments/world-search/observatory/deepswe/agenda_transport.clj) replaced inference. The [harness](../experiments/world-search/observatory/deepswe/agenda_control.py) used four slots per solve, a 24-call cap, a simulated 24 × 131,072 token allowance and a 300-second deadline. There was no sampling, provider usage, independent grade or measured token throughput. The [frozen endpoint settings](/home/lain/reports/lain-deepswe-20261225/endpoint/open.json) specify Flash with temperature 1, thinking on, xhigh, 131,072 context and 12,288 maximum output for future live comparisons.

The [light launcher](/home/lain/reports/lain-deepswe-20261225/turn-setup/controls.sh) used the usual fixture parent with one active processor and 768 MiB heap. The [second launcher](/home/lain/reports/lain-deepswe-20261225/turn-setup/compiled/controls.sh) reversed which arm launched first for each script. Its [staged changes](/home/lain/reports/lain-deepswe-20261225/turn-setup/compiled/prepare.py) kept scripted transport and used the regular bridge JVM settings, two active processors, 896 MiB heap and a fresh private compiler directory. Compilation is charged to startup. The arms in each pair shared the machine. Scheduling, contention, other offline work, memory peaks and order effects are uncontrolled. We cannot attribute differences between launchers solely to compilation.

The [audit](../experiments/world-search/observatory/deepswe/audit_turn_setup.py) checks preparation intervals, evidence, work, leases and byte-identical patches. It compares decisions after excluding measured timing fields. The [independent Lain replay](../experiments/world-search/observatory/deepswe/check_timer.clj) forced replacement after two uses. All 72 orders and 264 lease events replayed with 24 callback reconstructions across 88 scripted requests. [Twelve altered records](/home/lain/reports/lain-deepswe-20261225/turn-setup/negative.log) were rejected. A plan that uses elapsed time could legitimately choose differently.

The [projection](../experiments/world-search/observatory/deepswe/observe_pilot.py) and [viewer](../experiments/world-search/observatory/deepswe/pilot_view.html) link the first grant back to opening and distinguish duration from time blocked. All 92 prefixes of the compose journal agreed. [Firefox](/home/lain/reports/lain-deepswe-20261225/turn-setup/browser.log) covered both private pages at 390 and 1344 pixels and an intercepted live refresh with redacted signal links. The [projection tests](../experiments/world-search/observatory/deepswe/test_observe_pilot.py) also cover a callback connection on the first order, which previously could overwrite the opening timing. No hosted deployment.

## Failures and reproducibility

An [early attempt](/home/lain/reports/lain-deepswe-20261225/turn-setup/parallel/prefix.log) to extend the selected limits inline produced [an invalid tail step](/home/lain/reports/lain-deepswe-20261225/turn-setup/dev/first-meter.edn) before any grant. The working version merges a resource record. The first scratch shell invocation had a malformed input delimiter and started no solve. A [sandboxed suite invocation](/home/lain/reports/lain-deepswe-20261225/turn-setup/default-suite.log) failed when socket creation was denied. With local sockets available, [245 Python tests](/home/lain/reports/lain-deepswe-20261225/turn-setup/observer-suite.log) passed. The [focused Clojure checks](/home/lain/reports/lain-deepswe-20261225/turn-setup/default-open.log) passed 16 tests with 179 assertions. These checks cover the relevant components only.

The workspace base was `55e2c88` with local changes. Runtime `9f8516b` stayed clean. The package digest alone does not pin the bridge or meter. Use the [source manifest](/home/lain/reports/lain-deepswe-20261225/turn-setup/sources.sha256), [private receipts](/home/lain/reports/lain-deepswe-20261225/turn-setup/receipts.sha256) and [verification script](/home/lain/reports/lain-deepswe-20261225/turn-setup/check.sh) together. The script rechecks the previous endpoint in a temporary source tree and rebuilds both replay pages in memory without invoking a provider.

```sh
bash /home/lain/reports/lain-deepswe-20261225/turn-setup/check.sh
```

The interrupted SCC attempt remains ungraded. The results here establish neither a live speedup nor resolution parity with historical Heuristic. An authorized comparison would need matched inputs and model settings, resource use, full wall to verification, cleanup, and official grades.
