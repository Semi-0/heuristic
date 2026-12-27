# Supervision through the standard portfolio client

[Follow-up on deadline and review continuity](2026-12-27-portfolio-guard.md) uses the same archived revision in a new staged profile. The original measurements below describe the earlier unsupervised replacement.

[Open the private goal graph](/home/lain/reports/lain-deepswe-20261225/portfolio-session-20261227/replay.html) · [Journal](/home/lain/reports/lain-deepswe-20261225/portfolio-session-20261227/handoff/events.jsonl) · [Slot ledger](/home/lain/reports/lain-deepswe-20261225/portfolio-session-20261227/handoff/leases.jsonl) · [Hashes](/home/lain/reports/lain-deepswe-20261225/portfolio-session-20261227/sources.sha256)

The planner saw the rejection **8.888 seconds** after DDB backjumped. The replacement worker saw it **11.479 seconds** after the backjump. The planner answer was recorded on a [previous Flash check](2026-12-27-plan-transfer.md). The opening, workspace commands and first failed proposal were supplied by the [controlled test](../experiments/world-search/observatory/deepswe/check_milestones.py). The archived answer selected one of two candidates. This checks execution and context transfer. It leaves open how often a fresh planner would make a useful change in time.

| Wall seconds | Observed event |
| ---: | --- |
| 19.894 | First planning grant, including startup |
| 29.231 | The opening names Right for a three-minute step and leaves Tool idle with no deadline |
| 38.696 | Right receives a grant |
| 41.054 | The patch fails and DDB records a backjump |
| 49.744, 49.943 | The plan pauses Right and requests review. The planner receives the scoped evidence with the current plan and states |
| 52.408, 52.533 | The revised plan grants Late and its context receives the same rejection |
| 55.508, 55.739 | Verification, then closure with all four slots idle |

Scheduling took 55.4% of this controlled wall time. One review decision took 8.544 s. This fraction includes no provider latency and cannot be carried over to a live task. The [live predecessor](2026-12-27-supervised-flash.md) used a supplied timeout rule, with proof at 200.792 s and settlement at 438.520 s. Here the answer arrived before the timeout. The optional backup did not fire.

## Which decisions belong to Lain

The [planner guide](../experiments/world-search/observatory/milestones.txt) describes a direct opening or an agent program. [Milestones](../experiments/world-search/observatory/milestones.lain) constructs both the opening tasks and the register reader from one ordered vector. A control consumes tasks, fresh events and a board, and returns tasks. `step:backup` takes such a control and returns one with the same signature. The original control runs first. Only an idle candidate can be assigned on a missed review. A stop in that plan wins over the timeout.

The opening in this check pauses Right on a refutation. The [saved answer](/home/lain/reports/lain-deepswe-20261225/portfolio-session-20261227/handoff/replies.json) supplied the revision below, verified against the earlier trace and accepted journal by digest.

```clojure
(define candidates (data:vector "late" "tool"))
(define plan (plan:attempt 1 candidates))
```

This is a full replacement. The new plan keeps DDB evidence and the planner's journal. It does not inherit the old clocks or team. The direct supervised opening has a 15-minute limit for the opening decision and for each assigned milestone, a one-minute review cadence when slots permit, and two minutes for a review. Pause keeps the original deadline. A new assignment sets a new deadline. A custom program such as the replacement above can leave the supervised protocol entirely. The task-wide limit still applies. The compact constructor stores the declared job goals and an empty reply. A broader reply vocabulary needs the lower-level [step:watch](../experiments/world-search/observatory/supervision.lain) with explicit tables.

## Integration and reproduction

The [source patch](../experiments/world-search/observatory/deepswe/portfolio-session.patch) makes both profiles use the ordinary DDB client and existing owner. The [channel binding](../experiments/world-search/observatory/portfolio_ports.py) takes a send operation and returns a send operation. A manifest without ports gets the original operation. The installed names select the fixed composition `deliveries(audience(registers(send)))`. One solve owns one queue and register bank. Admission checks the saved assembly against installed files, including its ports, before any work. The host can expose observations, project a turn or retire a pending delivery. It supplies no choice of worker, tactic or deadline.

The original 731 SCC hashes and both local Flash manifests still match. The [candidate](/home/lain/projects/lain-portfolio-session-20261227/experiments/world-search/observatory/deepswe/) is separate from the frozen client. To reproduce it offline from the workspace root with the local evaluation Python, use a fresh sibling of the workspace so the embedded runtime stays in place.

```bash
set -euo pipefail
umask 077
stage=$(mktemp -d ../lain-portfolio.XXXXXXXX)
mkdir "$stage/experiments"
cp -a src "$stage/"
cp -a experiments/world-search "$stage/experiments/"
patch="$PWD/experiments/world-search/observatory/deepswe/portfolio-session.patch"
git -C "$stage" apply --check "$patch"
git -C "$stage" apply --whitespace=error "$patch"
cd "$stage/experiments/world-search/observatory/deepswe"
PYTHONPATH=.:.. /home/lain/.local/opt/harbor-eval/bin/python3 -B -m unittest -q \
  test_portfolio_ports test_assembly test_pilot test_pending_deliveries test_policy_registers
```

A [fresh reconstruction](/home/lain/reports/lain-deepswe-20261225/portfolio-session-20261227/reconstruction.log) matched all ten source files byte for byte and passed 23 focused tests. The [admission tests](../experiments/world-search/observatory/deepswe/test_portfolio_ports.py) cover JSON restoration, malformed or changed ports, state isolation and measurement conflicts. The replay matched the redacted projection on all 44 events from 108 journal records. The [browser checks](/home/lain/reports/lain-deepswe-20261225/portfolio-session-20261227/final-browser.log) covered the source, paused state, directed edges, proof and timeline at 390 and 1344 pixels. The standalone file has no external requests. There was no deployment.

In the staged tree `pilot.client("ddb", assembly="milestones")` selects this profile. Both catalogues preserve the original ten task pairs, order, storage, runner, model and limits. Only assembly and policy settings differ. The model configuration remains qwen3.8-flash-next with thinking enabled, a 32,768-token per-call ceiling for DeepSWE and a separate 1,800-second grader allowance. Neither catalogue provisions a task. [SCC](2026-12-27-scc-pair.md) remains ungraded with two unsettled streams and no matched Autolith result.

## Completed handoff

The [watchdog receipt](/home/lain/reports/lain-deepswe-20261225/portfolio-session-20261227/handoff-watchdog.json) shows exit 0 with no interruption. The [audit](/home/lain/reports/lain-deepswe-20261225/portfolio-session-20261227/handoff/audit.json) accepted four grants, two plan installations and one DDB backjump. An independent reapplication of the fixed local patch passed. Time from entry to proof was 55.508 s. The session closed at 55.739 s, with five orders totaling 30.864 s. Controlled replies account for zero provider calls. No claim about model latency or DeepSWE performance follows from this timing.

## Initial checkpoint

December 27, 14:01 CET. The [live standby check](2026-12-27-supervised-flash.md) used a Python subclass that the DeepSWE owner's exact class check would reject. A [staged source tree](/home/lain/projects/lain-portfolio-session-20261227/experiments/world-search/observatory/) based on workspace `55e2c88` with local work and embedded cells `9f8516b` keeps the closed SCC inputs intact. The candidate binds effect ports when a named portfolio is installed. No program can choose a file or a host function.

The [ordinary supervision profile](/home/lain/reports/lain-deepswe-20261225/portfolio-session-20261227/supervision-bindings.json) and [milestones profile](/home/lain/reports/lain-deepswe-20261225/portfolio-session-20261227/milestones-bindings.json) each passed the 20 offline DDB and Autolith client bindings across all ten prepared tasks. The inspection stops before provisioning or inference. Both use the SCC budgets of four slots, 512 calls, 131,072 context tokens, 32,768 output tokens, 67,108,864 aggregate tokens, xhigh thinking, temperature 1, a two-hour checkpoint and a three-hour task deadline.

A [controlled OpenSession handoff](/home/lain/reports/lain-deepswe-20261225/portfolio-session-20261227/handoff.log) started with a 4,096 MiB and three-CPU watchdog at `lain-test-6d747a4fffe94b70be2dffcbbb9a3759.service`. It replays one archived Flash response through a standard DDB client reconstructed from JSON. The local harness allows 300 seconds, four slots, nine grants, 131,072 context tokens and a 12,288 output ceiling. All replies are recorded or scripted. The fixture estimates token counts in characters. No live sampling, assignment or campaign retry.
