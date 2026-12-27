# Cost of a custom Lain continuation

December 27, 2026. **The same custom plan processed six observations in 101.533 seconds, down from 152.622 seconds.** The 51.089 s saving is 33.5% of the original elapsed time. The only functional change was how Lain gathers worker rows. The same grant at 50 s and the same five-minute redirection at 51 s occurred on the controlled task clock. Both paths spent four calls from the simulated budget. Neither sent a model request.

| Elapsed time across six observations | [Original](/home/lain/reports/lain-deepswe-20261225/review-backlog-20261227/custom/native.log) | [Corrected](/home/lain/reports/lain-deepswe-20261225/isolated-cost-20261227/final/custom.log) |
| --- | ---: | ---: |
| Full process | 152.622 s | 101.533 s |
| Isolated result evaluation | 75.410 s | 44.924 s |
| Of which, extending the world | 75.398 s | 44.914 s |
| Installed Lain offer transformation | 11.659 s | 11.439 s |
| Remaining wall time | 65.553 s | 45.170 s |
| Observations reusing the isolated evaluator | 3 | 4 |

[The controller receipts](/home/lain/reports/lain-deepswe-20261225/isolated-cost-20261227/final/custom.jsonl) match the [original inputs, outputs and settlements](/home/lain/reports/lain-deepswe-20261225/review-backlog-20261227/custom/native.jsonl). Extension accounts for 30.484 s of the saving and is part of result evaluation. The remaining wall time includes process startup, cold restoration, validation, the ledger and shutdown. It fell by 20.383 s. The measurements do not identify how much of that change came from higher reuse. For the individual rejection, extension fell from 15.755 s to 9.444 s.

**The earlier 78.755 s version failed a late binding check.** It could start before the mapper arrived. Its timing is excluded. The corrected build requires the mapping function in the initial state. Both directions of late arrival then passed.

This is a single comparison between local processes. The declaration is hand-written. [The direct supervisor](2026-12-27-review-backlog.md) still took less time on these observations. No live solver, official grade, reliability estimate or matched comparison with Autolith or Heuristic follows.

## The Lain change

[The milestone constructor](../experiments/world-search/observatory/milestones.lain) maps a worker vector into task records on opening. On each later observation it reconstructs the records from the current register columns, the role order and the program's own vocabulary. The original expression was `(step:build jobs make (data:vector))`. The [optional profile](../experiments/world-search/observatory/deepswe/stage_collected.py) wires `(step:collect jobs make)` into this single call site. The original recursive builder is still available for general-purpose networks.

[The new operation](../experiments/world-search/observatory/collect_rows.lain) takes a vector and a Lain network from an item and its zero-based index to a settled row. It returns an ordered vector, keeping duplicates. The empty vector returns immediately. The mapper and the input vector are explicit inputs to the initial state. The [existing continuation runner](../experiments/world-search/search/adapter.clj) can reuse its visit application inside this traversal. Each row has its own argument. Each wake gets a fresh traversal. This follows the higher-order traversal in SICP §1.3. Neither the scheduler nor the running strategy moves into the host.

The [binding test](../experiments/world-search/observatory/deepswe/check_collected.clj) forks the same open declaration twice. In one direction the child supplies the missing data. In the other direction the child supplies a missing network. The parent stays pending. The [results](/home/lain/reports/lain-deepswe-20261225/isolated-cost-20261227/final/both.json) include rows in the original order with their indices and captured label, and both addition and subtraction over the same elements. This check covers late arrival at the two input ports. It does not establish that a mapper can suspend internally, return a pending port or export a new closure from the runner. Use the existing general builder for those cases.

## Verification method

The [six-observation driver](../experiments/world-search/observatory/deepswe/check_busy_review.clj) uses a real isolated evaluator and the same [custom Lain continuation](../experiments/world-search/observatory/fixtures/queued_review.lain) as the prior test. It reuses the saved rejection. The time of the older response, its yield and the follow-up direction are controlled. Compare process times including startup and shutdown. Timing within the scheduled scenario uses a virtual clock. The [second driver](../experiments/world-search/observatory/deepswe/check_pending_deadline.clj) opens from the start with three slots and a [different controller](../experiments/world-search/observatory/fixtures/deferred_review.lain).

The [read-only audit](../experiments/world-search/observatory/deepswe/audit_collected.py) compares records in sequence, excluding only phase timings and the indicator of evaluator reuse. It checks all four grants and their settlements in the first case, the seven decisions, withdrawal and surviving lease in the second, and the two orders of input arrival. Separate watchdog records preserve the exploratory checks and failures below.

The [staging command](../experiments/world-search/observatory/deepswe/stage_collected.py) prepares a fresh sibling of the frozen workspace. The ordinary endpoint selects the optional profile with `--assembly collected --grants objects --output 32768`. The [ten pair definitions and ceilings](/home/lain/reports/lain-deepswe-20261225/isolated-cost-20261227/final/frozen.json) and [20 mocked client bindings](/home/lain/reports/lain-deepswe-20261225/isolated-cost-20261227/final/bindings.json) match the previous configuration. The profile keeps the direct offer, default settings and installed services unchanged.

Workspace base `55e2c888b9c5ddcfd344da0d9bb95767b8db8915` with local work and unchanged kernel `9f8516b3706a2eaa6b1f8816fc4395dc9ff4af16`. Stack sampling was confined to a private diagnostic copy. The two comparison processes used the uninstrumented worker and the watchdog with two CPUs and 3,072 MiB. No model tokenization or inference was used.

[The audit](/home/lain/reports/lain-deepswe-20261225/isolated-cost-20261227/final/audit.json) and [input and result hashes](/home/lain/reports/lain-deepswe-20261225/isolated-cost-20261227/sources.sha256) cover both controller checks and the late-binding correction. The 20:37 CET [second ledger](/home/lain/reports/lain-deepswe-20261225/isolated-cost-20261227/final/sibling.jsonl) also preserved all seven decisions. Only the expired worker retired. The existing independent request survived and the standby received one 300 s assignment. [The process](/home/lain/reports/lain-deepswe-20261225/isolated-cost-20261227/final/sibling.log) took 94.152 s, [exit 0](/home/lain/reports/lain-deepswe-20261225/isolated-cost-20261227/final/sibling-watchdog.json). Its baseline used an earlier scheduler so this second comparison is functional only. The [six-observation watchdog](/home/lain/reports/lain-deepswe-20261225/isolated-cost-20261227/final/custom-watchdog.json) recorded exit 0 as well.

## Experiment history

The following log preserves the intermediate measurements and failures in reverse chronological order.

## 20:35 CET corrected six-observation result

[The completed ledger](/home/lain/reports/lain-deepswe-20261225/isolated-cost-20261227/final/custom.jsonl) matched every logical field. [The process](/home/lain/reports/lain-deepswe-20261225/isolated-cost-20261227/final/custom.log) took 101.533 s with 44.914 s inside world extension and four reused evaluator observations. [Watchdog exit 0](/home/lain/reports/lain-deepswe-20261225/isolated-cost-20261227/final/custom-watchdog.json). The correct result supersedes the earlier 78.755 s version that failed to wait for the mapper. Repeat the three-slot functional comparison with the explicit input.

## 20:33 CET explicit mapper

[The joint check](/home/lain/reports/lain-deepswe-20261225/isolated-cost-20261227/final/both.json) passed with both delayed data and a delayed function, including two different child functions on one input vector. Parent results remained unresolved. [Exit 0](/home/lain/reports/lain-deepswe-20261225/isolated-cost-20261227/final/both-watchdog.json). Evaluate the same six observations with this version of the installed library.

## 20:32 CET missing mapper

[The corrected test](/home/lain/reports/lain-deepswe-20261225/isolated-cost-20261227/both.edn) reached the order where the rows were already available but the mapper was still unresolved. The traversal captured that function in the visit closure. The initial state did not depend on it, so the first iteration returned an unresolved result. [Watchdog exit 1](/home/lain/reports/lain-deepswe-20261225/isolated-cost-20261227/both-watchdog.json). The first timing remains an intermediate result. Carry the mapper as an input of the initial state, then check both arrival orders, the complete custom ledger and the independent assignment on a new staged tree.

## 20:32 CET rejected test declaration

[The first reverse-order check](/home/lain/reports/lain-deepswe-20261225/isolated-cost-20261227/late.clj) tried to define `answer`, already defined by [the search library](../experiments/world-search/search/choice.lain). The [World rejected the load](/home/lain/reports/lain-deepswe-20261225/isolated-cost-20261227/late.edn) before it could exercise the mapper. [Watchdog exit 1](/home/lain/reports/lain-deepswe-20261225/isolated-cost-20261227/late-watchdog.json). Use a fresh name and check both input orders under the same library. No change to scheduling or the World.

## 20:31 CET three slots

[The second controller](/home/lain/reports/lain-deepswe-20261225/isolated-cost-20261227/sibling.jsonl) opened two workers, kept Right's original request and withdrew only Left at 90 s, then transferred work to Late once with a 300 s assignment at 93 s. Seven decisions and their receipts matched. [Process](/home/lain/reports/lain-deepswe-20261225/isolated-cost-20261227/sibling.log) 89.460 s, [exit 0](/home/lain/reports/lain-deepswe-20261225/isolated-cost-20261227/sibling-watchdog.json). Also check the reverse binding order. Supply a function in each of two child worlds after the input vector is already known.

## 20:30 CET late inputs and multi-worker control

[Two child worlds](/home/lain/reports/lain-deepswe-20261225/isolated-cost-20261227/rows.json) supplied different late inputs to the same parent declaration, preserving duplicates, order, zero-based indices, the captured label and the pending parent. Empty input yielded no rows. [Watchdog exit 0](/home/lain/reports/lain-deepswe-20261225/isolated-cost-20261227/rows-watchdog.json). Also check the existing three-slot deadline declaration. It opens through the milestone constructor from the start, reserves a standby and keeps independent work active across expiry and reassignment. The previous timing for this second example used an earlier scheduler version.

## 20:29 CET ledger and late inputs

[The completed ledger](/home/lain/reports/lain-deepswe-20261225/isolated-cost-20261227/custom.jsonl) matched every input, decision and receipt from the original controlled sequence after removing phase times and evaluator reuse indicators. [The process](/home/lain/reports/lain-deepswe-20261225/isolated-cost-20261227/custom.log) took 78.755 s, [exit 0](/home/lain/reports/lain-deepswe-20261225/isolated-cost-20261227/custom-watchdog.json). Reuse increased from three to five observations. Check ordered mapping including duplicates, an empty vector, a captured value and two late arrivals in distinct child worlds.

## 20:28 CET full ledger

[The new installed profile](/home/lain/reports/lain-deepswe-20261225/isolated-cost-20261227/stage.log) leaves the recursive builder available for general declarations and uses the ordered traversal only where the milestone plan constructs data rows. The declaration, opening source, offer module, timing limits and evidence are unchanged. Compare the [original ledger](/home/lain/reports/lain-deepswe-20261225/review-backlog-20261227/custom/native.jsonl) to a fresh offline evaluator with stack sampling disabled.

## 20:27 CET first change

[The first version](/home/lain/reports/lain-deepswe-20261225/isolated-cost-20261227/flow/trial.lain) replaced the recursive builder with an ordered traversal through `flow:iterate`. [The two-observation check](/home/lain/reports/lain-deepswe-20261225/isolated-cost-20261227/flow/two.log) matched the raw rejection brief with an 8.720 s extension, [exit 0](/home/lain/reports/lain-deepswe-20261225/isolated-cost-20261227/flow/two-watchdog.json). This is only a component measurement. Retain the original general recursive builder for expressions that may return closures. Limit the new traversal to the milestone library's own row reconstruction. Test on independent openings and late inputs before drawing a conclusion.

## 20:25 CET profile

[The sampled process](/home/lain/reports/lain-deepswe-20261225/isolated-cost-20261227/profile.log) ran for 40.207 s, [exit 0](/home/lain/reports/lain-deepswe-20261225/isolated-cost-20261227/profile-watchdog.json). Its first wake used the same direct supervisor request. The second returned the original custom rejection brief. With sampling enabled that extension took 15.766 s. On that observation [991 stack samples](/home/lain/reports/lain-deepswe-20261225/isolated-cost-20261227/samples.json) at a nominal 15 ms interval included 466 with compound object operations, 271 with local binding scans and 116 with application topology scans. Counts are inclusive and sampling perturbs timing. These measurements do not show which Lain function is responsible. Test whether the repeated builder can run through the existing continuation machine while preserving its ordered data and lexical arguments.

## 20:23 CET checkpoint

The [queued review](2026-12-27-review-backlog.md) issued the right grants. Six observations took 152.622 s on the custom path. Extending an already connected world still took 13–17 s per observation. Profile the same archived rejection on a private copy with stack sampling inside the isolated evaluator. Compare changes on the original six observations with samples disabled. Keep the declaration, full offers, clocks, receipts, budgets, lexical bindings and live compound inputs intact. No model or task runs.
