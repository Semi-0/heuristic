# Review one assignment when evidence arrives

[Follow-up with real Flash workers](2026-12-26-arrival-review.md) removed the imposed reply delay. Earlier grants did not produce faster matched verification in the one pair that passed both ways.

[Private goal graph](/home/lain/reports/lain-deepswe-20261225/selective-review/review.html) · [Early review on a phone](/home/lain/reports/lain-deepswe-20261225/selective-review/verified/journal-0-390.png) · [Deadline on a phone](/home/lain/reports/lain-deepswe-20261225/selective-review/verified/journal-1-390.png) · [Audit](/home/lain/reports/lain-deepswe-20261225/selective-review/audit.json)

In one controlled pair on December 26, both scripted teams verified identical patches. A Lain plan that responded to a rejected candidate reached proof **14.706 s earlier** and used one fewer grant. Both teams kept the independent worker's request and original deadline. All roles used fixed replies. The comparison measures these schedules under an imposed delay. It provides no live Flash or Heuristic speed estimate.

## What the planner can express

A `Plan` has an opening offer and a continuation. Both [delegation constructors](../experiments/world-search/observatory/delegation.lain) produce that same type, so catalog, generation, consultation and recovery policies can still wrap them. The primitives are a clock, ordered observations, a vector of jobs and a grant request. The [existing interface](2026-12-26-delegation.md) reviews assignments at expiry.

```clojure
(define timed (plan:delegate jobs 0 remember review))
```

A planner can instead supply a network that picks workers on fresh evidence. Here it uses the public sources of failed checks. An author could respond to an addressed checkpoint, abort an unpromising branch after a cutoff, or keep the current assignment.

```clojure
(define refuted
  (network [live rows state board]
    (data:column (attempts:failed rows) :source)))
(define timed (plan:delegate-on refuted jobs 0 remember review))
(define plan (plan:catalog journal:provenance timed))
```

The [complete executable example](../experiments/world-search/observatory/deepswe/reconsider.lain) uses the same fixed topology for different procedures, as in SICP §1.3, and keeps the result composable like the painters of §2.2.4. The [planner reference](../experiments/world-search/observatory/deepswe/delegated_prompt.txt) describes the optional operation.

| Network | Inputs → result | Observable rule |
| --- | --- | --- |
| `remember` | state, fresh rows, board → state | Update once per new batch. A deadline without new rows passes an empty batch. |
| `watch` | live jobs, fresh rows, updated state, board → worker names | Called only with fresh rows and at least one live job. Repeated names select once. Unknown names confer no grant. |
| `review` | selected jobs, state, board → replacement jobs | Expired jobs precede selected live jobs, each in original order. An overlapping expiry appears once. Returning the same live record keeps its deadline. |

The [history networks](../experiments/world-search/observatory/history.lain) use the ordinary event cursor, partition and ordered row operations. They keep unselected jobs intact, then append the reviewer's replacements. A selected worker can be left idle. Eligible replacements still go through the ordinary lease checks. Lain retains the memory and networks through the continuation. The host sees the requested timer and the bounded offer. No host code chooses a worker, interprets a rejection as a reassignment, or selects a trigger.

## What was measured

[Deadline journal](/home/lain/reports/lain-deepswe-20261225/selective-review/clock/deadline/events.jsonl) · [Early review journal](/home/lain/reports/lain-deepswe-20261225/selective-review/clock/event/events.jsonl) · [Recorded inputs](/home/lain/reports/lain-deepswe-20261225/selective-review/clock/config.json)

| Quantity | Review at deadline | Review on rejection |
| --- | ---: | ---: |
| Public check failed | 22.413 s | 22.632 s |
| Backjump | 23.097 s | 23.322 s |
| First assignment due | 37.704 s | 38.092 s |
| Deadline alarm observed | 37.757 s | Unneeded |
| Late received a grant | 42.071 s | 27.590 s |
| Backjump to replacement request | 18.974 s | 4.268 s |
| Correct candidate checked | 43.620 s | 29.009 s |
| First proof | 45.119 s | 30.413 s |
| Full solver wall | 45.223 s | 30.506 s |
| Scheduling decisions / cumulative time | 5 / 16.652 s | 3 / 8.360 s |
| Context projection | 0.901 s | 0.753 s |
| Scripted grants including planner | 5 | 4 |

The clock covers interpreter startup, planning, projection, tools, waiting, allocation, verification and settlement. Component times are included. The [control](../experiments/world-search/observatory/deepswe/reconsider_control.py) ran the deadline condition first. Each had six available grants, four slots, 131,072 context tokens, a 2,048 output cap, a 786,432-token allowance, a 180 s outer ceiling and synthetic token counts. The first job had a 20 s estimate. Tool's independent assignment had 120 s. Each replacement had 60 s. No provider, benchmark assignment, external repository or official grade was involved.

Right submitted a failing candidate. DDB learned one exclusion and backjumped. The deadline policy granted Right a follow-up that chose to leave. A subsequent empty allocation waited for the timer. The event policy selected Right for immediate review on the next decision. Lain transferred the work to Late without changing Tool's deadline. The [local transport](../experiments/world-search/observatory/deepswe/agenda_transport.clj) held Tool's reply until Late started, so Tool could not win this race. Late's repair required the [exact rejection](2026-12-26-refutation-feedback.md) in the actual prompt. Both patches passed the regression checks, produced three-premise proofs and applied in clean checkouts. Tool's late reply was ignored after proof. All leases and workspaces settled. The result depends on the artificial wait and the fixed choice to leave. Independent useful work, a real model and different estimates could change it.

## Timer correction

The [earlier controls](/home/lain/reports/lain-deepswe-20261225/selective-review/before.json) exposed a drift. The last waiting decision sampled the clock at 28.513 s. The plan asked for 9.480 s until a 37.993 s deadline. Evaluation took 4.265 s. Starting the full delay after acceptance delivered the timer at 42.268 s, **4.275 s late**. The pre-correction pair took 50.095 s and 30.524 s. These results are separate from the table.

The [timer port](../experiments/world-search/observatory/allocation.clj) now accepts `:alarm :sample` for a delay calculated on a sampled board. Delegation and consultation use it. Ordinary `:alarm true` still starts at acceptance. The [runtime](../experiments/world-search/observatory/allocation_runtime.clj) stores a local monotonic sample time outside the author's observations and any saved callback. The [solve port](../experiments/world-search/observatory/solve_port.clj) records the basis. Ready work wins ties, and only the active timer can fire. The final waiting decision took 4.115 s and the timer arrived **53 ms late**. The host clock observation, interpreter sampling and timer delivery happen at different instants. Busy evaluation and ready work can still delay a wake. A deadline initiates review and cannot guarantee a completed replacement by that time.

## Checks and boundaries

- In the [first development check](/home/lain/reports/lain-deepswe-20261225/selective-review/event.log), the author used `timed`, also a local name in the library. A network escaped into an offer and failed the plain-data check. A second scripted planner answer was unavailable. [Changing just the name](/home/lain/reports/lain-deepswe-20261225/selective-review/inspect.log) isolated the collision. Explicit lexical cells now protect the scheduling locals. The example still uses `timed`. The failed run is excluded.
- [Fifteen isolated proposals](/home/lain/reports/lain-deepswe-20261225/selective-review/clock-rules.log) from [the rule checks](../experiments/world-search/observatory/deepswe/check_reconsider.clj) include duplicate and stale windows, another worker's failure, simultaneous expiry, multiple selected names, mixed expiry and early review, and shadowed names. With a 60 s first estimate on the [archived Flash board](/home/lain/reports/lain-deepswe-20261225/worker-choices/flash/2/default/events.jsonl), the event policy proposed Late where the expiry policy proposed Right. These were counterfactual offers. No live prompt changed. The [earlier delegation checks](/home/lain/reports/lain-deepswe-20261225/selective-review/clock-compat.log) also passed. An initial test mistakenly measured a freshly opened plan against another plan's start time. The corrected assertion uses the actual opening board.
- [Reconstruction](/home/lain/reports/lain-deepswe-20261225/selective-review/clock/rebuilt.log) reproduced eight decisions and thirty lease records across both sessions. [Fresh evaluators](../experiments/world-search/observatory/deepswe/check_timer.clj) reconstructed the event continuation at order index 2 and the deadline continuation at 2 and 4. The [audit](../experiments/world-search/observatory/deepswe/audit_reconsider.py) checked the original dispatch, actual messages, failed candidate, retained lease, clock basis, clean result and settlement. [Fifteen altered copies](/home/lain/reports/lain-deepswe-20261225/selective-review/negative.log) were rejected.
- [Allocation tests](/home/lain/reports/lain-deepswe-20261225/selective-review/allocations.log) passed 265 assertions in 19 tests. [216 focused Python tests](/home/lain/reports/lain-deepswe-20261225/selective-review/focused.log) passed. [Browser checks](/home/lain/reports/lain-deepswe-20261225/selective-review/browser.log) covered both new paths and [31 existing replay entries](/home/lain/reports/lain-deepswe-20261225/selective-review/final-views.log) at widths 1,344 and 390. The checks caught duplicate selector keys during development. The [replay](../experiments/world-search/observatory/deepswe/journal_replay.cjs) now checks key uniqueness, worker identity, deadline timing, source and the actual receiving context. The [observer](../experiments/world-search/observatory/deepswe/observe_pilot.py) reports the clock basis and measured timer offset without exposing the private brief. This was a focused verification.
- Workspace base `55e2c88` has local edits. Runtime `9f8516b` is unchanged. [Frozen input checks](/home/lain/reports/lain-deepswe-20261225/selective-review/clock/frozen.log) and [26 source hashes](/home/lain/reports/lain-deepswe-20261225/selective-review/checked.sha256) document the tested files. From the Observatory directory, the local evaluation Python can run `deepswe/audit_reconsider.py` on [the saved pair](/home/lain/reports/lain-deepswe-20261225/selective-review/clock) with `PYTHONPATH=deepswe:.` for a read-only audit.

A live experiment would need a planner that can choose its own trigger, workers able to win from independent branches, and measured time to first verified solution including all settlement costs. The overall target remains comparison against historical Heuristic at matched budgets.
