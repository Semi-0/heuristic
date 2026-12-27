# Refining a task while another worker continues

Follow-up at 06:13 CET. [Evaluator preparation](2026-12-26-renewal.md) breaks down the 10.638-second rebuild and checks the no-grant case with the final nested implementation.

December 26, 2026. **A worker can add a dependency graph to one existing task while an independent peer keeps its original lease.** A combined replay reproduced all nine recorded Django checkpoints. A separate scripted worker used the ordinary solve endpoint to revise the graph and reach a verified product.

[Flash’s original Django split](/home/lain/reports/lain-deepswe-20261225/goal-refinement/django.html#event-3) · [Scripted worker revision](/home/lain/reports/lain-deepswe-20261225/goal-refinement/replay.html#event-17) · [Desktop](/home/lain/reports/lain-deepswe-20261225/goal-refinement/django-1344.png) · [Phone](/home/lain/reports/lain-deepswe-20261225/goal-refinement/django-390.png)

## Policy interface

```clojure
(define revised (goals:refine tasks "unit" checks))
(define plan (plan:goals revised reports rank))
```

The [refinement network](../experiments/world-search/observatory/history.lain) takes a task vector, a target ID and a nonempty child vector with fresh IDs. It returns another task vector. Children inherit the original prerequisites and keep their own. The original task waits for the children and retains its worker, brief and responsibilities. Downstream steps keep their references to the original task. A child already inside another refinement keeps its immediate parent. The unmodified input is still available for an alternative plan.

An absent target, empty child vector or repeated ID gives `:invalid`. The [goal plan](../experiments/world-search/observatory/route.lain) checks uniqueness and dependency order on the whole graph. It evaluates the current reports, drops unsupported claims and asks the author's ranker which eligible workers to dispatch. The [open guide](../experiments/world-search/observatory/deepswe/open.lain) describes the option. The planner brief and direct-team path are unchanged.

The [allocation boundary](../experiments/world-search/observatory/allocation.clj) checks that a parent label points to a later task with the corresponding dependency. Display data is stripped from the lease offer. Reports cannot verify work. The [observer](../experiments/world-search/observatory/deepswe/observe_pilot.py) exports a parent position in the redacted projection. The [viewer](../experiments/world-search/observatory/deepswe/pilot_view.html) labels those children and supports event bookmarks in offline pages. Only the private replay of the archived declarations embeds Flash source. Hosting was unchanged.

## Reconstructing the historical Django graph

The [earlier replay](2026-12-26-goal-trees.md) evaluated the parent and child separately. The [combined check](/home/lain/reports/lain-deepswe-20261225/goal-refinement/joint.clj) now retains the parent’s source as a Situation, restores it at revision, opens the second exact Flash program in a sibling Situation and combines both returned task trees in Lain. It compares all task fields and the merged open and reported sets with the [journal projection](/home/lain/reports/lain-deepswe-20261225/goal-refinement/stages.log).

| Historical event | Open tasks after that event |
| --- | --- |
| Architect declares the graph | Code map |
| Map received | Probe and draft |
| Probe declares three checks | All three checks and the draft |
| First guard received | Two checks and the draft |
| Second guard received | First-line probe and draft |
| First-line probe received | Original probe and draft |
| Draft received | Original probe |
| Original probe received | Patch |
| Patch received | None |

The [two original replies](/home/lain/reports/lain-deepswe-20261225/goal-trees/archive.sha256) came from `graph-2rum4eoy`, Django 12155, `qwen3.8-flash-next`, temperature 1, thinking on, xhigh effort and 12,288 completion tokens. Both sources were matched byte for byte to the journal. The historical page uses the old journal timestamps and excludes hypothetical continuations. Select a child to inspect its original source. These are declarations and receipts, with no new score or inference.

The replay supplied a controlled mapping from responsibilities to four workers and fed the recorded task IDs back as reports on fresh rosters. At the split all four branches were eligible. Reconstructing the evaluator twice gave the same decisions. The new combinator and binding policy were supplied by the test. The historical Flash author did not choose that API.

Two additional cases changed the recorded inputs. Withdrawing one guard while keeping stale downstream claims reopened only that guard. The original probe and patch became blocked. The draft, map and two other checks stayed reported. Selecting the retained parent with just the map and draft reported restored the four original tasks, leaving only the probe open. Both changes used the same endpoint.

## Scripted solve with an in-flight request

The [fixture and audit](../experiments/world-search/observatory/deepswe/refinement_control.py) use disposable Git repositories, fixed local commands and scripted replies. The author retained the three-step graph in a child Situation. Its first grant invited Left and Right together. The fixture held Left’s first reply until Right’s revision was admitted, deliberately ensuring overlap. Right split the unit task into reading and format checks. The new order kept Left running, granted Right and Late, and left one slot idle. Once both checks reported, Right reported the unit. Tool could submit only after both value and unit were reported.

| Observation | Result |
| --- | ---: |
| Architect request from session start | 13.94 s |
| Initial worker grant | 17.88 s |
| Split admitted | 22.92 s |
| Patch checked | 51.258 s |
| Three-premise verification | 53.096 s |
| Wall through cleanup | 53.188 s |
| Eleven order evaluations within wall | 29.094 s |
| One cold follow-up within order time | 10.638 s |

Eleven scripted requests used a 24-call budget with four slots and a nominal 24 × 131,072 token allowance. The context limit was 131,072 with 12,288 reserved for completion. The fixture counts characters. No live sampling, network, benchmark grader or campaign was involved. Three independent measurements ran once each. The same promoted patch produced 42 in a clean checkout. All leases settled with 13 calls remaining.

The evaluator was replaced before order nine. Its 10.638 seconds include startup, source reconstruction and execution on a new observation. This is a material cost. Other local tests ran concurrently. This fixture adds a worker, a revision, a hold and more decisions than the [previous timing comparison](2026-12-26-goal-batches.md). It cannot quantify a speedup or the cost of refinement alone.

## Failures and verification

An early harness had an unmatched delimiter and then chose a name already bound by the standard library. The next attempt reconstructed the full seven-row vector but left the plan unresolved. Reducing the input to one computed row still failed. Seven directly constructed rows worked. Changing only the check also failed. Selecting callable networks before dispatch in the resolver settled six diagnostic shapes, including the combined graph. A further nested refinement initially stalled. Applying the same approach inside child insertion fixed it. These observations isolate working Lain compositions without identifying a kernel defect.

The timed scripted solve used [the earlier single-level implementation](/home/lain/reports/lain-deepswe-20261225/goal-refinement/measured.lain). The [final isolated replay](../experiments/world-search/observatory/deepswe/check_refinement.clj) matched all 35 lease entries and 11 orders, with forced reconstruction before orders five and nine. It also checked a second level of nesting, inherited dependencies and four invalid inputs. The combined Django replay returned identical projections before and after the nested fix. The replay verifies decisions and does not retime the final implementation.

- All 21 [differential cases](../experiments/world-search/observatory/deepswe/check_goal_batches.clj) passed. Twenty-eight decisions from earlier product and team-selection controls matched, including direct work.
- Seven [tampered copies](/home/lain/reports/lain-deepswe-20261225/goal-refinement/negative.log) were rejected. The tested changes cover stale source, incorrect ownership, loss of a peer, a missing dependency, a false sender, missing feedback and a weakened proof receipt.
- The flow, world and search suites passed 320 assertions in 29 tests. Three allocation tests passed 32 assertions. The focused Python suite passed 56 tests. Firefox at 390 and 1,344 pixels checked both bookmarks, child labels, original source, backward playback, the private fixture and staged feed updates.

Workspace base `55e2c88` with local changes, embedded runtime `9f8516b`, no kernel edits. [Source pins](/home/lain/reports/lain-deepswe-20261225/goal-refinement/sources.sha256) · [Read-only audit](/home/lain/reports/lain-deepswe-20261225/goal-refinement/check.sh) · [Results](/home/lain/reports/lain-deepswe-20261225/goal-refinement/verified.txt). The audit rechecks the previous evidence chain, projections, mutations and private pages, and verifies saved evaluator logs without running the workload again.
