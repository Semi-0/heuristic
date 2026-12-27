"""Stage the all-live follow-up fixture separately from single-review recordings."""
from pathlib import Path
import subprocess
import sys

from stage_guard import OBS
from stage_grant_profile import stage as install


def stage(destination):
    root = destination.absolute()
    install(root)
    cmd = ["git","-C",str(root),"apply","--whitespace=error"]
    patch = str(OBS/"deepswe/open-reviews.patch")
    subprocess.run([*cmd,"--check",patch],check=True)
    subprocess.run([*cmd,patch],check=True)
    print("Installed live follow-up reviews at",root)


if __name__=="__main__":
    stage(Path(sys.argv[1]))
