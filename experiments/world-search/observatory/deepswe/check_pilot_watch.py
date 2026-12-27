"""Read the old SCC launch and check this test's own active watchdog. No sends."""
from pathlib import Path
import json
import sys
import tempfile

from pilot_watch import active, launch, live_pid, watchdog_pid


def refused(f, *args):
    try:
        f(*args)
    except ValueError:
        return
    raise AssertionError("Unexpected acceptance")


def check(pilot):
    folder, unit, invocation = launch(pilot, 1, "ddb")
    assert invocation
    assert folder == pilot / "01/ddb"
    refused(active, pilot, 1, "ddb")
    with tempfile.TemporaryDirectory() as work:
        root = Path(work)
        (root / "01").mkdir()
        start = (pilot / "01/ddb-start.json").read_bytes()
        (root / "01/ddb-start.json").write_bytes(start)
        (root / "frozen.json").write_bytes((pilot / "frozen.json").read_bytes())
        log = root / "01-ddb-watchdog.log"
        header = "Running as unit: " + unit
        original = json.loads(start)
        line = json.dumps(original)
        log.write_text(header + "\n" + line + "\n")
        assert launch(root, 1, "ddb") == (root/"01/ddb", unit, None)
        for first, second in [(header + ";", line), (header + " other", line),
                              (header.replace(unit[10:42], "a"*32), line),
                              (header, json.dumps(dict(original, pair=2)))]:
            log.write_text(first + "\n" + second + "\n")
            refused(launch, root, 1, "ddb")
        for changed in [dict(arm="autolith"), dict(task="other"), dict(pair=2)]:
            wrong = json.dumps(dict(original, **changed))
            log.write_text(header + "\n" + wrong + "\n")
            (root / "01/ddb-start.json").write_text(wrong)
            refused(launch, root, 1, "ddb")
    info = dict(Id=unit, InvocationID=invocation, ActiveState="active", MainPID="99")
    for field in [dict(Id="other"), dict(InvocationID="0"*32),
                  dict(ActiveState="failed"), dict(MainPID="1")]:
        refused(live_pid, unit, invocation, dict(info, **field), lambda p: "/"+unit)
    refused(live_pid, unit, invocation, info, lambda p: "/other")
    current = Path("/proc/self/cgroup").read_text().strip().split("/")[-1]
    pid = watchdog_pid(current, None)
    refused(watchdog_pid, current, "0"*32)
    print("Both header forms, closed SCC, mismatched start, invocation, PID and cgroup checked.")
    print(json.dumps(dict(live_unit=current, main_pid=pid)))


if __name__ == "__main__":
    check(Path(sys.argv[1]))
