"""Read all three dispatch controls in a separate workspace. No provider access."""
from pathlib import Path
import subprocess
import sys

from stage_guard import OBS
from stage_deliberation import stage as install


def stage(destination):
    root = destination.absolute()
    install(root)
    patch = str(OBS/"deepswe/budget-evidence.patch")
    cmd = ["git","-C",str(root),"apply","--whitespace=error"]
    subprocess.run([*cmd,"--check",patch],check=True)
    subprocess.run([*cmd,patch],check=True)


if __name__=="__main__":
    stage(Path(sys.argv[1]))
