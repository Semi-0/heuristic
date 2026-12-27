"""Install the optional finite-search module in a fresh first-receipt tree."""
from pathlib import Path
import sys
import tomllib

from stage_arrival import stage as install
from stage_guard import OBS, ROOT


def stage(destination):
    root = destination.absolute()
    install(root)
    obs = root / OBS.relative_to(ROOT)
    # The search library already has its own opt-in scope in the isolated
    # OpenSession. Preserve the existing mounts and declaration protocol.
    library = obs / "study.lain"
    source = library.read_text() + "\n" + (obs / "revisit.lain").read_text()
    if len(source.encode("utf-16-le")) // 2 > 32768:
        raise ValueError("Isolated search library exceeds the source limit")
    profile = tomllib.loads((obs / "portfolios/arrival.toml").read_text())
    program, = profile["program"]
    interface = obs / program
    old = interface.read_text()
    anchor = "(study:explore trial indices) offers :replace(axis,values,indices)."
    if old.count(anchor) != 1:
        raise ValueError("Check the installed search reference")
    addition = (" (study:revisit trial indices) has the same API and remembers removed"
                " solutions within one fixed trial. Use it for small domains that may reopen."
                " Each result reports :retained answers and :slices searched in this edit.")
    library.write_text(source)
    interface.write_text(old.replace(anchor, anchor + addition))
    print("Installed study:revisit in", root)


if __name__ == "__main__":
    stage(Path(sys.argv[1]))
