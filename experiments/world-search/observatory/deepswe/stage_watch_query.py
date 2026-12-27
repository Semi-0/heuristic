"""Link the existing Lain watch once at the offer port in a separate workspace."""
from pathlib import Path
import sys
import tomllib

from stage_guard import OBS, ROOT, split
from stage_review_audit import stage as stage_review


def stage(destination):
    root = destination.absolute()
    stage_review(root)
    obs = root/OBS.relative_to(ROOT)
    base = (obs/"portfolios/questioned.toml").read_text()
    spec = tomllib.loads(base)
    def read(name):
        return (obs/name).read_text()

    head, tail = split(read(spec["initial"]), "(define supervise:create")
    watch, opening = split(tail, ";; The opening request")
    rules, _ = split(read(spec["offer"]), "(flow:machine ")
    _, monitor = split(read("supervision.lain"), "(define step:watch\n")
    monitor, _ = split(monitor, "(define plan:supervise")
    if opening.count("supervise:watch") != 2:
        raise ValueError("Check opening and subsequent wakes")
    files = {
        "opening_query.lain": "\n".join([rules, monitor, read("launch_clock.lain"), watch,
                                          read("watch_query.lain")]),
        "deepswe/request_watch.lain": head+read("watch_offer.lain")+
                                      opening.replace("supervise:watch","observe:request"),
        "portfolios/resampled.toml": base.replace(spec["initial"],"deepswe/request_watch.lain")
                                          .replace(spec["offer"],"opening_query.lain"),
    }
    for name, body in files.items():
        with (obs/name).open("x") as f:
            f.write(body)
    print("Installed resampled portfolio at",obs)


if __name__=="__main__":
    stage(Path(sys.argv[1]))
