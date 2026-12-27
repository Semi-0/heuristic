"""Run one existing Lain watch-task in a private queue until it leaves the worker.

The job belongs to another watchdog unit. This process owns only the scheduler
child. A claimed unit cannot be resubmitted, including after an ambiguous send.
"""
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import subprocess
import time

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("private_queue_client", HERE / "queue.py")
client = importlib.util.module_from_spec(spec)
spec.loader.exec_module(client)
load, save = client.boundary.load, client.boundary.save
UNIT = r"lain-test-[0-9a-f]{32}\.service"


def shared_registration(queue, unit):
    for area in ("inbox", "queued", "active", "blocked", "archive"):
        for path in (queue / area).glob("*.json"):
            if load(path, {}).get("task", {}).get("unit") == unit:
                return True
    return False


def outcome(root, task):
    queue = root / "queue"
    key = hashlib.sha256((task["id"] + "\0" + task["unit"]).encode()).hexdigest()
    folder = root / "notifications" / key
    status = load(queue / "status.json", {})
    if status.get("errors"):
        raise RuntimeError("Scheduler failure. Inspect private status and delivery claim.")
    if not status or status["active"] or any((queue / "active").glob("*.json")):
        return
    blocked = next((queue / "blocked").glob("*.json"), None)
    completed = next((queue / "completed").glob("*.json"), None)
    if not (blocked or completed):
        return
    state = load(folder / "state.json", {})
    if state.get("task") != task or bool(blocked) == bool(completed):
        raise ValueError("Ambiguous scheduler terminal")
    if blocked:
        if load(blocked)["task"] != task:
            raise ValueError("Foreign blocked task")
        return dict(status="needs-review", reason=state.get("delivery"), kind=state["kind"])
    archived = load(queue / "archive" / completed.name)
    expected = dict(task=task["id"], unit=task["unit"], delivery="submitted", acknowledged=True)
    if (load(completed).get("archive") != completed.name or archived["task"] != task
            or archived["receipt"] != expected or state.get("delivery") != "submitted"
            or state.get("acknowledged") is not True):
        raise ValueError("Missing or mismatched acknowledgment")
    observed = load(folder / "observed.json")
    notice = load(folder / "notification.json")
    if observed["task"] != task or notice["exit"] != 0:
        raise ValueError("Missing or mismatched observation")
    receipt = observed["value"]["receipt"]
    if receipt and receipt.get("token") not in (None, task["unit"][10:-8]):
        raise ValueError("Foreign watchdog receipt")
    return dict(status="submitted", kind=state["kind"], receipt=receipt)


def watch(task, state_dir, *, env=None):
    """Claim a fresh scope once. Lain controls observation, renewal and notification."""
    unit = task["unit"]
    if not re.fullmatch(UNIT, unit) or task["deadline"] <= time.time():
        raise ValueError("Expected a managed unit and a future deadline")
    if shared_registration(state_dir / "queue", unit):
        raise ValueError("Already registered on the shared queue")
    root = state_dir / "individual" / unit
    root.mkdir(mode=0o700, parents=True, exist_ok=False)
    queue = root / "queue"
    config = root / "config.json"
    save(config, {"queue-root": str(queue), "io-root": str(root / "notifications"),
                  "poll-seconds": 15, "renew-seconds": 900, "max-active": 1})
    save(root / "task.json", task)
    with (root / "worker.log").open("xb") as log:
        proc = subprocess.Popen(["bash", str(HERE / "run.sh"), str(config)],
                                env=env, stdout=log, stderr=subprocess.STDOUT)
        try:
            admission = client.submit(queue, task, timeout=90)
            save(root / "admission.json", admission)
            print(json.dumps(dict(root=str(root), admission=admission)), flush=True)
            if admission.get("status") != "queued":
                raise RuntimeError("Unconfirmed admission. Inspect the existing command.")
            while proc.poll() is None:
                result = outcome(root, task)
                if result:
                    save(root / "result.json", result)
                    return result
                if time.time() > task["deadline"] + 180:
                    raise TimeoutError("Scheduler did not settle. Inspect private receipts.")
                time.sleep(1)
            raise RuntimeError("Scheduler exited early. Inspect private worker.log.")
        finally:
            if proc.poll() is None:
                proc.terminate()
                proc.wait(timeout=120)
