"""Run one explicitly selected assignment under the GX10 watchdog. Never retry or advance."""
import argparse
import datetime
import fcntl
import json
import os
from pathlib import Path
import re
import subprocess
import time

from pilot import LIMITS, frozen_profile, one, read, require, write
from provider_control import PORT, health
from supply import Supply


def assignment(folder, frozen, number, arm):
    """Check selection before allocating a directory or connecting to the provider."""
    require(not (folder/"CANCELLED.md").exists(), "Stopped campaign")
    require(type(number) is int and 1 <= number <= len(frozen["pairs"]) <= 10
            and arm in ("ddb", "autolith"), "Unknown assignment")
    pair = frozen["pairs"][number-1]
    require(sorted(pair["order"]) == ["autolith", "ddb"] and pair["task"]["pair"] == number,
            "Unmatched assignment")
    path = folder/f"{number:02}"/arm
    require(not path.exists() and not (path.parent/(arm+"-start.json")).exists(),
            "Already attempted")
    for prior in pair["order"][:pair["order"].index(arm)]:
        terminal = path.parent/prior/"terminal.json"
        require(terminal.is_file(), "Missing preceding arm")
        result = read(terminal)
        require(result["pair"] == number and result["client"] == prior
                and result["status"] in ("graded", "unverified", "timeout"),
                "Preceding arm incomplete")
    return path, frozen_profile(frozen)


def watchdog_unit():
    match = re.search(r"/(lain-test-[0-9a-f]{32}\.service)$", Path("/proc/self/cgroup").read_text().strip())
    require(match, "Expected a watchdog assignment")
    return match[1]


def invoke(folder, number, arm):
    require(not any(os.environ.get(key) for key in ("OBS_INFERENCE_PORT", "OBS_FIXTURE_PORT", "LAIN_RUNTIME")),
            "Unpinned environment")
    unit = watchdog_unit()
    require(not (folder/"CANCELLED.md").exists(), "Stopped campaign")
    with (folder/"active.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        require(not (folder/"CANCELLED.md").exists(), "Stopped campaign")
        manifest = folder/"frozen.sha256"
        pinned = {Path(line[66:]).resolve() for line in manifest.read_text().splitlines()
                  if re.fullmatch(r"[a-f0-9]{64}  /.+", line)}
        require({Path(__file__).resolve(), folder/"frozen.json"} <= pinned,
                "Unpinned invocation or catalog")
        subprocess.run(["sha256sum", "--quiet", "--check", "--strict", str(manifest)], check=True)
        frozen = read(folder/"frozen.json")
        path, options = assignment(folder, frozen, number, arm)
        store = Supply(folder/"supply")
        require(store.slots == LIMITS.slots, "Wrong provider capacity")
        with store.transaction() as db:
            for table, condition in (("calls","completion IS NULL"), ("owners","detached=0"), ("tools","removed=0")):
                require(db.execute(f"SELECT count(*) FROM {table} WHERE {condition}").fetchone()[0] == 0,
                        "Unresolved prior reservation")
        identity = dict(pair=number, arm=arm, task=frozen["pairs"][number-1]["task"]["task"],
                        unit=unit, provider=health(), local=datetime.datetime.now().astimezone().isoformat(),
                        monotonic=time.monotonic(), **options)
        require(not (folder/"CANCELLED.md").exists(), "Stopped campaign")
        path.parent.mkdir(mode=0o700, exist_ok=True)
        write(path.parent/(arm+"-start.json"), identity)
        print(json.dumps(identity), flush=True)
        return one(path, folder.parent, frozen, number, arm, store, PORT, **options)


if __name__ == "__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("number", type=int)
    parser.add_argument("arm", choices=("ddb", "autolith"))
    args = parser.parse_args()
    print(json.dumps(invoke(args.folder.resolve(strict=True), args.number, args.arm)), flush=True)
