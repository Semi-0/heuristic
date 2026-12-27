"""Install the paired telemetry and guarded observer on a fresh interrupt tree."""
from pathlib import Path
import subprocess
import sys

from stage_guard import OBS
from stage_interrupt import stage as install


def stage(destination):
    root=destination.absolute()
    install(root)
    patch=str(OBS/"deepswe"/"paired-view.patch")
    cmd=["git","-C",str(root),"apply","--whitespace=error"]
    subprocess.run([*cmd,"--check",patch],check=True)
    subprocess.run([*cmd,patch],check=True)
    print("Installed paired feedback view at",root)


if __name__=="__main__":
    stage(Path(sys.argv[1]))
