# Worker-first opening for a revisable portfolio

The [shared task adapter](2026-12-26-assembly.md) now installs this portfolio directly. A synthetic Git control verified that a new peer can submit the winning patch while the first worker is still busy. The earlier arithmetic comparison below retains its original source snapshot.

**Worker-first reached proof 4.159 s earlier and closed 2.845 s earlier on one matched, scripted arithmetic problem.** A second request was still occupying a slot at proof. In a separate control a scripted Lain revision expanded the team and its new worker won. The [GX10 pilot](2026-12-26-pilot.md) remains unchanged at 0 of 10 pairs. No live generation ran.

[Private replay](/home/lain/reports/lain-deepswe-20261225/foreground/replay.html#event-3) · [Timing image](/home/lain/reports/lain-deepswe-20261225/foreground/timing-1344.png) · [Revision image](/home/lain/reports/lain-deepswe-20261225/foreground/revision-1344.png) · [Audit](/home/lain/reports/lain-deepswe-20261225/foreground/audit.json)

## The opening

A [previous live diagnostic](2026-12-25-transfer.md) spent 313.925 s on the initial author reservation and rejected its proposal. The [pilot rule](../experiments/world-search/observatory/deepswe/dialogue_initial.lain) can end unverified after two failed author proposals. This experiment asks whether an ordinary worker can advance or even finish while the author is pending.

The [effect prefix](../experiments/world-search/observatory/foreground.lain) maps one effect loop to another. As in the higher-order procedures of Abelson and Sussman’s *Structure and Interpretation of Computer Programs*, §1.3, a network parameter supplies the varying operation. Here it receives the first matching pending row and returns a continuation. The value stays in Lain until the row is available. The [ordinary entry](../experiments/world-search/observatory/deepswe/combined.lain) is `(portfolio:solve work-plan retention ports)`. The [alternative assembly](../experiments/world-search/observatory/deepswe/foreground.lain) wraps that call.

```clojure
(define start (portfolio:foreground (data:take crew 1)))
(start (portfolio:solve work-plan retention ports))
```

- [effect:before-first](../experiments/world-search/observatory/foreground.lain) uses [runner:make](../experiments/world-search/search/runner.lain), receive and [effect:accept](../experiments/world-search/observatory/effects.lain) until the chosen key appears. It handles the first matching row once and returns to the original listener. A failed prerequisite exits before the prefix can grant work. This constructor expects the two-part initialization and listener produced by effect:run. Arbitrary continuations do not necessarily have that shape.
- [portfolio:foreground](../experiments/world-search/observatory/foreground.lain) uses the same order handler for the worker and then for the original invitation. It submits both orders through the existing ledger. The worker's arrival ticket survives the second decision. Afterward the [portfolio runner](../experiments/world-search/observatory/portfolio_runner.lain) handles replies, policy replacement, refutation, learning, retention and proof as before.
- [portfolio:advise](../experiments/world-search/observatory/foreground_policy.lain) maps a policy to a policy. It intercepts a ready list containing only the advisor. A grant requires a running worker, spare capacity, no rejected proposal and room for two more turns under the supplied estimate. This [initial rule](../experiments/world-search/observatory/deepswe/foreground_initial.lain) uses 30,000 tokens per estimated turn. The actual meter enforces the full envelope. Other requests go to the supplied worker policy. Refusing advice preserves active work and spends no model call. The rule does not force advice to happen later.

## Measurements

The [offline controller](../experiments/world-search/observatory/deepswe/foreground_control.py) binds an alternate trusted Lain assembly under a temporary source root. The normal supervisor and worker implementations are unchanged. Each case opens a fresh interpreter, checked session and isolated allocation worker. The arithmetic workspace accepts bounded decimal answers, checks the equation and retains the selected value. Every successful proof has three supporting premises. All controls used the same equation. No repository shell or private verifier was involved.

| Control | First worker request s | Proof s | Wall s | Outside reservations s | Calls | Tokens charged |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Architect first | 18.526 | 22.222 | 22.445 | 16.436 | 2 | 828 |
| Worker first | 13.623 | 18.062 | 19.600 | 14.526 | 2 | 809 |
| Author held until proof | 13.911 | 17.621 | 17.926 | 14.523 | 2 | 809 |
| Rejected rule and repair | 14.103 | 20.669 | 20.909 | 18.854 | 3 | 933 |
| Revised team | 13.989 | 18.592 | 19.177 | 14.862 | 3 | 925 |
| One slot | 13.852 | 17.295 | 17.503 | 17.500 | 1 | 116 |

The first two cases used the same scripted four-second author, two-second solver and one-worker proposal, in that order of controls. Only the invitation order, initial rule and resulting state differed. The first request column records dispatch before context assembly. Proof measures the local verified event. Wall includes interpreter startup, allocation, token counting, solver work, verification, pending usage settlement and close. The preceding construction of the fixture and input files is excluded. Outside time subtracts the union of measured reservation intervals from wall time. It includes runtime, synchronization and teardown.

- Worker-first dispatched 4.903 s earlier. Proof took 18.7% less time and wall took 12.7% less. The reservation intervals overlapped by 0.936 s. The remaining wall difference came from 1.909 s less time outside reservations. In particular, the serial arm evaluated and adopted the policy before solving. Worker-first retired that proposal without using it. Closing after proof took 1.538 s versus 0.223 s. Rounding is independent in the table.
- In the held-author case the solver supplied the correct answer with one outstanding charge of 12,941 tokens at proof. The provider settled and the obsolete rule never became current.
- In the rejection case the author returned an invalid offer. The incumbent preserved the original worker. Its first answer failed, the explanation identified one supporting literal, and the repair packet carried the specific refutation. Only the corrected answer passed.
- In the revision case the isolated proposal changed the width to two. The newly admitted worker verified the answer while its sibling remained pending. The sibling's eventual response had no effect on the proof.
- One slot went to solving. The comparison with the delayed pair is qualitative because this control had no scripted response delay.

## Verification and limits

Six [audited traces](../experiments/world-search/observatory/deepswe/audit_foreground.py) reconciled 13 calls and 4,420 tokens, including 40 simulated output tokens per call. The local Flash tokenizer counted prompts. A loopback fixture supplied every generation. Each case had five calls, 131,072 aggregate tokens, a 131,072-token context, 12,288 output tokens, temperature 1.0, thinking on, xhigh and 150 s total. Two slots were available except for the one-slot control. The [exporter](../experiments/world-search/observatory/deepswe/foreground_replay.clj) replayed every ledger through Lain. All slots returned. The [browser checks](../experiments/world-search/observatory/deepswe/foreground_replay.cjs) covered the timing display, ledgers and evidence streams at 1344 and 390 pixels.

The [first attempt](/home/lain/reports/lain-deepswe-20261225/foreground/early.log) failed before requesting any generation. The [original rule](/home/lain/reports/lain-deepswe-20261225/foreground/first-policy.lain) used data:equal?, which the isolated policy environment lacks. The corrected predicate uses [data:matches?](../experiments/world-search/world/rows.clj) on the roster. The first isolated harness also specified 12 uses per worker, above the supported eight. After correcting that setting the [nine isolated cases](../experiments/world-search/observatory/deepswe/check_foreground.clj) passed, including token, call, capacity and rejection boundaries. [Four OpenSession cases](../experiments/world-search/observatory/deepswe/check_opening.clj) checked failed prerequisites, no advice, cancellation and stale tickets, then selective repair. A second worker proposed the same refuted digest. It received a pruning receipt without another check, then submitted a different verified candidate. The fixture now also validates retention before mutating its winner. [Focused regressions](/home/lain/reports/lain-deepswe-20261225/foreground/final-reg.log) passed 188 DeepSWE and 17 Flash tests.

Heuristic 55e2c88 with local changes, runtime 9f8516b, Wired a0ee540. [Source and receipt manifest](/home/lain/reports/lain-deepswe-20261225/foreground/sources.sha256). The [frozen pilot inputs](/home/lain/reports/lain-deepswe-20261225/toolchains/pilot.json) and all twenty bindings still match. No kernel changes. The test does not establish a live model's ability to write a useful policy, real SWE performance, or faster resolution than historical Heuristic. An author may compete with solvers for inference bandwidth. Isolated arithmetic gives no estimate of that contention.

```sh
cd experiments/world-search/observatory
root=/home/lain/reports/lain-deepswe-20261225
hpy=/home/lain/.local/opt/harbor-eval/bin/python3
(cd deepswe && python3 -B "$root/assembly/check_archived.py" foreground)
(cd deepswe && python3 -B "$root/assembly/check_archived.py" toolchains)
cd deepswe
"$hpy" -B audit_foreground.py "$root/foreground" | cmp - "$root/foreground/audit.json"
"$hpy" -B -m unittest -q test_foreground
```

## Initial record

December 26, 00:05 CET. The worker-first opening is under offline test. The pilot inputs remain unchanged. No live model or benchmark was started.
