"""Shared, agent-independent observations at a DeepSWE submission boundary."""
from hashlib import sha256
from pathlib import Path
import re


async def checked(environment, command, timeout=30):
    result = await environment.exec(command=command, timeout_sec=timeout)
    if result.return_code != 0:
        raise RuntimeError(f"Task command exited {result.return_code}: {(result.stderr or '')[-500:]}")
    return (result.stdout or "").strip()


async def committed(environment, base):
    """Run Git only in the isolated agent environment, never on a host checkout."""
    if not re.fullmatch("[0-9a-f]{40}", base):
        raise ValueError("Invalid base revision")
    output = await checked(environment, f"""
        set -eo pipefail
        cd /app
        git merge-base --is-ancestor {base} HEAD
        git rev-parse HEAD
        git diff --binary {base} HEAD | sha256sum
        git status --porcelain -z | wc -c
    """, timeout=300)
    head, digest, dirty = output.splitlines()
    if not re.fullmatch("[a-f0-9]{40}", head) or not re.fullmatch("[0-9a-f]{64}  -", digest):
        raise ValueError("Unrecognised Git receipt")
    return dict(base=base, head=head, patch=digest[:64], dirty=int(dirty) != 0)


def reconcile(receipt, path: Path, verifier_digest):
    """An empty patch is distinguishable from a missing or altered artifact."""
    if path.is_symlink() or not path.is_file():
        raise ValueError("Missing or invalid patch artifact")
    digest = sha256(path.read_bytes()).hexdigest()
    if digest != receipt["patch"] or digest != verifier_digest:
        raise ValueError("Agent, collected and verifier patches disagree")
    return digest
