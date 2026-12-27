# Starting work with one Lain declaration

[Follow-up on a rejected patch](2026-12-26-reserve.md) adds an optional recovery policy. The direct race and measurements below remain unchanged.

December 26, 2026. **Offline only.** A [guided Flash call](2026-12-26-experiments.md#guided-author-choice) exhausted 12,288 output tokens without returning a program. This experiment separates choosing the first workers from writing a strategy for later evidence. It leaves the original profiles intact. Flash has yet to try this interface.

## Contract

A plan consists of an opening policy `Board → Offer` and a continuation `(Rows, Board) → Reply`. A reply can supply the next continuation. The design follows the shared-port composition in SICP §3.3.4. The [World linker](../experiments/world-search/world/program.clj) permits forward references, so the [installed library](../experiments/world-search/observatory/incremental.lain) can wire the open ports before the author binds `plan`. The current board arrives on each wake.

The earlier author interface required four bindings for repeated direct work.

```clojure
(define choose (portfolio:bounded 2))
(define accepted (choose strategy:observations))
(define wake-on (data:vector))
(define on-wake (portfolio:repeat choose))
```

The same policy can now be supplied as `(define plan (plan:repeat (portfolio:bounded 2)))`. An explicit pair instead uses `(define plan (plan:team (data:vector "left" "right")))`. Comments carry instructions to workers. The [opening rule](../experiments/world-search/observatory/deepswe/incremental_initial.lain) admits only an architect before a valid declaration. It offers one correction after a rejection. A missing answer never silently grants a solver. A future solve still pays for each planning turn.

| Composition | What it does |
| --- | --- |
| `plan:run open resume` | Combines any opening policy and wake callback. Both can be new Lain networks. |
| `plan:repeat policy` | Resamples the policy on the current board. |
| `plan:team names` | Uses [agenda dispatch](../experiments/world-search/observatory/agenda.lain) with explicit ordered eligibility. Running work occupies capacity. Unknown and duplicate names fail. Empty means no new grants. |
| `plan:race a b miss` | Offers two probes. On the first shared exit 0, evaluates two positional selectors in sibling Situations and retains the winning source. A single miss leaves the other eligible. Two misses switch to the supplied plan. |
| `plan:reuse a b` | Applies the retained position to a pair, including a different pair. An absent rule cannot allocate. |

After a failed local probe, a worker can send this complete replacement using `revise`.

```clojure
(define plan (plan:race "tool" "late" (plan:team (data:vector "right"))))
```

The miss continuation is itself a plan, so another race can take that place. Its consumed observations are excluded. [Isolated tests](../experiments/world-search/observatory/deepswe/check_incremental.clj) cover a stale success, a reused role, two nested misses, first success in a batch, late capacity, an idle team, invalid input and reuse on another pair. [Test log](/home/lain/reports/lain-deepswe-20261225/incremental/laws.log). Source retention keeps a rule choosing the first or last position. It does not record a proof, save an entire running world or carry an observation into another task.

## What was measured

[The profile](../experiments/world-search/observatory/portfolios/incremental.toml) uses the ordinary portfolio runner, four slots, 24 virtual calls, scripted completions, a local character counter and disposable Git checkouts. No host scheduler, solver bridge or kernel changes. The [scripts](../experiments/world-search/observatory/deepswe/incremental_control.py) fix every reply before execution. In the first three cases only the input location changes. The first worker shares a failed probe, sees the result, then revises the plan to use two workers. That revision is scripted. Both competitors have the same script. After selection the winner issues a separate revision using the retained rule. The fourth case holds one reply until verification.

The task requires committing the product of two integers. A public check and a fresh checkout both require 42. The [audit](../experiments/world-search/observatory/deepswe/audit_incremental.py) reconciles the submitted digest, all continuation tickets, prompts, grants, observations, retained source, handoff and cancellations. The clock includes startup, planning, probes, orders, handoff, the fresh checkout and cleanup. Order costs are inside the wall measurement.

## Results with the revised guidance

December 26, 02:45 CET. All four scripts delivered the same patch digest, produced 42 in a clean checkout and closed with four idle slots. Each used eight scripted calls. Columns show seconds from the start except order cost, which sums all order intervals. First worker and pair are the first request in each group. Selection is the first accepted comparison. The replay clock starts later at ledger opening. For example, tool's selection at 10.75 s in replay was 22.038 s from startup.

| Input and condition | First worker | Pair | Selection | Order cost | Proof | Full wall |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| tool | 14.831 | 18.148 | 22.038 | 8.279 | 28.853 | 28.957 |
| late | 15.166 | 18.388 | 21.356 | 7.354 | 27.788 | 27.939 |
| right after two misses | 15.380 | 18.628 | None | 5.376 | 26.695 | 26.807 |
| late with tool reply held | 14.621 | 17.853 | 20.461 | 7.451 | 26.747 | 26.919 |

- [Tool wins](/home/lain/reports/lain-deepswe-20261225/incremental/final/replay.html#event-17). The opening declaration used one slot. After the failure the next declaration used two. Late missed, tool succeeded, then a later declaration reused the first position.
- **Late wins.** The same programs retained the last position. Verification withdrew the outstanding tool ticket and its result drained without becoming solver feedback. The two positional rules were evaluated on the evidence available at selection. Only one competitor had reported in this case.
- **Two misses.** The program invoked its chosen fallback on right. No branch was retained, so no winner was reused.
- **Held reply.** Late won, submitted and reached proof with tool still pending. The proof cancelled one model lease and its reply retired. That control deliberately delays a scripted reply.

[Audit](/home/lain/reports/lain-deepswe-20261225/incremental/final/audit.json) · [40 focused tests](/home/lain/reports/lain-deepswe-20261225/incremental/final/suite.log) · [Local replay](/home/lain/reports/lain-deepswe-20261225/incremental/final/replay.html) · [Offline reproduction](/home/lain/reports/lain-deepswe-20261225/incremental/final/offline.sh). The replay menu contains each allocation ledger and its separate evidence view. Source and role annotations belong only to the private scripted copy.

[Deterministic replay](/home/lain/reports/lain-deepswe-20261225/incremental/final/cold.log) reconstructed all 30 decisions from the recorded observations and prior source actions. A fresh evaluator took the fifth order in each case. Each proposed order, comparison, retained action and continuation mode matched. The [ledger reader](/home/lain/reports/lain-deepswe-20261225/incremental/final/export.log) checked 100 entries over four sealed ledgers. [Firefox](/home/lain/reports/lain-deepswe-20261225/incremental/final/browser.log) checked all eight views at [1344 pixels](/home/lain/reports/lain-deepswe-20261225/incremental/final/17-1344.png) and [390 pixels](/home/lain/reports/lain-deepswe-20261225/incremental/final/17-390.png), including the source, selected order, reuse links, proof and evidence. [Verify the saved data](/home/lain/reports/lain-deepswe-20261225/incremental/final/check.sh) · [Verification log](/home/lain/reports/lain-deepswe-20261225/incremental/final/check.log).

## Development evidence

- The first declaration used the name `team`, also used inside the existing dispatcher. The [first test](/home/lain/reports/lain-deepswe-20261225/incremental/draft.log) returned an unresolved offer. The one-reply script had no correction. [Renaming the helper](/home/lain/reports/lain-deepswe-20261225/incremental/cases.log) to `plan:team` fixed that case. Two diagnostic scripts used an invalid pool lifetime above eight. The corrected isolated checks used eight.
- The [first early win](/home/lain/reports/lain-deepswe-20261225/incremental/late.log) passed the public check but stopped at workspace release. The old local fixture rejected a pending tool. The [real cleanup path](../experiments/world-search/observatory/workspaces.py) drains it. The new fixture records the drained result after withdrawal. It cannot deliver that result to the solver. No real container cancellation was measured.
- [Four early controls](/home/lain/reports/lain-deepswe-20261225/incremental/audit.json) passed before the prompt change. The shared [briefing](../experiments/world-search/observatory/flash/revision.lain) suggests inviting the architect. That role is outside this profile's worker list. The [updated prompt](../experiments/world-search/observatory/deepswe/incremental_prompt.txt) clarifies the roster restriction and asks the author to keep a worker tip in the program. The fixed replies include that tip. The old [prompt and scripts](/home/lain/reports/lain-deepswe-20261225/incremental/first-version) remain separate. A real author could omit the tip.

## Scope

Heuristic 55e2c88 with [local pins](/home/lain/reports/lain-deepswe-20261225/incremental/final/sources.sha256), Lain 9f8516b. [Twenty offline bindings](/home/lain/reports/lain-deepswe-20261225/incremental/final/bindings.json) match the previous task order and goal hashes. [Stored configuration](/home/lain/reports/lain-deepswe-20261225/incremental/final/settings.json) keeps qwen3.8-flash-next, temperature 1, xhigh thinking, 12,288 output, 131,072 context, 512 calls, 67,108,864 aggregate tokens and four slots. The DDB library, opening, prompt and manifest change. The solver program, runner, storage, native baseline and budgets remain unchanged. No live model, campaign or grade. SCC remains interrupted.

A probe exit is advice. The policy assumes meaningful exit codes and uses the latest eight public events. It may lose an older miss. A worker that never shares a result can still delay a race that has no success. The test establishes neither spontaneous policy improvement nor a reduction in live planning time. The full comparison still needs matched verified successes and overall resolution against historical Heuristic.
