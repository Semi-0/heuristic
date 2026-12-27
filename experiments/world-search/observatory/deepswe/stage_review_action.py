"""Install the optional review question and dispatch-aware observer in a new tree."""
from pathlib import Path
import subprocess
import sys

from stage_dispatch import stage as stage_dispatch
from stage_guard import OBS, ROOT


def stage(destination):
    root = destination.absolute()
    stage_dispatch(root)
    obs = root/OBS.relative_to(ROOT)
    # Keep the original live control importable by its independent auditor.
    with (obs/"deepswe/question_flash.py").open("x") as f:
        f.write((obs/"deepswe/dispatch_flash.py").read_text())
    apply = ["git","-C",str(root),"apply","--whitespace=error"]
    patch = str(OBS/"deepswe/review-action.patch")
    subprocess.run([*apply,"--check",patch],check=True)
    subprocess.run([*apply,patch],check=True)
    spec = (obs/"portfolios/remembered.toml").read_text()
    with (obs/"portfolios/questioned.toml").open("x") as f:
        f.write(spec.replace('"audience"', '"question", "audience"'))
    print("Installed questioned portfolio at",obs)


if __name__=="__main__":
    stage(Path(sys.argv[1]))
