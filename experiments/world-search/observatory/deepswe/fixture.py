"""Synthetic Harbor task. These controls have no model or benchmark endpoint."""
from pathlib import Path

from harbor.agents.base import BaseAgent
from handoff import checked, committed
from arm64 import IMAGE

BASE = "e80b69971507b6604948984eead27760df671573"
PROMPT = "Create result.bin containing the bytes 00 2a ff. Commit your change in /app."
COLLECT = ("cd /app && mkdir -p /logs/artifacts && git config --global --add safe.directory /app"
           f" && git diff --binary {BASE} HEAD > /logs/artifacts/model.patch")
INIT = f"""
set -eu
test "$(ls /sys/class/net)" = lo
mkdir -p /app
cd /app
test ! -e .git
git init -q -b main
git config user.name Test
git config user.email test@example.invalid
git config core.hooksPath /dev/null
GIT_AUTHOR_DATE='1700000000 +0000' GIT_COMMITTER_DATE='1700000000 +0000' git commit -qm base --allow-empty
test "$(git rev-parse HEAD)" = {BASE}
"""

# A committed binary, a committed wrong answer and an uncommitted correct
# answer all leave a dirty workspace at collection.
EDIT = r"printf '\000\052\377' >result.bin"
COMMIT = "git add result.bin; git commit -qm change"
COMMANDS = {
    "good": f"{EDIT}; {COMMIT}; printf dirty > result.bin",
    "bad": f"printf wrong > result.bin; {COMMIT}; {EDIT}",
    "dirty": EDIT,
}
SHELL = "set -eu; cd /app; test ! -e /tests/test.sh; " + COMMANDS["good"] + "; echo PATCH_RECORDED"

VERIFY = "#!/bin/bash\n" + INIT + r"""
test ! -e /bridge/model
test ! -e /opt/autolith/bin/autolith
test ! -e /app/result.bin
patch=/logs/artifacts/model.patch
test -f "$patch"
sha256sum "$patch" > /logs/verifier/received.sha256
hostname > /logs/verifier/container
if test -s "$patch"; then git apply --binary "$patch"; fi
python -I - <<'PY'
from pathlib import Path
import json
p = Path("result.bin")
ok = p.is_file() and p.read_bytes() == bytes([0, 42, 255])
result = dict(name="committed bytes", status="passed" if ok else "failed", duration=0)
root = Path("/logs/verifier")
(root/"reward.json").write_text(json.dumps(dict(reward=int(ok))))
(root/"ctrf.json").write_text(json.dumps(dict(results=dict(tests=[result]))))
PY
"""


def write_task(root: Path):
    (root / "environment").mkdir(parents=True)
    (root / "tests").mkdir()
    (root / "instruction.md").write_text(PROMPT)
    # Use Docker's network-less namespace in both containers. Do not mount
    # tools or control sockets in the verifier. Require a cached image.
    (root / "environment/docker-compose.yaml").write_text(
        "services:\n  main:\n    network_mode: none\n    pull_policy: never\n"
        "    security_opt: [no-new-privileges:true]\n    pids_limit: 256\n")
    (root / "task.toml").write_text(f"""
schema_version = "1.3"
artifacts = ["/logs/artifacts/model.patch"]
[task]
name = "lain/patch-control"
[environment]
docker_image = "{IMAGE}"
cpus = 2
memory_mb = 8192
[agent]
timeout_sec = 180
[verifier]
environment_mode = "separate"
timeout_sec = 60
[[verifier.collect]]
command = "{COLLECT}"
timeout_sec = 30
""")
    (root / "tests/test.sh").write_text(VERIFY)


class Control(BaseAgent):
    instruction_text = PROMPT

    @staticmethod
    def name():
        return "lain-patch-test"

    def version(self):
        return "1"

    def __init__(self, *, case, **kwargs):
        super().__init__(**kwargs)
        self.case = case

    async def setup(self, environment):
        await checked(environment, INIT)

    async def act(self, environment, instruction):
        await checked(environment, "set -eu; cd /app; " + COMMANDS[self.case])
        return {}

    async def run(self, instruction, environment, context):
        if instruction.strip() != self.instruction_text:
            raise ValueError("Expected only the synthetic control")
        identity = await checked(environment, "hostname")
        details = await self.act(environment, instruction)
        context.metadata = dict(container=identity, case=self.case, **details,
                                receipt=await committed(environment, BASE))
