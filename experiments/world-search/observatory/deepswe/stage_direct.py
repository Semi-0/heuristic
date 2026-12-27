"""Stage the optional Lain watch on a fresh sibling, leaving pinned profiles intact."""
from pathlib import Path
import sys
import tomllib

from stage_guard import OBS, ROOT, split
from stage_overlap import stage as stage_overlap


def stage(destination):
    root = destination.absolute()
    stage_overlap(root)
    obs = root/OBS.relative_to(ROOT)
    base = (obs/"portfolios/overlap.toml").read_text()
    spec = tomllib.loads(base)
    program, = spec["program"]
    initial = spec["initial"]
    prefix, start = split((obs/program).read_text(), "(define start-work\n")
    _, suffix = split(start, ";; A worker can opt into a check")
    before, after = split((obs/initial).read_text(), "(step:direct ")
    files = {
        "deepswe/watched.lain": prefix+(obs/"watch_direct.lain").read_text()+suffix,
        "deepswe/launch.lain": (obs/"launch_clock.lain").read_text()+before+
                               after.replace("step:direct ", "step:launched ", 1),
        "portfolios/watched.toml": base.replace(program, "deepswe/watched.lain")
                                      .replace(initial, "deepswe/launch.lain"),
    }
    for name, body in files.items():
        with (obs/name).open("x") as f:
            f.write(body)
    print("Installed watched portfolio at", obs)


if __name__ == "__main__":
    stage(Path(sys.argv[1]))
