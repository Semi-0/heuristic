# Sharing a discovery with selected teammates

A worker can now [include a signal and optional note with another action](2026-12-26-action-signals.md). The standalone interface below remains available.

[Direct first commands](2026-12-26-direct-work.md) extend the same application and preserve the original note checks below. A Lain plan is now optional at the first turn.

December 26, 2026. **A worker can attach a note to a signal.** In a local scripted repair the recipient used the note to avoid repeating a probe. All four variants verified the same patch. Directing the note to the solver took six requests and 22.125 seconds, compared with seven requests and 24.156 seconds for a label alone. Sending it to the other teammate left the solver at seven requests.

[Private replay after revision](/home/lain/reports/lain-deepswe-20261225/peer-notes/replay.html#event-33) · [Phone](/home/lain/reports/lain-deepswe-20261225/peer-notes/note-390.png) · [Desktop](/home/lain/reports/lain-deepswe-20261225/peer-notes/note-1344.png) · [Measurements](/home/lain/reports/lain-deepswe-20261225/peer-notes/results.json) · [Verification](/home/lain/reports/lain-deepswe-20261225/peer-notes/verified.txt)

## Worker interface

A worker may send only a short label. It can also name specific teammates and include a finding in the same model response. This example uses one of the four worker names from the [open portfolio](../experiments/world-search/observatory/deepswe/open.lain).

```json
{"action":"signal","name":"assist","to":["tool"],"message":"Input is 6. The independent copy can commit the product. Δ"}
```

The label enters the public decision window as `signal-assist`. The sender and the named teammate can see the text through the existing counted context store. Neither a shell command nor a new plan is required to send it. The action consumes a turn. The installed plan decides what to do next. A message does not grant its recipient a slot or update an inference already in flight.

The [Lain runner](../experiments/world-search/observatory/portfolio_runner.lain) uses `dialogue:address` to ask the application's optional `:peer-readers` network which destinations it allows. Its inputs are the sender and team. Its result is a vector of permitted names. With this port absent, the old action table and permissions stand. The open portfolio authorizes the other workers. An application can restrict the audience using Lain alone. For example, the [separate writing-team check](../experiments/world-search/observatory/deepswe/check_notes.clj) evaluates five combinations with the same request, including the following rule.

```clojure
(define readers
  (network [role team]
    (if (data:equal? role "writer") (data:vector "critic")
      (data:exclude team (data:vector role)))))
```

The [codec](../experiments/world-search/observatory/dialogue.py) requires a complete response with a valid label. A note needs a nonempty list of distinct permitted peers and up to 1,024 UTF-8 bytes of nonblank text. A malformed note invalidates the whole action. The sender receives a private diagnostic. The bridge records the actual sender, label and `unverified_message` in a reader-scoped record. It has no exit code or proof status. A label resembling a conflict remains a label. The [context reader](../experiments/world-search/observatory/context_io.clj) filters the journal by reader before ranking. Recipients can act on a claim, check it independently or ignore it.

## What was observed

Four fresh, sequential [local controls](../experiments/world-search/observatory/deepswe/note_control.py) exercised the default endpoint. Right inspected its private input first. The [scripted transport](../experiments/world-search/observatory/deepswe/agenda_transport.clj) would only send the signal after receiving that exact probe result. A Lain plan assigned Late and Tool together upon the public label. Late was held until proof. Tool used the same ordered set of conditional replies in all four cases. It could commit directly after seeing the exact note or its own probe result. Otherwise it probed. Only the delivered messages after the request header were eligible to match.

The result therefore tests the information path, including an actual change in subsequent work. The response logic was scripted. It cannot establish that an autonomous agent would volunteer a note or put it to good use. These are four variations of one product fixture.

| Note destination | Calls | Probes | First worker | Signal | Solver | Proof | Full wall | Decision time |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| [Label only](/home/lain/reports/lain-deepswe-20261225/peer-notes/plain/events.jsonl) | 7 | 2 | 16.417 | 18.528 | 19.188 | 23.980 | 24.156 | 4.641 |
| [Tool](/home/lain/reports/lain-deepswe-20261225/peer-notes/addressed/events.jsonl) | 6 | 1 | 15.684 | 17.752 | 18.382 | 21.935 | 22.125 | 4.299 |
| [Late](/home/lain/reports/lain-deepswe-20261225/peer-notes/other/events.jsonl) | 7 | 2 | 16.675 | 18.810 | 19.455 | 24.266 | 24.442 | 4.639 |
| [Tool after revision](/home/lain/reports/lain-deepswe-20261225/peer-notes/revised/events.jsonl) | 7 | 1 | 16.269 | 20.022 | 20.665 | 24.492 | 24.718 | 5.245 |

Times are seconds since the solve log opened. Full wall includes interpreter startup, planning, workspace operations, coordination, checks, transfer and retirement. Decision time is the sum of orders within that interval. Calls include the author and the cancelled peer. In the last case Left used an extra turn to replace the first plan before Right began. The other cases kept the author's plan.

Of the 2.032 seconds saved in the addressed case, the solver already started 0.806 seconds earlier. The remaining interval fell from 4.969 to 3.743 seconds. Direct archive time for the note was 5.8–7.4 ms across the three sends. Additional selection, delivery and future prompt time are included in wall and were not separately isolated. One sample per configuration cannot separate timing variation from causal savings.

The [audit](../experiments/world-search/observatory/deepswe/audit_notes.py) checked the original inputs, tool output digests, exact messages, per-reader evidence IDs, decision boards, source, grants, cancellation and three proof premises. In the addressed case only Tool saw the note after Right sent it. Both Tool requests included it. Late saw no evidence. When addressed to Late only its context included the note. Right's private shell result stayed with Right. The solver committed the same product of 42 in every case. The checks and verified patch transfer were independent of the claim. Proof retired the held peer.

## Viewing delivery

Select **Note from Right** in the [private replay](/home/lain/reports/lain-deepswe-20261225/peer-notes/replay.html#event-33). The graph uses the current replay position to distinguish an intended recipient from a request that actually included a note. Follow **Public signal** to see the decisions that could use the label, or **Included for Tool** to inspect a recipient context. Inclusion establishes visibility. It does not generally establish use.

The [projection](../experiments/world-search/observatory/deepswe/observe_pilot.py) emits local indices and role names. The [viewer](../experiments/world-search/observatory/deepswe/pilot_view.html) shows the most recent note on the graph. History retains prior links. Neither feed nor replay exposes message text. The private page contains the scripted Lain source, which can include a signal name. The live feed omits both source and labels. [Firefox](/home/lain/reports/lain-deepswe-20261225/peer-notes/browser.log) checked all four arms and an intercepted feed refresh at 390 and 1344 pixels. No hosted change.

## Scope and reproducibility

- The workspace base was `55e2c88` with local changes. Runtime `9f8516b` stayed clean. The [source manifest](/home/lain/reports/lain-deepswe-20261225/peer-notes/sources.sha256) and [receipt hashes](/home/lain/reports/lain-deepswe-20261225/peer-notes/receipts.sha256) pin this comparison.
- All [20 client bindings](/home/lain/reports/lain-deepswe-20261225/peer-notes/bindings.json) still match the ten prepared assignments. Only the runner, application and topology entries changed in [the new configuration](/home/lain/reports/lain-deepswe-20261225/peer-notes/open.json). The original snapshot remains historical. This configuration specifies Flash, temperature 1, thinking on, xhigh, 131,072 context tokens and 12,288 maximum output for a future live comparison.
- The [offline harness](../experiments/world-search/observatory/deepswe/agenda_control.py) used four slots per solve, 24 calls, a simulated 24 × 131,072 token allowance and a 300-second deadline. Counts used the local JSON fixture. No sampling, provider request, campaign or grade ran.
- [Independent Lain replay](/home/lain/reports/lain-deepswe-20261225/peer-notes/orders.log) reproduced 23 decisions and 81 lease events across 27 requests, forcing seven continuation reconstructions. [Opening checks](/home/lain/reports/lain-deepswe-20261225/peer-notes/legacy.log) covered base rejection, skipped advice, early proof and refused revision without the new port. [Audience checks](/home/lain/reports/lain-deepswe-20261225/peer-notes/peers.log) passed. All [248 Python tests](/home/lain/reports/lain-deepswe-20261225/peer-notes/final-suite.log) passed.
- [Eighteen mutations](/home/lain/reports/lain-deepswe-20261225/peer-notes/negative.log) were rejected. A missing audience initially triggered a key lookup error. The audit now reports changed permissions explicitly. All 449 journal prefixes matched the final projections. The [verification script](/home/lain/reports/lain-deepswe-20261225/peer-notes/check.sh) rechecks previous sources in a temporary tree and reconstructs the private replay without a solve.

```sh
bash /home/lain/reports/lain-deepswe-20261225/peer-notes/check.sh
```

The sender can repeat its own observations in a note. Reader permissions constrain direct delivery and cannot prevent a recipient from later repeating a claim. A context budget can exclude the note. No stale message retraction, guaranteed delivery or automatic trust follows from this interface. The SCC pilot remains interrupted. Time to a verified solution and resolution versus historical Heuristic remain open.
