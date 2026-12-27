"""Add an opt-in direct-command receipt to a fresh copy of the paired endpoint."""
from pathlib import Path
import subprocess
import sys
import tomllib

from stage_guard import OBS, ROOT, split
from stage_settlement_view import stage as install


def stage(destination):
    root = destination.absolute()
    install(root)
    obs = root/OBS.relative_to(ROOT)
    cmd = ["git", "-C", str(root), "apply", "--whitespace=error"]
    patch = str(OBS/"deepswe"/"dispatch-outcome.patch")
    subprocess.run([*cmd, "--check", patch], check=True)
    subprocess.run([*cmd, patch], check=True)
    base = (obs/"portfolios/paced.toml").read_text()
    program, = tomllib.loads(base)["program"]
    shell = '(data:record :op "shell" :type "exit" :readers (data:vector name))'
    before, after = split((obs/program).read_text(), shell)
    body = (obs/"dispatch_outcome.lain").read_text()+before+after.replace(
        shell, "(dialogue:return-exit "+shell+")", 1)
    target = "deepswe/receipted.lain"
    with (obs/target).open("x") as f:
        f.write(body)
    with (obs/"portfolios/receipted.toml").open("x") as f:
        f.write(base.replace(program,target))
    print("Installed private dispatch receipts at", root)


if __name__ == "__main__":
    stage(Path(sys.argv[1]))
