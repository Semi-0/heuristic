# Sharing a finding while work continues

[Response feedback](2026-12-26-response-feedback.md) adds separate transport and plan validation categories. A worker signal cannot manufacture one.

December 26, 2026. **A worker can report what it already knows while starting its next action.** The active Lain plan can dispatch someone else immediately, keep a single worker, or choose another response. No team size, hypothesis, label or strategy revision is required.

[Replay the handoff](/home/lain/reports/lain-deepswe-20261225/action-signals/replay.html#event-23) · [See the backjump](/home/lain/reports/lain-deepswe-20261225/action-signals/replay.html#event-40) · [Phone](/home/lain/reports/lain-deepswe-20261225/action-signals/backjump-390.png) · [Desktop](/home/lain/reports/lain-deepswe-20261225/action-signals/backjump-1344.png) · [Measurements](/home/lain/reports/lain-deepswe-20261225/action-signals/results.json) · [Verification](/home/lain/reports/lain-deepswe-20261225/action-signals/verified.txt)

## What changes for a worker

A worker that found a failing case might send this single reply.

```json
{
  "action": "inspect",
  "command": "git diff --stat",
  "signal": {
    "name": "reproduced",
    "to": ["right"],
    "message": "I reproduced the issue on empty input. Can you check the parser?"
  }
}
```

The observation describes something the worker already discovered. It cannot assert the outcome of the new command. The label is visible to the plan. The optional message goes only to the sender and permitted teammates through the existing context store. The command keeps its normal audience. A label can also travel without text. Standalone signals and actions without signals remain valid.

The [Lain application](../experiments/world-search/observatory/deepswe/open.lain) offers the attachment on private and shared commands, revision, commands with revision, leave and submit. For commands it composes the existing shell with the scheduler. The command ticket is already pending when the plan sees available work. If the direct team has no eligible member, the signal waits on the board until a decision is possible. Other actions retain their original continuations. A revision can still fail validation and a submission still has to pass verification.

The [generic runner](../experiments/world-search/observatory/portfolio_runner.lain) accepts an optional `:with-signal` network. It takes the action table and the continuation for reconsidering work, then returns receipt names and additional handlers. An application can omit the network or choose different bindings. Only the names pass through the [codec](../experiments/world-search/observatory/dialogue.py). The codec validates the complete reply before posting the observation. Duplicate fields, an unauthorized addressee, truncation, invalid text, an internal receipt name masquerading as an action, or an unsupported combination admit neither payload. After decoding, each effect is independent. A report remains an unverified claim even if its command succeeds.

## Controlled comparison

The [six scripts](../experiments/world-search/observatory/deepswe/signal_control.py) use the default DDB endpoint on one local repository problem. Left measured a private input before reporting a finding. Its next command committed a candidate, with delivery of the result delayed by **12 seconds** in all cases. The peer named Tool could use a note to avoid measuring the input twice. Its [scripted transport](../experiments/world-search/observatory/deepswe/agenda_transport.clj) could only match records actually delivered in that request. All cases passed the same independent clean application check for 42.

| Case | Requests | Probes | Report at | Peer starts | Decision time | Proof at | Full wall |
|---|---:|---:|---:|---:|---:|---:|---:|
| Report after command | 6 | 1 | 32.763 | 33.415 | 4.716 | 37.335 | 37.425 |
| Report with command | 5 | 1 | 19.122 | 19.829 | 4.303 | 23.650 | 23.754 |
| Same label, note to Right | 6 | 2 | 19.220 | 19.932 | 4.539 | 24.954 | 25.105 |
| Same report, keep Left | 4 | 1 | 20.093 | — | 3.676 | 35.180 | 35.283 |
| Report, command and revision | 5 | 1 | 19.498 | 20.752 | 4.692 | 24.385 | 24.535 |
| Recover after stale peer result | 6 | 1 | 19.609 | 20.112 | 4.982 | 34.736 | 34.831 |

Times are seconds. Full wall starts at journal opening and includes setup, planning, tool delivery, synchronization, verification, release, clean patch application and final checks. Decision time sums the recorded order durations already inside that wall.

- The first two cases used the same policy and private commands. Reporting alongside the command saved one request and 13.671 seconds of wall. Tool passed the check at 22.085 seconds. The solver withdrew Left's ticket at 22.565 seconds and discarded its output during cleanup. The measured difference includes the imposed delay and ordinary process variation.
- Changing only the note's destination to Right kept the public signal and the grant. Tool received no note and ran an extra probe. The single-worker plan received the same report as the second case, granted no additional work, and later accepted Left's submission. The revision case started with that same single-worker policy. Left supplied a new Lain declaration in the reply and Tool obtained a grant.
- In the last case, Tool's stale copy produced 35. A check failed at 22.16 seconds. DDB recorded one supporting assignment and backjumped at 22.831 seconds. The Lain plan issued no new requests while Left's existing command was pending. Left received its result at 31.775 seconds. Its next context included the public refutation and its own private result. It submitted 42 without restarting the command. The failure identified a bad candidate. The script supplied the choice to return to Left.

## Verification and limits

The [audit](../experiments/world-search/observatory/deepswe/audit_signals.py) checks the source, grants, delivered prompts, scoped evidence, backjump, retirement, proof and digest. [Effect reconstruction](../experiments/world-search/observatory/deepswe/direct_replay.py) and [isolated decision replay](../experiments/world-search/observatory/deepswe/check_timer.clj) reproduced 152 receipts, three withdrawals, 34 orders and 112 lease events. [Writing team checks](../experiments/world-search/observatory/deepswe/check_notes.clj) separately exercised five audience choices and four combinations of signal support and handler availability.

The [observer](../experiments/world-search/observatory/deepswe/observe_pilot.py) links a single action to its command, policy proposal, note, decision visibility and actual context inclusion. The redacted feed omits labels, notes, command contents, replies and source. The offline replay embeds only the audited plan source. A browser check caught a missing link when one order received the signal and the proposed plan together. The [viewer](../experiments/world-search/observatory/deepswe/pilot_view.html) now shows both relationships. Navigation and intercepted feed updates passed at 1344 and 390 pixels. The [local verifier](/home/lain/reports/lain-deepswe-20261225/action-signals/check.sh) checks 662 journal prefixes, six deliberately altered histories and the previous snapshot. All 270 DeepSWE tests and ten bridge tests passed.

The working tree was based on `55e2c88`. Embedded runtime `9f8516b` stayed clean. [Source pins](/home/lain/reports/lain-deepswe-20261225/action-signals/sources.sha256), [receipt pins](/home/lain/reports/lain-deepswe-20261225/action-signals/receipts.sha256) and [endpoint settings](/home/lain/reports/lain-deepswe-20261225/action-signals/open.json) record the exact inputs. All 20 offline client bindings matched. The open application, topology and runner hashes changed. The author prompt, initial policy and library stayed unchanged.

Four slots, 24 calls, a 300-second deadline, 24 × 131,072 simulated tokens and 12,288 reserved for each response. The host JVM used one active processor and a 768 MiB heap limit. JSON character counts stand in for usage. Flash temperature 1, thinking on and xhigh were configuration only. No provider, external benchmark, official grade or hosted change. SCC stays interrupted.

These scripts test delivery and scheduling with outstanding tickets. They do not measure simultaneous builds, live model choices or general speed. In-flight model prompts cannot absorb new messages. The decision window is bounded, context selection can omit a note and the recipient can ignore it. The comparison with historical Heuristic remains open.
