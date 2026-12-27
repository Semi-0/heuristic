"""Offline known-outcome controls on pinned GX10 builds. No model or agent.

Use a separate private, pinned cache of grader files. Feed the literal base or
reference patch to a clean producer. Only its committed diff goes to verification.
Keep all raw inputs and output outside the checkout and all agent environments.
"""
import argparse
from datetime import datetime, timezone
from hashlib import sha256
import io
import json
import os
from pathlib import Path
import re
import subprocess
import tarfile
import time
import tomllib

from arm64 import IMAGE
from handoff import reconcile
from preflight import ROOT, REVISION
from probe import inspect, verify_image

PLAN = "b0dfc04f5cdd01ec0d0fd19300d0385694217505cc64987ddd86d97a0c889279"
BUILDS = "f70efaee3305dbff1fcadcac97de8f88bb20b812718c519066b669e0ac6b09f0"
INPUTS = "1c54e641b70dbb644cb554b176ae0caaeb69d3815dfb75649fe7b71c8c688bb1"
TEST_FILES = ("test.sh", "test.patch", "grader.py", "config.json")
START = r"""
set -euo pipefail
test "$(uname -m)" = aarch64
test "$(ls /sys/class/net)" = lo
test "$PWD" = /app
test "$(git rev-parse HEAD)" = "$1"
test -z "$(git status --porcelain)"
test ! -e /tests
test ! -e /logs/artifacts/model.patch
test ! -e /logs/verifier
hostname
"""
COLLECT = r"""
if [ "$2" = reference ]; then
    git apply --index --whitespace=nowarn -
    git -c user.name=Control -c user.email=control@example.invalid -c core.hooksPath=/dev/null commit -qm control
    test "$(git rev-parse HEAD^)" = "$1"
fi
test -z "$(git status --porcelain)"
git rev-parse HEAD
git diff --binary "$1" HEAD | sha256sum | cut -d' ' -f1
"""
VERIFY = r"""
tar --no-same-owner -xf - -C /
test -x /tests/test.sh
test ! -e /solution
cd /app
sha256sum /logs/artifacts/model.patch | cut -d' ' -f1
mkdir -p /logs/verifier
rc=0
/tests/test.sh >/logs/verifier/test-stdout.txt 2>&1 || rc=$?
tar -C /logs/verifier -cf - .
exit "$rc"
"""


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def digest(data):
    return sha256(data).hexdigest()


def pinned(path, expected):
    data = path.read_bytes()
    require(digest(data) == expected, f"Unexpected content in {path.name}")
    return data


def write(path, data):
    with path.open("x") as f:
        json.dump(data, f, indent=2, sort_keys=True)
        f.write("\n")


def inputs(cache, inventory, number):
    plan = json.loads(pinned(ROOT/"pairs.json", PLAN))
    builds = json.loads(pinned(inventory, BUILDS))
    hashes = json.loads(pinned(cache/"inputs.json", INPUTS))
    require(plan["revision"] == builds["revision"] == REVISION and 1 <= number <= 10,
            "Bad revision or sample index")
    pair = plan["pairs"][number-1]
    task = pair["task"]
    image, = [b for b in builds["images"] if task in b["tasks"]]
    require(image["base"] == pair["base"] and image["official_manifest"] == pair["manifest"],
            "Wrong native image mapping")

    def read(name):
        key = f"tasks/{task}/{name}"
        return pinned(cache/key, hashes[key])

    config = read("task.toml")
    require(digest(config) == pair["config_sha256"], "Unexpected task configuration")
    hook, = tomllib.loads(config.decode())["verifier"]["collect"]
    steps = [s for s in read("tests/Dockerfile").decode().splitlines() if s and not s.startswith("#")]
    require(steps == ["FROM "+pair["image"]] + [f"COPY {n} /tests/{n}" for n in TEST_FILES]
            + ["RUN chmod +x /tests/test.sh"], "Unexpected verifier build steps")
    tests = {name:read("tests/"+name) for name in TEST_FILES}
    require(json.loads(tests["config.json"])["base_commit"] == pair["base"], "Wrong verifier base")
    return pair, image["iid"], hook, tests, read("solution/solution.patch")


def payload(tests, patch):
    out = io.BytesIO()
    with tarfile.open(fileobj=out, mode="w") as archive:
        files = {"tests/"+k:tests[k] for k in TEST_FILES}
        files["logs/artifacts/model.patch"] = patch
        for name, body in files.items():
            entry = tarfile.TarInfo(name)
            entry.mode = 0o755 if name == "tests/test.sh" else 0o644
            entry.size = len(body)
            archive.addfile(entry, io.BytesIO(body))
    return out.getvalue()


def reports(path, archive):
    # Only ordinary top-level files and the grader's reports/ directory.
    # Never extract links or restore untrusted permissions.
    with tarfile.open(fileobj=io.BytesIO(archive), mode="r:") as entries:
        for member in entries:
            name = member.name.removeprefix("./")
            if member.isfile() and re.fullmatch(r"(reports/)?[a-zA-Z0-9][a-zA-Z0-9._-]{0,100}", name):
                (path/name).parent.mkdir(exist_ok=True)
                with (path/name).open("xb") as f:
                    f.write(entries.extractfile(member).read())


def command(stage, iid, base, mode, hook):
    if stage == "collect":
        seconds = int(hook["timeout_sec"])
        script = COLLECT + hook["command"] + "\ncat /logs/artifacts/model.patch\n"
    else:
        require(stage == "verify", "Unknown container stage")
        seconds, script = 1800, VERIFY
    return ["docker", "run", "--rm", "-i", "--pull=never", "--platform=linux/arm64",
           "--network=none", "--cpus=2", "--memory=8192m", "--memory-swap=8192m",
           "--pids-limit=256", "--ulimit=core=0", "--cap-drop=ALL", "--security-opt=no-new-privileges",
           "--label=lain.deepswe=grader-control", "--entrypoint=/usr/bin/timeout", iid,
           "-k", "5s", f"{seconds}s", "/bin/bash", "-c", START+script, stage, base, mode]


def container(dest, stage, iid, base, mode, hook, data):
    cmd = command(stage, iid, base, mode, hook)
    start = datetime.now(timezone.utc).isoformat()
    t = time.monotonic()
    with (dest/(stage+".stderr")).open("xb") as err:
        result = subprocess.run(cmd, input=data, stdout=subprocess.PIPE, stderr=err)
    write(dest/(stage+".json"), dict(start=start, seconds=time.monotonic()-t, exit=result.returncode,
                                    image=iid, base=base, mode=mode, argv_sha256=digest(json.dumps(cmd).encode()),
                                    input_sha256=digest(data), output_sha256=digest(result.stdout)))
    if result.returncode:
        (dest/(stage+".failed")).write_bytes(result.stdout)
        raise RuntimeError(f"{stage} failed with {result.returncode}. Inspect private receipts.")
    return result.stdout


def check(cache, inventory, number, mode, output):
    pair, iid, hook, tests, reference = inputs(cache, inventory, number)
    require(mode in ("base", "reference"), "Unexpected control")
    base = pair["base"]
    verify_image(iid, inspect(IMAGE), inspect(iid))
    dest = output/f"{number:02d}-{mode}"
    dest.mkdir(mode=0o700)
    write(dest/"start.json", dict(task=pair["task"], mode=mode, base=base, image=iid, revision=REVISION,
                                 source=digest(Path(__file__).read_bytes())))
    raw = container(dest, "collect", iid, base, mode, hook,
                    reference if mode == "reference" else b"")
    producer, head, expected, patch = raw.split(b"\n", 3)
    require(re.fullmatch(rb"[0-9a-f]{40}", head) and (mode == "base") == (head.decode() == base)
            and (mode == "reference") == bool(patch) and digest(patch) == expected.decode(),
            "Invalid committed patch receipt")
    (dest/"model.patch").write_bytes(patch)
    verification = container(dest, "verify", iid, base, mode, hook, payload(tests, patch))
    (dest/"verify.bin").write_bytes(verification)
    verifier, received, archive = verification.split(b"\n", 2)
    require(producer != verifier and all(re.fullmatch(rb"[0-9a-f]{12}", host)
            for host in (producer, verifier)), "Missing container separation")
    reconcile({"patch":expected.decode()}, dest/"model.patch", received.decode())
    result = dest/"verifier"
    result.mkdir()
    reports(result, archive)
    write(dest/"end.json", dict(producer=producer.decode(), verifier=verifier.decode(), head=head.decode(),
                               committed=expected.decode(), received=received.decode(),
                               outputs={str(p.relative_to(result)):digest(p.read_bytes())
                                        for p in result.rglob("*") if p.is_file()}))
    reward = json.loads((result/"reward.json").read_bytes())
    print(number, mode, {k:reward[k] for k in ("reward", "p2p_passed", "p2p_total", "f2p_passed", "f2p_total")})


if __name__ == "__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cache", type=Path)
    parser.add_argument("inventory", type=Path)
    parser.add_argument("number", type=int, choices=range(1,11))
    parser.add_argument("mode", choices=("base","reference"))
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    check(**vars(args))
