#!/usr/bin/env python3
"""Queue a thread wake for a managed unit or observe a final file inside a managed unit."""
import argparse
import importlib.util
import json
from pathlib import Path
import re
import sys
import time
import uuid

CLIENT = Path("/home/lain/projects/lain-workspace/tools/scheduler/reactive_scheduler/queue.py")
QUEUE = Path.home() / ".local/state/lain-scheduler/queue"
UNIT = r"lain-test-[0-9a-f]{32}\.service"


def enqueue(task):
    spec = importlib.util.spec_from_file_location("lain_queue_client", CLIENT)
    client = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(client)
    return client.submit(QUEUE, task)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--id", required=True)
    parser.add_argument("--thread", type=uuid.UUID, required=True)
    parser.add_argument("--deadline", type=int, required=True, help="absolute Unix seconds")
    parser.add_argument("--evidence", type=Path, required=True)
    parser.add_argument("--message")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--unit")
    mode.add_argument("--wait-for", type=Path)
    args = parser.parse_args()
    if args.deadline <= time.time():
        parser.error("Choose a monitoring deadline in the future.")
    if not args.evidence.is_absolute() or (args.wait_for and not args.wait_for.is_absolute()):
        parser.error("Evidence and final receipt paths must be absolute.")
    unit = args.unit
    if args.wait_for:
        match = re.search(UNIT, Path("/proc/self/cgroup").read_text())
        if not match:
            parser.error("--wait-for must run inside a Lain watchdog unit.")
        unit = match.group()
    if not re.fullmatch(UNIT, unit):
        parser.error("Supply the watchdog unit identity from the job launch.")
    task = dict(id=args.id, unit=unit, thread=str(args.thread), deadline=args.deadline,
                evidence=str(args.evidence))
    if args.message:
        task["message"] = args.message
    reply = enqueue(task)
    print(json.dumps(reply), flush=True)
    if reply.get("error"):
        return 1
    if args.wait_for:
        while not args.wait_for.is_file():
            remaining = args.deadline - time.time()
            if remaining <= 0:
                return 1
            time.sleep(min(10, remaining))
    return 0


if __name__ == "__main__":
    sys.exit(main())
