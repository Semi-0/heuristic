"""Install the paired pilot with the same bounded accounting window for both routes."""
from pathlib import Path
import subprocess
import sys

from stage_guard import OBS
from stage_paced import stage as install


def stage(destination):
    root = destination.absolute()
    install(root)
    cmd = ["git", "-C", str(root), "apply", "--whitespace=error"]
    patch = str(OBS/"deepswe"/"settlement.patch")
    subprocess.run([*cmd, "--check", patch], check=True)
    subprocess.run([*cmd, patch], check=True)
    print("Installed paired provider settlement at", root)


if __name__ == "__main__":
    stage(Path(sys.argv[1]))
