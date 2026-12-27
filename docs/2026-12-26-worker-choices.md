# Live Flash workers and queued verification

The [later delivery audit](2026-12-26-refutation-feedback.md) finds one archived rejection in 21 real worker prompts. It reached the third prompt after the repeated action. The original packets and outcomes are unchanged.

An [interrupted follow-up](2026-12-26-command-continuations.md) tested whether one worker could request verification alongside an edit. Its single completed pair is separate from the five pairs below.

**All five pairs completed.** Flash verified 5/5 repairs with submission priority and 4/5 with the original order. On the four matched successes, the interval from queued reply to completed check fell from 1.427 s to 0.849 s. It fell in all four. Overall time to proof improved in two of four. The differences in inference time were much larger than the scheduling effect.

[Private replay](/home/lain/reports/lain-deepswe-20261225/worker-choices/worker-choices.html) · [Audited results](/home/lain/reports/lain-deepswe-20261225/worker-choices/audit.json) · [Terminal receipt](/home/lain/reports/lain-deepswe-20261225/worker-choices/flash/terminal.json) · [Read-only audit](../experiments/world-search/observatory/deepswe/audit_worker.py) · [Original experiment](../experiments/world-search/observatory/deepswe/worker_control.py)

[Started](/home/lain/reports/lain-deepswe-20261225/worker-choices/flash.started) on December 26 at 17:21:22 CET. The [watchdog](/home/lain/reports/lain-deepswe-20261225/worker-choices/flash.log) `lain-test-a8992ab85eff4d9b8bbcb80fc13e8450.service` exited successfully at 17:31:35 CET. Wall time was 10m 12.931s, including setup and settlement. CPU time was 619.018 s with a 964.5 MB memory peak and no swap. The [completion wake](/home/lain/reports/lain-deepswe-20261225/worker-choices/wake.log) was accepted.

## Outcomes and time

Seconds from the start of each session. Proof is the journal's verified goal. Wall includes startup, planning, inference, coordination, testing, independent patch application and release. A dash means no proof. The two policy columns show the same page-count, label, count, suffix and conversion examples, with fresh Flash generations.

| Repair | Schedule first proof | Schedule first wall | Submission first proof | Submission first wall |
| --- | ---: | ---: | ---: | ---: |
| Page count | 71.118 | 71.233 | 46.121 | 46.296 |
| Normalize a label | — | 110.186 | 64.490 | 64.605 |
| Handle negative counts | 75.342 | 75.452 | 45.211 | 45.379 |
| Keep a suffix | 41.902 | 42.015 | 47.002 | 47.122 |
| Convert seconds | 49.497 | 49.663 | 60.591 | 60.763 |
| Mean on four matched successes | 59.465 | 59.591 | 49.731 | 49.890 |

The mean wall difference was 9.701 s. Flash held a provider slot for 9.435 s less on average in the submission-first condition. The mean difference outside the reservation interval was only 0.266 s. The two modes received independent model samples. This test does not attribute the full wall difference or the extra success to the scheduling change.

| Matched means in seconds | Schedule first | Submission first |
| --- | ---: | ---: |
| Model reservation | 32.431 | 22.996 |
| All scheduling decisions | 5.752 | 5.096 |
| Context projection | 1.939 | 1.874 |
| Scripted sibling held for model | 30.356 | 20.810 |
| Flash delivery held for sibling | 0.274 | 0.438 |
| Received reply to submit action | 1.052 | 0.225 |
| Received reply to completed check | 1.427 | 0.849 |
| Intervening scheduling decision | 0.660 | 0 |

These intervals overlap. The sibling waited during model generation. The original order made a decision that issued zero grants before each matched submission. The new path skipped that decision. Its mean reduction of 0.578 s in the interval from receipt to check was consistent across the four matched successes. It did not reproduce the long restore seen in the [earlier handoff](2026-12-26-reactive-plans.md).

## What Flash knew

Flash's first edit chose the correct expression in all ten sessions. Every second prompt contained the exact committed file and exit status, linked to the worker's private journal. In each session Right failed one check, Lain learned the rejected digest and backjumped over one assignment. It preserved Tool's edit. Nine second replies submitted it. All nine patches passed both the public check and a fresh checkout check.

In the one [unverified session](/home/lain/reports/lain-deepswe-20261225/worker-choices/flash/2/default/events.jsonl), Flash selected the correct label normalization, saw its file, then repeated the same command. Its third prompt contained both identical tool outputs and a plain-text refutation of the sibling's digest. All 2,048 completion tokens went to reasoning over 66.828 s. No action arrived, no candidate from Tool was checked, and the six grants were spent. The [replay of the miss](/home/lain/reports/lain-deepswe-20261225/worker-choices/validated/journal-3-390.png) distinguishes a repeated edit from a backjump. Scheduling first happened **after** Flash had generated that repeated action. A missing file observation cannot explain this miss. The evidence leaves open whether a clearer receipt linking a rejection to its owner and stating the current patch status would help.

## Accounting and replay

| Across five sessions | Schedule first | Submission first |
| --- | ---: | ---: |
| Worker calls | 11 | 10 |
| Total grants including scripts | 26 | 25 |
| Prompt tokens | 19,070 | 17,037 |
| Completion tokens | 6,756 | 4,379 |
| Reasoning tokens within completions | 6,647 | 4,277 |
| Backjumps | 5 | 5 |

The [provider counters](/home/lain/reports/lain-deepswe-20261225/worker-choices/flash/after.json) went from 322 to 343 completions and ended idle. All 21 reservations settled with zero held resources and every session released all four slots. All 630 [launch hashes](/home/lain/reports/lain-deepswe-20261225/worker-choices/launch-hashes.log) matched at termination. A first audit assumed every observation was JSON. The corrected auditor verifies the original plain-text refutation as well as the structured shell results. It joins complete requests and responses with the grant records, measures both arrival gates and checks patch digests and support. [Seven altered copies](/home/lain/reports/lain-deepswe-20261225/worker-choices/negative.log) were rejected. [125 focused tests](/home/lain/reports/lain-deepswe-20261225/worker-choices/focused.log) passed. This was not a full-suite run.

The [Observatory replay](../experiments/world-search/observatory/deepswe/journal_replay.py) includes the ten sessions, two earlier handoff arms and three scripted controls. Select the planner for Lain source, feedback for the delivered observation, or a Flash reply for model and delivery time. [Desktop and mobile checks](/home/lain/reports/lain-deepswe-20261225/worker-choices/browser.log) covered all fifteen entries in the [graph and timeline](../experiments/world-search/observatory/deepswe/pilot_view.html). The private export contains only fixed source and event metadata.

From the Observatory directory with the evaluation environment active, the following commands read the private archive without contacting Flash.

```sh
root=/home/lain/reports/lain-deepswe-20261225
PYTHONPATH=deepswe:. python3 -B deepswe/audit_worker.py "$root/worker-choices/flash"
PYTHONPATH=deepswe:. python3 -B deepswe/journal_replay.py "$root/delegation/controls" /tmp/worker-choices.html \
  --workers "$root/worker-choices/flash" --handoff "$root/reactive-plans/flash"
```

This comparison has no Heuristic arm. It cannot establish a general SWE-bench speedup or a reliable advantage in resolution.

## Protocol

Can Lain start checking a real worker’s queued submission sooner after a failed sibling, and does that reduce total time to verification? The primary comparison includes all five outcomes per policy, first proof and full wall on matched successes. Inspect the interval from receipt of the worker reply to completion of the patch check separately. Record the model and synchronization costs separately, since some intervals overlap.

The [fixture](../experiments/world-search/observatory/deepswe/worker_control.py) runs five local Python repairs through the ordinary delegated DDB endpoint. The architect supplies the same Lain plan in both conditions. Flash controls Tool. It sees every input and expected output, chooses among three named commands, sees the resulting file in its journal and decides whether to submit. A command writes a fixed expression to a temporary repository. Generated text never runs as code. Flash can abstain, pick a wrong solution or run out of turns. Right is a scripted sibling with a known incorrect alternative. A failed check must have a matching DDB explanation and backjump. An accepted patch must apply on a fresh checkout, match the independently expected bytes and have three verified premises.

The [comparison programs](/home/lain/reports/lain-deepswe-20261225/worker-choices/flash/programs.json) differ only in the use of [submission priority](2026-12-26-verification-priority.md). Default runs first on odd-numbered cases. The [diagnostic transport](../experiments/world-search/observatory/deepswe/worker_transport.clj) holds Right’s second reply until Flash finishes generating its second action, then briefly holds delivery of that action until the runner reads Right’s submission. This creates a controlled opportunity for an already queued worker reply to arrive during recovery. The gates have timeouts and save their observed intervals. No timeout or missing submission can be counted as a timing success. The test measures what happens under this arrival order. It cannot establish how common the order is in ordinary use.

Each session has four available slots and six grants including the scripted roles, with a two-hour outer deadline. Local `qwen3.8-flash-next` uses temperature 1.0, thinking on, xhigh effort, 131,072 context tokens and a 2,048 token cap including reasoning per call. This keeps the cap from the [planner question tests](2026-12-26-planner-questions.md) for short decisions. It is below the general worker default of 12,288. Two real calls per session are expected if Flash edits and immediately submits. [Provider at launch](/home/lain/reports/lain-deepswe-20261225/worker-choices/flash/before.json) was idle with 322 completed requests.

[Dry control](/home/lain/reports/lain-deepswe-20261225/worker-choices/dry.log) verified both paths with fixed replies and five grants per session. The [default](/home/lain/reports/lain-deepswe-20261225/worker-choices/dry/default/timing.json) had a zero-grant decision after the worker reply. The [priority](/home/lain/reports/lain-deepswe-20261225/worker-choices/dry/priority/timing.json) reached the check without that decision. Both produced identical patches. A subsequent fixture adjustment accepted an optional retention argument and skipped empty commits on repeated edits. The [launch inventory](/home/lain/reports/lain-deepswe-20261225/worker-choices/flash.sha256) and [source archive](/home/lain/reports/lain-deepswe-20261225/worker-choices/flash.tar.gz) pin the tested code on workspace base `55e2c88`, unchanged runtime `9f8516b`. This is a local harness test. The interrupted handoff comparison and SCC assignment remain closed.
