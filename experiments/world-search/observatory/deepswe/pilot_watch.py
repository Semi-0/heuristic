"""Bind the live graph or an isolated completion worker to one existing paired arm."""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import uuid

sys.path.append(str(Path(__file__).resolve().parents[4] / "tools/scheduler/reactive_scheduler"))
from single_watch import UNIT, watch


def launch(pilot, number, arm):
    """Match the watchdog header and printed launch receipt to the private start file."""
    if arm not in ("ddb", "autolith") or not 1 <= number <= 10:
        raise ValueError("Invalid arm")
    folder = pilot / f"{number:02}"
    start = json.loads((folder / f"{arm}-start.json").read_bytes())
    with (pilot / f"{number:02}-{arm}-watchdog.log").open() as log:
        line = log.readline().rstrip("\n")
        match = re.fullmatch(rf"Running as unit: ({UNIT})(?:; invocation ID: ([0-9a-f]{{32}}))?", line)
        if not match or start["unit"] != match[1] or json.loads(log.readline()) != start:
            raise ValueError("Watchdog log does not match start receipt")
    plan = json.loads((pilot / "frozen.json").read_bytes())["pairs"][number-1]["task"]
    if (start["pair"], start["arm"], start["task"]) != (number, arm, plan["task"]) or plan["pair"] != number:
        raise ValueError("Assignment identity mismatch")
    return folder / arm, start["unit"], match[2]


def live_pid(unit, invocation, info, cgroup):
    pid = int(info["MainPID"])
    if (info["Id"] != unit or info["ActiveState"] != "active" or pid <= 1
            or (invocation and info["InvocationID"] != invocation)
            or not cgroup(pid).strip().endswith("/" + unit)):
        raise ValueError("No matching live watchdog process")
    return pid


def watchdog_pid(unit, invocation):
    if not re.fullmatch(UNIT, unit):
        raise ValueError("Invalid watchdog identity")
    raw = subprocess.check_output(
        ["systemctl", "--user", "show", unit, "-p", "Id,ActiveState,MainPID,InvocationID"],
        text=True, timeout=10)
    info = dict(line.split("=", 1) for line in raw.splitlines())
    return live_pid(unit, invocation, info, lambda p: Path(f"/proc/{p}/cgroup").read_text())


def active(pilot, number, arm):
    client, unit, invocation = launch(pilot, number, arm)
    if not client.is_dir() or (client/"terminal.json").exists() or (pilot/"CANCELLED.md").exists():
        raise ValueError("Expected a live assignment")
    return client, unit, watchdog_pid(unit, invocation)


def follow(client, unit, thread, deadline):
    owner = Path("/proc/self/cgroup").read_text().strip().split("/")[-1]
    if not re.fullmatch(UNIT, owner) or owner == unit:
        raise ValueError("The completion worker needs a separate watchdog unit")
    task = dict(id="paired-"+unit[10:-8], unit=unit, thread=str(thread), deadline=deadline,
                evidence=str(client), message=(
                    f"Check the paired assignment at {client} under {unit}. "
                    "This may be a monitoring deadline. Inspect the watchdog and terminal "
                    "receipts, journals, grade, feedback, settlement and cleanup. "
                    "Report actual results. Do not retry or start another assignment."))
    return watch(task, Path.home() / ".local/state/lain-scheduler")


if __name__ == "__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pilot", type=Path)
    parser.add_argument("number", type=int)
    parser.add_argument("arm", choices=("ddb", "autolith"))
    parser.add_argument("--thread", type=uuid.UUID)
    parser.add_argument("--deadline", type=int, help="Absolute Unix monitoring deadline")
    args = parser.parse_args()
    if (args.thread is None) != (args.deadline is None):
        parser.error("Provide both thread and deadline to register a completion watch")
    client, unit, pid = active(args.pilot.resolve(strict=True), args.number, args.arm)
    print(json.dumps(dict(client=str(client), unit=unit, pid=pid)), flush=True)
    if args.thread is not None:
        result = follow(client, unit, args.thread, args.deadline)
        print(json.dumps(result), flush=True)
        sys.exit(0 if result["status"] == "submitted" else 1)
