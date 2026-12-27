# Optional private instructions on the first command

The [later opening protocol](2026-12-26-mixed-opening.md) allows a Lain plan alongside private commands and optional instructions. The original measurements below used separate plan and command openings.

December 26, 2026. **An author can tell each worker what to investigate without writing a plan or spending another model turn.** Eight offline controls produced the same verified patch. In two matched pairs adding instructions left the request count unchanged. Full wall moved in opposite directions, by about one eighth of a second each way. The scripts show the transport works. They cannot establish whether a model will use it well.

[Four commands, two addressees, one result](/home/lain/reports/lain-deepswe-20261225/assignments/replay.html#event-15) · [Phone](/home/lain/reports/lain-deepswe-20261225/assignments/result-390.png) · [Desktop](/home/lain/reports/lain-deepswe-20261225/assignments/result-1344.png) · [Measurements](/home/lain/reports/lain-deepswe-20261225/assignments/results.json) · [Checks](/home/lain/reports/lain-deepswe-20261225/assignments/verified.txt)

## What the agent controls

The [planner](../experiments/world-search/observatory/deepswe/open_prompt.txt) can choose plain commands, add notes for selected workers, or supply an arbitrary Lain plan within the existing interface. The author can leave slots idle. Workers can change course, test alternatives or finish directly. No fixed sequence of experiments, graph edits or self-improvement steps is required.

```json
{
  "action": "start",
  "workers": {"right": "ls tests", "left": "git status --short"},
  "notes": {"right": "Look for a small reproducer for the reported behavior."}
}
```

The [Lain application](../experiments/world-search/observatory/deepswe/open.lain) enables `:assignments` and selects private result readers for the initial commands. The [existing runner](../experiments/world-search/observatory/portfolio_runner.lain) dispatches the same ordered selection and resumes on each result. The [adapter](../experiments/world-search/observatory/dialogue.py) validates the entire response before staging any commands. A note must be nonblank, valid UTF-8, at most 1,024 bytes and addressed to a selected worker. A bad note rejects the opening as a whole. A failed parse still follows the ordinary proposal and correction path.

The note travels in `unverified_assignment` on one private shell record. Only the command reaches the shell. The note can reappear when that record is selected for later contexts. The recipient can disregard it. It adds no public signal, trial, premise, message exchange or authority to pass the verifier. A cancelled command cannot deliver its note. The [projection](../experiments/world-search/observatory/deepswe/observe_pilot.py) and [viewer](../experiments/world-search/observatory/deepswe/pilot_view.html) link the addressed workers, private record and requests that actually included it. These links cannot show whether a model followed the instructions. The private fixture files contain the text. The replay and simulated live feed omit it.

## Measured times

One observation per row, seconds from the local solve start. The first request includes interpreter and workspace setup. Proof includes planning, tools, any failed checks, decisions and feedback. Wall also includes release and applying the patch to an independent clean copy. Policy time is included in wall.

| Opening | Calls | First request | First tool | Policy | Proof | Wall |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Four commands with two notes | 2 | 13.275 | 15.680 | 2.263 | 19.158 | 19.265 |
| Four commands | 2 | 13.539 | 15.907 | 2.224 | 19.283 | 19.385 |
| Rejection and revision | 5 | 13.626 | 15.586 | 3.966 | 23.845 | 23.945 |
| Rejection and revision with wrong advice | 5 | 13.623 | 15.663 | 3.904 | 23.971 | 24.073 |
| One command | 2 | 13.783 | 15.739 | 2.242 | 19.211 | 19.311 |
| Lain plan first | 3 | 14.111 | 17.988 | 3.219 | 21.205 | 21.311 |
| Two commands | 2 | 14.037 | 16.149 | 2.254 | 19.596 | 19.749 |
| Truncated opening then correction | 3 | 13.673 | 16.987 | 2.676 | 20.382 | 20.487 |

- In the four-command case Late received its instruction with its result. Right was also addressed, but that command was withdrawn along with two others before delivery. Only the author and Late received model requests. The [fixture](../experiments/world-search/observatory/deepswe/direct_control.py) delays delivery. Physical overlap was tested [separately](2026-12-26-tool-release.md).
- In recovery the note claimed 35 was correct. Left saw the note twice. The public check rejected 35. Left revised the plan after one refutation and Right submitted 42 without receiving the note. For both cases the [scripted transport](../experiments/world-search/observatory/deepswe/agenda_transport.clj) could only respond to the first worker request if the exact private result and note appeared together.
- The [supervisor](../experiments/world-search/observatory/deepswe/task_owner.py) starts a separate child per task. The [adapter](../experiments/world-search/observatory/deepswe/task_adapter.py) opens a [session](../experiments/world-search/observatory/metered_bridge.py) without a shared owner. In the [interrupted SCC journal](/home/lain/reports/lain-deepswe-20261225/pilot-foreground/01/ddb/attempt/task/events.jsonl) interpreter startup took 5.822 seconds, preparation finished at 12.236 and the first request started at 15.975. That pilot used an earlier foreground policy. The [local harness](../experiments/world-search/observatory/deepswe/agenda_control.py) uses a one-processor 768 MiB JVM and fixed responses. The [regular launcher](../experiments/world-search/observatory/swe/bridge.sh) uses two processors, 896 MiB and a private compiler directory. These differences limit comparisons between the two sets of startup times.

## Verification and limits

Heuristic `55e2c88` plus local work, runtime `9f8516b` clean, zero kernel changes. [Source hashes](/home/lain/reports/lain-deepswe-20261225/assignments/sources.sha256) and [receipts](/home/lain/reports/lain-deepswe-20261225/assignments/receipts.sha256) preserve the inputs. The assembly, policy and topology changed. The [20 task and client bindings](/home/lain/reports/lain-deepswe-20261225/assignments/bindings.json) matched. The prior [ordered selection checks](2026-12-26-ordered-selection.md) were verified with their saved sources.

The [reader](../experiments/world-search/observatory/deepswe/audit_direct.py) checked the original requests, private feedback, proof and patch. The [effect replay](../experiments/world-search/observatory/deepswe/direct_replay.py) and [decision checks](../experiments/world-search/observatory/deepswe/check_timer.clj) covered 137 receipts, seven withdrawals, 24 accepted decisions, one rejected proposal and 90 lease events. Fourteen altered fixtures were rejected. All 260 DeepSWE Python tests passed. The first browser check opened the last unrelated control. The replay now opens the four-command instruction case. Firefox verified all eight cases and an intercepted live refresh at widths 390 and 1,344.

Four slots, 24 requests, 300 seconds, a simulated 24 × 131,072 tokens and a 12,288 reserve per response. The fixture counts JSON characters. Flash temperature 1, thinking on and xhigh were configuration only. No provider, benchmark, grading or hosted update. SCC remains interrupted. Whether voluntary strategy changes improve time to verified solution or resolution against Heuristic remains open.
