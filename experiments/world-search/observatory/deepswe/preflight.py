"""Reproduce the ten paired assignments from a local DeepSWE checkout.

Read only the Git tree and task.toml blobs. Never inspect grader or solution files,
pull image layers, start a process in a task, or contact a model.
"""
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import tomllib

ROOT = Path(__file__).parent
REVISION = "0b9fabbb63b9104d678fe965e1632f2dd9eaa2ea"


def sample(names):
    names = list(names)
    if len(names) != 113 or len(set(names)) != len(names):
        raise ValueError("Expected the pinned 113 unique tasks")
    return sorted(names, key=lambda n: hashlib.sha256(("0/" + n).encode()).digest())[:10]


def assignment(i, name, data, digest):
    config = tomllib.loads(data.decode())
    meta, agent, verifier = (config[k] for k in ("metadata", "agent", "verifier"))
    env = config["environment"]
    base = meta["base_commit_hash"]
    if not (meta["task_id"] == name and agent["network_mode"] == verifier["network_mode"] == "no-network"
            and agent["timeout_sec"] == 10800 and verifier["timeout_sec"] == 1800
            and verifier["environment_mode"] == "separate" and len(verifier["collect"]) == 1
            and env["cpus"] == 2 and env["memory_mb"] == 8192
            and f"git diff --binary {base} HEAD > /logs/artifacts/model.patch"
            in verifier["collect"][0]["command"]
            and re.fullmatch("sha256:[0-9a-f]{64}", digest)):
        raise ValueError(f"Unexpected execution contract for {name}")
    arms = ["ddb", "autolith"]
    return dict(task=name, order=arms if i % 2 == 0 else arms[::-1],
                repo=meta["repository_url"], base=base, config_sha256=hashlib.sha256(data).hexdigest(),
                image=env["docker_image"], manifest=digest)


def check(paths, read):
    plan = json.loads((ROOT / "pairs.json").read_text())
    if plan["revision"] != REVISION or len(plan["pairs"]) != 10:
        raise ValueError("Expected ten pairs at the frozen revision")
    names = sample(p.split("/")[1] for p in paths if re.fullmatch(r"tasks/[^/]+/task\.toml", p))
    for i, name in enumerate(names):
        data = read(f"tasks/{name}/task.toml")
        pair = plan["pairs"][i]
        if assignment(i, name, data, pair["manifest"]) != pair:
            raise ValueError(f"Plan mismatch for {name}")
    print("Verified 10 pairs and task configurations. Image digests require a separate registry check.")


if __name__ == "__main__":
    def git(*args):
        return subprocess.check_output(["git", "-C", sys.argv[1], *args])
    check(git("ls-tree", "-r", "--name-only", REVISION, "tasks").decode().splitlines(),
          lambda path: git("cat-file", "blob", f"{REVISION}:{path}"))
