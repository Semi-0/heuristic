"""Build the paired endpoint with an observer that distinguishes solver exit and accounting."""
from pathlib import Path
import subprocess
import sys

from stage_guard import OBS
from stage_settlement import stage as install


def stage(destination):
    root = destination.absolute()
    install(root)
    cmd = ["git", "-C", str(root), "apply", "--whitespace=error"]
    patch = str(OBS/"deepswe"/"settlement-view.patch")
    subprocess.run([*cmd, "--check", patch], check=True)
    subprocess.run([*cmd, patch], check=True)
    print("Installed accounting projection at", root)


if __name__ == "__main__":
    stage(Path(sys.argv[1]))
