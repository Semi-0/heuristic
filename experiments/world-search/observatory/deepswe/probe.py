"""Probe a local DeepSWE ARM64 image. No pulls, mounts, model calls or grading."""
import argparse
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import time

from arm64 import IMAGE, ORIGINAL, RECIPES, native
from preflight import ROOT, REVISION


CHECK = """
set -euo pipefail
trap 'echo "failed at line $LINENO" >&2' ERR
test "$PWD" = /app
uname -m
test "$(uname -m)" = aarch64
test "$(ls /sys/class/net)" = lo
git symbolic-ref --short HEAD
git rev-parse HEAD
test "$(git rev-parse HEAD)" = "$1"
git remote > /tmp/remotes
test ! -s /tmp/remotes
if [ "$2" = disabled ]; then
    test "$(git config core.hooksPath)" = /dev/null
else
    rc=0
    git config --get core.hooksPath > /tmp/hooks-path || rc=$?
    test "$rc" = 1
    find .git/hooks -mindepth 1 ! -name '*.sample' > /tmp/other-hooks
    test ! -s /tmp/other-hooks
fi
git rev-list --all --not HEAD > /tmp/other-heads
test ! -s /tmp/other-heads
git fsck --unreachable --no-reflogs > /tmp/unreachable
rc=0
grep -q '^unreachable commit ' /tmp/unreachable || rc=$?
test "$rc" = 1
git status --porcelain > /tmp/before
test ! -s /tmp/before
"""

GO = """
export GOPROXY=off GOMAXPROCS=2
go version
test "$(go env GOARCH)" = arm64
command -v go-ctrf-json-reporter
go build -p 2 ./...
"""
PYTHON = """
python --version
python -m pytest --version
python -m pip check
"""
NODE = """
node -p "process.version + ' ' + process.arch"
test "$(node -p process.arch)" = arm64
test -d node_modules
"""
PROBES = {
    "scc": GO,
    "anko": GO,
    "ytt": GO,
    "httpx": PYTHON + 'python -c "import httpx; print(httpx.__version__)"',
    "gql": PYTHON + 'python -c "import gql, graphql; print(graphql.__version__)"',
    "csstree": NODE + """
node --input-type=module -e "import './lib/index.js'"
node -p "require.resolve('/opt/ctrf/node_modules/mocha-ctrf-json-reporter')"
./node_modules/.bin/mocha --version
""",
    "obsidian": NODE + """
node -e "require('/opt/jest-ctrf/node_modules/jest-ctrf-json-reporter')"
./node_modules/.bin/jest --version
""",
    "optique": NODE + """
node -e "require('node:test/reporters').junit || process.exit(1)"
pnpm --version
""",
    "wasmi": """
rustc -vV
cargo nextest --version
junit-to-ctrf --version
CARGO_NET_OFFLINE=true CARGO_BUILD_JOBS=2 cargo nextest run -p wasmi --tests --lib \\
    --no-run --config-file /opt/nextest/nextest.toml --profile junit
""",
}
AFTER = """
git status --porcelain > /tmp/after
test ! -s /tmp/after
test "$(git rev-parse HEAD)" = "$1"
git -c user.name=Probe -c user.email=probe@example.invalid commit --quiet --allow-empty -m probe
test "$(git rev-parse HEAD^)" = "$1"
git diff --binary "$1" HEAD > /tmp/probe.patch
test ! -s /tmp/probe.patch
echo checked
"""


def identify(recipe):
    """Match the staged file against the original pin and exact allowed changes."""
    plan = json.loads((ROOT / "pairs.json").read_text())
    if (plan["revision"] != REVISION or len(plan["pairs"]) != len(RECIPES)
            or {p["task"] for p in plan["pairs"]} != set(RECIPES)):
        raise ValueError("Unexpected pair list")
    original = recipe.replace(("FROM " + IMAGE).encode(), ORIGINAL.encode(), 1)
    original = original.replace(b"/${NEXTEST_VERSION}/linux-arm", b"/${NEXTEST_VERSION}/linux")
    digest = sha256(original).hexdigest()
    pairs = [p for p in plan["pairs"] if RECIPES[p["task"]] == digest and native(p, original) == recipe]
    if not pairs or len({(p["base"], p["manifest"]) for p in pairs}) != 1:
        raise ValueError("Unexpected recipe or ambiguous base")
    return pairs


def inspect(image):
    return json.loads(subprocess.check_output(
        ["docker", "image", "inspect", image], timeout=30))[0]


def verify_image(iid, base, image):
    layers = base["RootFS"]["Layers"]
    if not (image["Id"] == iid and (image["Os"], image["Architecture"]) == ("linux", "arm64")
            and image["Config"]["WorkingDir"] == "/app" and not image["Config"].get("Volumes")
            and layers and image["RootFS"]["Layers"][:len(layers)] == layers):
        raise ValueError("Wrong image ID, platform, workdir, volumes or base layers")


def probe(recipe, iid):
    pairs = identify(recipe)
    if not re.fullmatch(r"sha256:[a-f0-9]{64}", iid):
        raise ValueError("Supply the local image ID")
    image = inspect(iid)
    verify_image(iid, inspect(IMAGE), image)
    tasks = [p["task"] for p in pairs]
    script = CHECK + PROBES[tasks[0].split("-")[0]] + AFTER
    hooks = "disabled" if b"git config core.hooksPath /dev/null" in recipe else "default"
    args = ["docker", "run", "--rm", "--pull=never", "--platform=linux/arm64",
            "--network=none", "--cpus=2", "--memory=8192m", "--memory-swap=8192m",
            "--pids-limit=256", "--ulimit=core=0", "--cap-drop=ALL", "--security-opt=no-new-privileges",
            "--entrypoint=/usr/bin/timeout", iid, "-k", "5s", "300s",
            "/bin/bash", "-c", script, "probe", pairs[0]["base"], hooks]
    start = datetime.now(timezone.utc).isoformat()
    t = time.monotonic()
    run = subprocess.run(args, capture_output=True, text=True)
    return dict(tasks=tasks, revision=REVISION, base=pairs[0]["base"], image=iid,
                bytes=image["Size"], recipe_sha256=sha256(recipe).hexdigest(),
                started=start, seconds=round(time.monotonic()-t, 3),
                probe_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
                exit_code=run.returncode, stdout=run.stdout, stderr=run.stderr,
                passed=(run.returncode == 0 and run.stdout.endswith("checked\n")
                        and not re.search("SIGSEGV|Segmentation fault|core dumped", run.stderr)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("recipe", type=Path)
    parser.add_argument("iidfile", type=Path)
    args = parser.parse_args()
    result = probe(args.recipe.read_bytes(), args.iidfile.read_text().strip())
    print(json.dumps(result, indent=2))
    raise SystemExit(0 if result["passed"] else 1)
