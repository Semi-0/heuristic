# Starting work with a command or a Lain plan

The author can now [combine commands and a plan](2026-12-26-mixed-opening.md) in a single reply. Either option remains valid on its own.

[Optional private instructions](2026-12-26-assignments.md) let the author tell selected workers what to investigate with their first command.

The [current selection protocol](2026-12-26-ordered-selection.md) sends the complete ordered selection in one receipt. The original measurements below used a separate receipt for each destination and a terminator.

A later [Docker check](2026-12-26-tool-release.md) observed real shell processes using the same opening, including three still running when the product passed. The earlier delayed results below remain synthetic.

December 26, 2026. **The author can choose a first action and team without writing a strategy program.** Six scripted local repairs verified the same patch. In one matched pair the direct opening took two requests and 19.264 seconds. Starting with Lain took three requests and 21.044 seconds. The command in the first reply saved a turn. These single observations cannot estimate a live speedup.

[Four pending tools](/home/lain/reports/lain-deepswe-20261225/direct-work/replay.html#event-14) · [Phone](/home/lain/reports/lain-deepswe-20261225/direct-work/start-390.png) · [Desktop](/home/lain/reports/lain-deepswe-20261225/direct-work/start-1344.png) · [Measurements](/home/lain/reports/lain-deepswe-20261225/direct-work/results.json) · [Verification](/home/lain/reports/lain-deepswe-20261225/direct-work/verified.txt)

## Choice at the same endpoint

The [earlier default](2026-12-26-endpoint.md) required a Lain definition before any worker tool could start. The [open contract](../experiments/world-search/observatory/deepswe/open_prompt.txt) now gives the objective, budget, roster and available interfaces. The author can send a complete object such as

```json
{"action":"start","workers":{"right":"git status --short","late":"ls tests"}}
```

This example selects two private workspaces. Each worker can continue as its result arrives. A single worker, a different subset or all four are equally admissible. An author who wants to define the orchestration can still return Lain, for example

```clojure
(define plan (plan:team (data:vector "right")))
```

The author can also supply new networks. The agent need never request a trial, recruit peers, create a subgoal graph, revise a policy or use DDB to search strategies. Verification, isolation and resource accounting still apply.

- The [open application](../experiments/world-search/observatory/deepswe/open.lain) supplies an optional `:first-work` port. [`dialogue:opening`](../experiments/world-search/observatory/portfolio_runner.lain) takes the roster, a constructor for an effect per destination and a continuation for ordinary proposals. It reads distinct names through shrinking choice sets and posts all selected tickets before waiting for a result. An empty selection uses the proposal path. Applications without the port retain the old opening.
- The [dialogue adapter](../experiments/world-search/observatory/dialogue.py) validates a whole reply before exposing any destination. It retains the command bytes for each ticket. Truncation, duplicate keys and unknown workers cannot launch a prefix. A failed parse leaves the original response for the existing source validator. The [initial policy](../experiments/world-search/observatory/deepswe/open_initial.lain) allows one correction. A truncated direct reply still receives the general program correction message.
- Lain restricts follow-up eligibility to the selected workers, excluding pending or retired workers. A worker can propose an entirely new plan over the available roster. Rejection preserves the old subset. Acceptance lets the replacement allocate beyond it. The [scope check](../experiments/world-search/observatory/deepswe/check_direct.clj) exercised both outcomes in sequence. The [earlier peer signals](2026-12-26-peer-notes.md) remain available for sharing.
- The [graph](../experiments/world-search/observatory/deepswe/pilot_view.html) links **Direct work** to each start, result or withdrawal. A pending command is distinct from a granted model call. The [observer](../experiments/world-search/observatory/deepswe/observe_pilot.py) omits commands, output content and Lain source. The offline replay includes the known scripted source. Firefox exercised six recordings and an intercepted live refresh at both widths. No hosted page changed.

## Measurements

One fresh local solve per row. Times are seconds. First tool and proof are elapsed from the start. Delay is the interval from the final author reply to the first tool, including any intervening worker request. Policy sums measured decision times inside wall time. Full wall includes startup, planning, tool handling, verification, release and checking the patch in a clean copy.

| Opening | Winner | Requests | First tool | Delay | Policy | Proof | Full wall |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Lain first | Left | 3 | 17.835 | 2.792 | 3.110 | 20.945 | 21.044 |
| One command | Left | 2 | 15.675 | 1.031 | 2.254 | 19.171 | 19.264 |
| Two commands | Right | 2 | 16.027 | 1.372 | 2.284 | 19.704 | 19.796 |
| Four commands | Late | 2 | 16.913 | 1.782 | 2.207 | 20.460 | 20.561 |
| Rejection and revision | Right | 5 | 15.996 | 1.070 | 3.973 | 24.462 | 24.568 |
| Truncation and correction | Tool | 3 | 17.402 | 0.541 | 2.549 | 20.832 | 20.985 |

The [fixture](../experiments/world-search/observatory/deepswe/direct_control.py) supplies fixed responses and local operations. The two and four command cases delay delivery of the other results. All tickets started before the first result arrived. After a successful check, the continuation withdrew one and three remaining tickets respectively. The workspace owner drained those jobs before release. Only the author and the winning worker received model requests. These cases demonstrate outstanding independent effects, without measuring simultaneous shell execution, OS cancellation or model throughput. Extra scalar choices cost time. In the four-command case the first tool started 1.782 seconds after the reply.

In recovery, Left submitted 35 from stale input. The public check rejected it. One support was implicated. Left saw the failure, authored a new plan and assigned Right. Right saw the refutation while Left's private result stayed private. Right committed 42. The correction case marked an otherwise complete two-command object as truncated. Neither command started. The next reply chose Tool alone. All six final patches matched and all four slots returned idle.

## Evidence and limits

- Heuristic base `55e2c88` plus local changes. Runtime `9f8516b` clean, zero kernel changes. [Source hashes](/home/lain/reports/lain-deepswe-20261225/direct-work/sources.sha256) and [receipt hashes](/home/lain/reports/lain-deepswe-20261225/direct-work/receipts.sha256) pin the archive. The [configuration](/home/lain/reports/lain-deepswe-20261225/direct-work/open.json) changed the initial plan, author instructions, runner, program, manifest and topology. All [20 task and client bindings](/home/lain/reports/lain-deepswe-20261225/direct-work/bindings.json) match the previous ten prepared assignments.
- The [harness](../experiments/world-search/observatory/deepswe/agenda_control.py) allowed four slots, 24 calls, 300 seconds, a simulated 24 × 131,072 tokens and 12,288 reserved for each response. Counts use JSON fixtures. Flash temperature 1, thinking on and xhigh are configured only. No provider, evaluator, benchmark, grade or live strategy selection was involved.
- [Lain decisions](/home/lain/reports/lain-deepswe-20261225/direct-work/orders.log) replayed 18 attempts, including the rejected opening, and 65 lease events. [Independent replay](../experiments/world-search/observatory/deepswe/direct_replay.py) reproduced [107 receipts and four withdrawals](/home/lain/reports/lain-deepswe-20261225/direct-work/effects.log) through fresh sessions. The [audit](../experiments/world-search/observatory/deepswe/audit_direct.py) checked grants, evidence, proof and timings. All 447 journal prefixes matched the final projections. [20 altered records](/home/lain/reports/lain-deepswe-20261225/direct-work/negative.log) were rejected. [250 Python tests](/home/lain/reports/lain-deepswe-20261225/direct-work/suite.log), [four earlier controls](/home/lain/reports/lain-deepswe-20261225/direct-work/legacy.log) and [browser checks](/home/lain/reports/lain-deepswe-20261225/direct-work/browser.log) passed.
- Two development controls failed before measurement. The [unresolved initial policy](/home/lain/reports/lain-deepswe-20261225/direct-work/dev/first.log) used an unavailable predicate. Matching the ready roster fixed it. The [first response failed to commit](/home/lain/reports/lain-deepswe-20261225/direct-work/dev/second.log) until the opening continuations were registered when constructing the network. A [development check](/home/lain/reports/lain-deepswe-20261225/direct-work/dev/third.log) then passed. The [first independent replay](/home/lain/reports/lain-deepswe-20261225/direct-work/dev/effects-1.log) omitted a valid lease scope and meter port. Supplying a fresh scope and an offline port let the same records replay.
- The interrupted SCC pilot remains interrupted. The [historical author diagnostic](/home/lain/reports/lain-deepswe-20261225/author-choice/audit.json) exhausted its 12,288-token response without visible source. Both new options still need a complete first reply. Whether Flash chooses them effectively and improves time to verified solution at equal or better resolution versus Heuristic remains unmeasured.

Recheck the receipts, previous snapshot and private replay without a solve.

```sh
bash /home/lain/reports/lain-deepswe-20261225/direct-work/check.sh
```
