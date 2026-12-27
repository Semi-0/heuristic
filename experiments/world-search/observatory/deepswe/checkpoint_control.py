"""Exercise the installed Lain checkpoint policy using only disposable local fixtures."""
import argparse
import json
import os
from pathlib import Path
from unittest.mock import patch

from direct_control import control, reply, GOAL, Probes, create, reject
from responsive_control import NOTE, REPLACEMENT

# The malformed edit has the same duplicate field as the rejected SCC action.
INVALID = dict(text='{"action":"inspect","command":"commit-product","action":"inspect"}')


def replies(case):
    start = reply("start", workers={"left": "probe"})
    finish = reply("inspect+submit", command="commit-product")
    if case == "reject":
        return dict(architect=[start, reply("revise", source=REPLACEMENT)],
                    left=[INVALID, reply("leave")], tool=[finish])
    if case == "clock":
        # No worker action or signal can trigger this revision. The original
        # completion remains pending until the independent worker succeeds.
        return dict(architect=[start, reply("revise", source=REPLACEMENT)],
                    left=[dict(reply("leave"), wait="verified")], tool=[finish])
    if case == "repeat":
        return dict(architect=[start, reply("yield"), reply("yield")],
                    left=[INVALID, reply("inspect", command="probe"),
                          reply("signal", name="review", to=["architect"], message=NOTE), finish])
    if case == "direct":
        return dict(architect=[start], left=[finish])
    raise ValueError(case)


def exercise(root, case):
    with patch.object(control, "GOAL", GOAL), patch.object(control.task_adapter, "rejected", reject):
        control.exercise(root/case, assembly="checkpoint", responses=lambda: replies(case),
                         workspaces=Probes, create=create, revisions=int(case in ("reject", "clock")),
                         slots=1 if case == "repeat" else 4, seconds=450 if case == "clock" else 120)


if __name__ == "__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("case", choices=("reject", "repeat", "direct", "clock"))
    args = parser.parse_args()
    root = args.folder.resolve()
    root.mkdir(exist_ok=True, mode=0o700)
    exercise(root, args.case)
