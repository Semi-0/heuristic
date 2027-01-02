# The bounded reporting study

[Study design and limits](../../../../docs/2027-01-02-jvm-follow-up.md) ·
[Contract given to both sessions](public/CONTRACT.md)

This directory contains the experiment code. The running service also needs
the pinned January Autolith transport, the Java 21 offline Lain kit, the
two local ARM64 images identified in `fixtures.py` and the local resource
watchdog. It has no dependency on a submitted Go patch. Keep the provider
logs, scratch trees, live model requests and solutions outside this repository.

## Reproduction order

1. Use a new private study root. Set `RUN` to its empty run directory and
   `K` to the parent of the offline `kit`. Use the January transport snapshot
   with the single-session admission rule extended to E and F. Put its
   `deepswe` and `observatory` directories on PYTHONPATH. Set `P` to RUN.
   Provide the clean Autolith seed and each condition's private instructions
   under RUN. Record all hashes before starting.
2. Run `fixtures.py` once. The Go test driver feeds synthetic records to the
   original formatters in a disposable checkout. Only the sample is mounted
   for the agents. Run `check_jvm.py` for the two launchers and the lifecycle
   and byte controls. Run `acp_probe.py` with the local Autolith Python
   environment to exercise scripted responses through the account owner,
   signing off the two exports and closed meters in `scripted.json`.
3. With the prior resource release confirmed, run `freeze_inputs.py`. Supply
   the digest as JVM_MANIFEST to the watchdog-managed `trial.py` process.
   It verifies the frozen inputs again before each condition. Each receives
   a private sandbox, a fresh Git repository and a single timed assignment.
   The collector accepts only committed regular files below solution/.
4. The verifier runs each case in a fresh offline container. It checks nine
   valid invocations and ten configuration errors. Inspect the per-case
   results separately. `audit_jvm.py E F` reconciles the streams and exported
   files. Review each model prediction, the attempted counterexample and
   the actual implementation boundary before interpreting the score.

The observer counts instrumented Feed handles during input and replay.
It can catch excessive live handles even if a candidate reports a smaller
number. It cannot see arbitrary copies after close, a bypassed observer
or every byte held by a JVM. Review the submitted code for those gaps.
Timing includes JVM startup and sandbox setup. This task measures two
CSV formats and combined output. It does not grade the full Go CLI.
