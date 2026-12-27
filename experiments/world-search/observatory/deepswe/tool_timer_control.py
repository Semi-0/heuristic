"""Run a controlled tool delay through the normal OpenSession dialogue."""
import argparse
import json
import os
from pathlib import Path
import time
from unittest.mock import patch

import agenda_control as control
from alongside_control import Deferred
from open_control import GOAL, Probes, create
from timer_control import program, responses, ALARM_MS

DELAY = 12
CHECK_MS = 3500
CASES = ("wait", "expand", "early", "keep", "replace")


def policy(case):
    if case == "replace":
        return '(define plan (plan:after 30000 (plan:team (data:vector "left"))))'
    return program(case).replace(f"(plan:after {ALARM_MS} ", f"(plan:after {CHECK_MS} ")


def script(case):
    replies = responses("early")
    replies["architect"] = [dict(text=policy(case))]
    if case == "replace":
        # Replace an armed timer while the only worker is waiting on
        # its own tool. The new opening offer has zero model grants.
        replies["left"] = [dict(text=json.dumps(dict(action="inspect+revise",
                            command="commit-product", source=policy("expand"))))]
    return replies


class SlowTool(Deferred):
    def launch(self, role, command):
        super().launch(role, command)
        if role == "left":
            self.visible_at = time.monotonic() + DELAY


def run(folder, case):
    with patch.object(control, "GOAL", GOAL):
        control.exercise(folder, assembly="open", responses=lambda:script(case), revisions=1+int(case=="replace"),
                         workspaces=Probes if case == "early" else SlowTool, create=create)


if __name__ == "__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("case", choices=CASES)
    args = parser.parse_args()
    run(args.folder.resolve(), args.case)
