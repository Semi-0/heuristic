# Isolated completion for a single watchdog job

[The local Flash check](2026-12-27-live-first-receipt.md) exercised the isolated path. One completion message was acknowledged 11.956 s after the watchdog receipt. Independent thread resumption remains unconfirmed.

## 18:32 CET handoff

The [binding](../experiments/world-search/observatory/deepswe/pilot_watch.py) reads a numbered start file and the matching launch log. It checks the recorded task against the frozen assignment and checks the live unit, optional invocation ID, process and cgroup. [A short watchdog check](/home/lain/reports/lain-deepswe-20261225/single-wake-20261227/identity.log) matched its own real unit and refused the closed SCC job, a mismatched receipt, a wrong arm, an unrelated task, changed PID or cgroup and incorrect invocation ID. [Exit 0](/home/lain/reports/lain-deepswe-20261225/single-wake-20261227/identity-receipt.json). Both accepted launch header forms were exercised by [the check](../experiments/world-search/observatory/deepswe/check_pilot_watch.py). The archived assignment stayed closed.

### Attaching to an authorized live assignment

1. From the workspace's `experiments/world-search/observatory/deepswe` directory, `python3 -B pilot_watch.py "$pilot" "$number" "$arm"` prints the verified PID, unit and client path. Pass the PID and client to the [paired observer](2026-12-27-paired-observer.md), which checks the cgroup again and holds a process handle.
2. Run the same command with `--thread "$CODEX_THREAD_ID" --deadline "$deadline_epoch"` in a separate resource watchdog unit, with the original thread ID supplied explicitly. Use an absolute monitoring deadline that allows for settlement. The [wrapper](../tools/scheduler/reactive_scheduler/single_watch.py) claims a fresh directory at `~/.local/state/lain-scheduler/individual/<unit>`. It rejects an existing private claim or a matching job in the shared queue. This is a separate registration path. Do not register with both clients. Concurrent writes by independent clients to different directories cannot be made atomic by this check.
3. The [runtime](../tools/scheduler/reactive_scheduler/runtime.lain) accepts the same task contract. The [worker](../tools/scheduler/reactive_scheduler/worker.lain) selects completion or deadline, renews the watch and obtains the acknowledgment through [the existing IO boundary](../tools/scheduler/reactive_scheduler/io.py). The wrapper closes its own scheduler process after the worker leaves. Check `admission.json`, `result.json`, notification state and the actual thread. A submitted message does not establish that the thread resumed. A deadline, inactive process or delivery receipt cannot establish a grade. Preserve any ambiguous claim without resending.

[Shared observations](/home/lain/reports/lain-deepswe-20261225/single-wake-20261227/shared-after.json) still showed 149 pending records, one older delivery awaiting review and no delivery records for the three checked wakes. The local hosted files matched the saved SCC snapshot. There was no live notification, model or solver run. The two missing old SCC provider receipts remain unresolved. The private path still needs a real thread wake during authorized work.

[Source and evidence hashes](/home/lain/reports/lain-deepswe-20261225/single-wake-20261227/sources.sha256) include scheduler runtime pin `3c3f643`, workspace base `55e2c88` with local changes, the worker, CLI recorder and launch checks. The DDB kernel remains at `9f8516b`. This is a focused operational check.

## 18:30 CET isolated scheduler result

The [test process](/home/lain/reports/lain-deepswe-20261225/single-wake-20261227/check/test.log) used 27.665 s, 26.929 CPU seconds and 275.8 MiB peak for two scheduler starts in sequence. The [watchdog receipt](/home/lain/reports/lain-deepswe-20261225/single-wake-20261227/check/receipt.json) showed exit 0. Both workers retired. The [clean submission and warned submission](/home/lain/reports/lain-deepswe-20261225/single-wake-20261227/check/checks.json) each made exactly one recorder call. The warning was parked for review. A second request with a changed ID for the same unit was rejected in both directories. A prior registration on a separate fixture of the shared queue prevented a new claim. No real notification or new workload for the watched unit.

## 18:29 CET test correction

The scheduler directory contains `queue.py`. Python selected it when the thread pool attempted to load the standard library queue. [The fixture stopped](/home/lain/reports/lain-deepswe-20261225/single-wake-20261227/test.log) before starting either scheduler. [Exit 1](/home/lain/reports/lain-deepswe-20261225/single-wake-20261227/first-receipt.json). Remove the test thread pool and exercise each case in sequence with a separate root.

## 18:29 CET checkpoint

The [earlier isolated scheduler test](2026-12-27-checkpoints.md) parked a warning and continued to the next task. The shared process predates that repair. The [paired viewer audit](2026-12-27-paired-observer.md) found 149 pending records. Leave that service and its records alone.

Check a private Lain queue for one unit under [a recording CLI](../tools/scheduler/reactive_scheduler/check_single_watch.py). Reuse the archived interrupt control watchdog receipt. Require a single submission, quarantine on a resume warning, rejection of duplicate units and no solver or real notification.
