"""Stage the direct watch with private dispatch history. No change to prior clients."""
from pathlib import Path
import subprocess
import sys
import tomllib

from stage_direct import stage as stage_direct
from stage_guard import OBS, ROOT, split


def stage(destination):
    root = destination.absolute()
    stage_direct(root)
    obs = root/OBS.relative_to(ROOT)
    patch = str(OBS/"deepswe/dispatch-history.patch")
    apply = ["git", "-C", str(root), "apply", "--whitespace=error"]
    subprocess.run([*apply, "--check", patch], check=True)
    subprocess.run([*apply, patch], check=True)

    base = (obs/"portfolios/watched.toml").read_text()
    program, = tomllib.loads(base)["program"]
    before, after = split((obs/program).read_text(), "(data:merge work-plan ")
    opt = after.replace("work-plan ", "(dialogue:remember-start work-plan) ", 1)
    with (obs/"deepswe/remembered.lain").open("x") as f:
        f.write((obs/"dispatch_history.lain").read_text()+before+opt)
    with (obs/"portfolios/remembered.toml").open("x") as f:
        f.write(base.replace(program, "deepswe/remembered.lain"))
    print("Installed remembered portfolio at", obs)


if __name__ == "__main__":
    stage(Path(sys.argv[1]))
