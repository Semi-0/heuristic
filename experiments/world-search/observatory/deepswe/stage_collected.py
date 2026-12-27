"""Link the Lain row traversal into the isolated milestone library only."""
from pathlib import Path
import sys
import tomllib

from stage_guard import OBS, ROOT, compact
from stage_review_queue import stage as install


def stage(destination):
    root = destination.absolute()
    install(root)
    obs = root / OBS.relative_to(ROOT)
    profile = (obs / "portfolios/queued.toml").read_text()
    original = tomllib.loads(profile)["library"][0]
    source = (obs / original).read_text()
    mapper = compact((obs / "collect_rows.lain").read_text()).rstrip()
    start = "(define plan:milestones"
    old = "(step:build jobs make (data:vector))"
    if profile.count(original) != 1 or source.count(start) != 1 or source.count(old) != 1:
        raise ValueError("Check the installed milestone interface")
    head, tail = source.split(start)
    if old not in tail:
        raise ValueError("Expected the row builder in plan:milestones")
    library = head + mapper + "\n" + start + tail.replace(old, "(step:collect jobs make)")
    if len(library.encode("utf-16-le")) // 2 > 32768:
        raise ValueError("Installed Lain source too long")
    with (obs / "collected_milestones.lain").open("x") as f:
        f.write(library)
    with (obs / "portfolios/collected.toml").open("x") as f:
        f.write(profile.replace(original, "collected_milestones.lain"))
    print("Installed ordered Lain row collection at", root)


if __name__ == "__main__":
    stage(Path(sys.argv[1]))
