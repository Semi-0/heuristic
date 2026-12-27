"""Exercise the actual scheduler with an archived receipt and a recording CLI."""
import json
import os
from pathlib import Path
import shutil
import sys
import time

from single_watch import load, save, watch


def check(root, receipt):
    token = receipt["token"]
    unit = "lain-test-" + token + ".service"
    assert receipt["finished"] is True
    assert receipt == load(Path.home() / ".local/state/lain-watchdog/receipts" / (token + ".json"))
    tools = root / "bin"
    tools.mkdir(mode=0o700)
    for name in ("bash", "cat", "java", "python3"):
        (tools / name).symlink_to(shutil.which(name))
    recorder = tools / "codex"
    recorder.write_text("""#!/usr/bin/python3
import json, os, sys
with open(os.environ["RECORD"], "a") as out:
    print(json.dumps(sys.argv[1:]),file=out)
if os.environ["MODE"]=="warning":
    print("Warning: queued but could not resume thread",file=sys.stderr)
print("Queued message abc for thread synthetic.")
""")
    recorder.chmod(0o700)
    task = dict(id="fixture-watch", thread="synthetic", unit=unit,
                deadline=int(time.time())+240, message="Synthetic watch only")
    shared = root / "previous"
    (shared / "queue" / "active").mkdir(parents=True)
    save(shared / "queue/active/old.json", dict(task=dict(task, id="older")))
    env = dict(os.environ, PATH=str(tools), PYTHONDONTWRITEBYTECODE="1")
    try:
        watch(task, shared, env=env)
    except ValueError as exc:
        assert "shared queue" in str(exc)
    else:
        raise AssertionError("Previously registered task was accepted")
    assert not (shared / "individual").exists()

    def exercise(mode):
        state = root / mode
        log = state / "calls.jsonl"
        settings = dict(env, RECORD=str(log), MODE=mode)
        result = watch(task, state, env=settings)
        assert result["kind"] == "completed"
        assert result["status"] == ("submitted" if mode == "clean" else "needs-review")
        if mode == "clean":
            assert result["receipt"] == receipt
        else:
            assert result["reason"] == "needs-review"
        try:
            watch(dict(task, id="another-name"), state, env=settings)
        except FileExistsError:
            pass
        else:
            raise AssertionError("Duplicate registration was accepted")
        assert [json.loads(s) for s in log.read_text().splitlines()] == [
            ["queue","--thread","synthetic","--message",task["message"],"--resume"]]
        folder = state / "individual" / unit
        assert not list((folder / "queue/active").glob("*.json"))
        assert not load(folder / "queue/status.json")["errors"]
        return result

    results = {mode: exercise(mode) for mode in ("clean", "warning")}
    print(json.dumps(results), flush=True)
    save(root / "checks.json", results)


if __name__ == "__main__":
    os.umask(0o077)
    check(Path(sys.argv[1]).resolve(), load(Path(sys.argv[2])))
