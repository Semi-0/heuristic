"""Install the same Lain review clock in both of the staged milestone paths."""
from pathlib import Path
import sys
import tomllib

from stage_deferred_review import stage as install
from stage_guard import OBS, ROOT, compact


def link(text, closure):
    # Only the trusted declarations are linked. The original clock remains
    # a lexical input. No received program or observation is rewritten.
    parts = [
        ("(define step:attention", closure + "(define step:attention"),
        ("pending retain due wants invite", "pending retain due urgent wants invite"),
        ("credits team next review wake", "credits team proposed next review wake"),
        ("(define wants (or due (or (step:attention rows) expired)))",
         "(define urgent (step:attention rows))\n(define wants (or due (or urgent expired)))"),
        ("(define next (data:pick (or invite", "(define proposed (data:pick (or invite"),
        ("(define review (data:get (data:record true (step:due board limit)",
         "(define next (review:queue urgent pending earlier now check proposed))\n"
         "(define review (data:get (data:record true (step:due board limit)")
    ]
    for old, new in parts:
        if text.count(old) != 1:
            raise ValueError(f"Check the milestone interface at {old}")
        text = text.replace(old, new)
    if len(text.encode("utf-16-le")) // 2 > 32768:
        raise ValueError("Installed Lain source too long")
    return text


def stage(destination):
    root = destination.absolute()
    install(root)
    obs = root / OBS.relative_to(ROOT)
    profile = (obs / "portfolios/deferred.toml").read_text()
    spec = tomllib.loads(profile)
    clock = compact((obs / "review_queue.lain").read_text()).rstrip() + "\n"
    for old, new in ((spec["offer"], "queued_query.lain"),
                     (spec["library"][0], "queued_milestones.lain")):
        if profile.count(old) != 1:
            raise ValueError("Expected a unique resource in the deferred profile")
        with (obs / new).open("x") as f:
            f.write(link((obs / old).read_text(), clock))
        profile = profile.replace(old, new)
    with (obs / "portfolios/queued.toml").open("x") as f:
        f.write(profile)
    print("Installed queued feedback at", root)


if __name__ == "__main__":
    stage(Path(sys.argv[1]))
