"""Link the same deadline operation into both installed Lain controllers."""
from pathlib import Path
import sys
import tomllib

from stage_feedback_timing import stage as install
from stage_guard import OBS, ROOT, compact


def link(text, closure):
    start = "(define step:attention"
    bindings = "summary hints result wait]"
    gate = "(define wait (and live "
    site = ":tasks jobs :past now :check next"
    if any(text.count(key) != 1 for key in (start, bindings, gate, site)):
        raise ValueError("Check the installed milestone interface")
    decision = ("(define delivery (review:delivery earlier now expired invite pending "
                "room funds remaining board current))\n")
    linked = text.replace(start, closure + start).replace(bindings, "delivery " + bindings)
    linked = linked.replace(gate, decision + gate.replace("live", "(data:get delivery :listen)"))
    linked = linked.replace(site, site.replace("now", "(data:get delivery :through)"))
    if len(linked.encode("utf-16-le")) // 2 > 32768:
        raise ValueError("Installed Lain source too long")
    return linked


def stage(destination):
    root = destination.absolute()
    install(root)
    obs = root / OBS.relative_to(ROOT)
    profile = (obs / "portfolios/prepared.toml").read_text()
    spec = tomllib.loads(profile)
    closure = compact((obs / "review_through.lain").read_text()).rstrip() + "\n"
    for old, new in ((spec["offer"], "deferred_query.lain"),
                     (spec["library"][0], "deferred_milestones.lain")):
        if profile.count(old) != 1:
            raise ValueError("Expected a unique resource in the prepared profile")
        with (obs / new).open("x") as f:
            f.write(link((obs / old).read_text(), closure))
        profile = profile.replace(old, new)
    with (obs / "portfolios/deferred.toml").open("x") as f:
        f.write(profile)
    print("Installed deferred deadline review at", root)


if __name__ == "__main__":
    stage(Path(sys.argv[1]))
