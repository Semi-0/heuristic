---
name: lain-scheduler
description: Use the installed Lain scheduler to wake the current Codex thread when a long-running local job finishes or a monitoring deadline expires. Supports existing watchdog jobs and final result files from jobs already in progress.
---

# Lain scheduler

Use this machine’s per-user scheduler when a task needs a later completion report. It sends a one-time wake to the specified Codex thread. Pass the invoking thread’s `CODEX_THREAD_ID` explicitly when starting a user service. The service has its own environment.

## Watch a job

Choose a stable task ID, a run-specific evidence path, and an absolute Unix monitoring deadline. For an existing Lain watchdog job, take its exact `lain-test-<32 hex digits>.service` identity from its launch receipt. Run the helper from this skill’s directory, using the job’s real values.

```bash
python3 scripts/wake.py --id "$task_id" --thread "$CODEX_THREAD_ID" \
  --unit "$watchdog_unit" --deadline "$deadline_epoch" --evidence "$report_path"
```

For work already running outside the watchdog, identify a file that the producer publishes atomically **only when that run is finished**. A progress file that appears after the first result would wake the thread early. The following command starts a small watchdog-managed observer for the final file. It leaves the original job running independently.

```bash
python3 /home/lain/projects/datalog-research/scripts/resource_watchdog.py run \
  --memory-mib 128 --cpus 1 -- /usr/bin/python3 "$PWD/scripts/wake.py" \
  --id "$task_id" --thread "$CODEX_THREAD_ID" --deadline "$deadline_epoch" \
  --wait-for "$final_receipt" --evidence "$report_path"
```

Use absolute paths. If completion requires a structured condition, have the producer or a separate observer publish a terminal receipt after verifying that condition. For an already finished job, read its result directly. Use `--message` to specify the verification or reporting work the resumed agent should do.

## Confirm and resume

The helper prints the queue reply immediately after admission. The observer remains alive until the receipt appears or the deadline passes. Use a short tool yield for the observer launch and read its first output. A `queued` admission confirms registration. A `pending` reply includes the command ID. Check `~/.local/state/lain-scheduler/queue/replies/COMMAND.json` and the queue state before retrying. Reuse the same task and watchdog unit identity for any replay. Starting a second observer creates another unit and can cause duplicate notifications.

On wake, inspect the evidence and report the actual outcome. The scheduler can also wake a thread for a deadline or an interrupted unit. Its notification acknowledges delivery, while the result file establishes success or failure.

The deployed queue client, operator notes, and recovery procedure are in [the scheduler workspace](/home/lain/projects/lain-workspace/tools/scheduler/reactive_scheduler/README.md).
