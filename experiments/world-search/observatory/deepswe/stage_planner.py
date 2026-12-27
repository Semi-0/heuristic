"""Add an optional role-specific reference to the staged supervisor."""
from pathlib import Path
import subprocess
import sys

from stage_guard import OBS
from stage_offer import stage as stage_offer


def stage(destination):
    root = destination.absolute()
    stage_offer(root)
    patch = str(OBS/"deepswe/planner-context.patch")
    apply = ["git", "-C", str(root), "apply", "--whitespace=error"]
    subprocess.run([*apply, "--check", patch], check=True)
    subprocess.run([*apply, patch], check=True)


if __name__ == "__main__":
    stage(Path(sys.argv[1]))
