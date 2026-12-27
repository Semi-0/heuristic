"""Stage the assignment projection separately from the measured solver."""
from pathlib import Path
import subprocess
import sys

from stage_guard import OBS
from stage_live_reviews import stage as install


def stage(destination):
    root = destination.absolute()
    install(root)
    cmd = ["git","-C",str(root),"apply","--whitespace=error"]
    patches = [str(OBS/"deepswe"/p) for p in ("assignment-links.patch","assignment-live.patch")]
    subprocess.run([*cmd,"--check",*patches],check=True)
    subprocess.run([*cmd,*patches],check=True)
    print("Installed assignment projection at",root)


if __name__=="__main__":
    stage(Path(sys.argv[1]))
