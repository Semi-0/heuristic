"""Expose the optional review combinator to both author and reviewer offline."""
from pathlib import Path
import sys
import tomllib

from stage_guard import OBS, ROOT, compact
from stage_planner import stage as stage_planner


def stage(destination):
    root = destination.absolute()
    stage_planner(root)
    obs = root/OBS.relative_to(ROOT)
    base = (obs/"portfolios/briefed.toml").read_text()
    spec = tomllib.loads(base)
    # Strip whole comment lines and indentation from the installed modules
    # only. The extra network and all model input remain separate sources.
    packed = compact("\n".join((obs/name).read_text() for name in spec["library"]))
    guide = (obs/"overlap.txt").read_text()
    files = {"milestones_compact.lain": packed}
    size = len((packed+"\n"+(obs/"overlap.lain").read_text()).encode("utf-16-le")) // 2
    if size > 32768:
        raise ValueError("Installed modules exceed the declaration limit")
    lines = []
    for line in base.splitlines():
        field = line.partition("=")[0].strip()
        if field == "library":
            line = 'library = ["milestones_compact.lain", "overlap.lain"]'
        if field in ("author", "review"):
            name = "overlap_"+field+".txt"
            files[name] = (obs/spec[field]).read_text()+"\n"+guide
            line = f'{field} = "{name}"'
        lines.append(line)
    files["portfolios/overlap.toml"] = "\n".join(lines)+"\n"
    for name, body in files.items():
        with (obs/name).open("x") as f:
            f.write(body)
    print("Installed overlap portfolio",size,"UTF-16 units at",obs)


if __name__=="__main__":
    stage(Path(sys.argv[1]))
