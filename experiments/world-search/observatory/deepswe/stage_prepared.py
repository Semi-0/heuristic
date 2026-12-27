"""Bind prepared Lain operations in a fresh sibling of the frozen workspace."""
from pathlib import Path
import subprocess
import sys
import tomllib

from stage_guard import OBS, ROOT, compact
from stage_revisit import stage as install


def stage(destination):
    root = destination.absolute()
    install(root)
    obs = root / OBS.relative_to(ROOT)
    profile = (obs / "portfolios/arrival.toml").read_text()
    original = tomllib.loads(profile)["offer"]
    module = obs / "prepared_query.lain"
    with module.open("x") as f:
        f.write((obs / original).read_text())
    command = ["git", "-C", str(obs), "apply", "--whitespace=error"]
    for name in ("prepared-offer.patch", "prepared-view.patch"):
        patch = obs / "deepswe" / name
        subprocess.run([*command, "--check", str(patch)], check=True)
        subprocess.run([*command, str(patch)], check=True)
    program = compact((obs / "prepared.lain").read_text() + "\n" + module.read_text())
    if len(program.encode("utf-16-le")) // 2 > 32768:
        raise ValueError("Prepared offer exceeds the installed source limit")
    module.write_text(program)
    with (obs / "portfolios/prepared.toml").open("x") as f:
        f.write(profile.replace(original, module.name))
    print("Installed prepared query at", root)


if __name__ == "__main__":
    stage(Path(sys.argv[1]))
