"""Exercise ordinary portfolio tickets with fixed replies and a local checkout."""
import argparse
import json
import os
from pathlib import Path
import queue
import time
from unittest.mock import patch

import agenda_control as control
from open_control import DIRECT, GOAL, REVISED, Probes, create, reject

# Same peer, work and eventual policy in each pair. The two special cases
# exercise a rejected source and a plan that wants the busy sender back.
CASES = ("share", "share+revise", "inspect+revise", "inspect", "invalid", "invalid-only", "self")
BAD = '(define plan (plan:team (data:vector "missing")))'
SELF = '(define plan (plan:select (network [rows board] (data:vector "left"))))'
DELAY = 7.0


def replies(case):
    def action(name, **fields):
        return dict(text=json.dumps(dict(action=name, **fields)))

    source = {"invalid": BAD, "invalid-only": BAD, "self": SELF}.get(case, REVISED)
    kind = case if case.startswith(("share", "inspect")) else "share+revise"
    command = "commit-product" if case == "self" else "probe"
    if case == "invalid-only":
        first = [action("revise", source=source)]
    elif kind.endswith("+revise"):
        first = [action(kind, command=command, source=source)]
    else:
        first = [action(kind, command=command), action("revise", source=source)]
    script = dict(architect=[dict(text=DIRECT)], left=first)
    if case == "self":
        first.append(action("submit"))
    else:
        if case in ("invalid", "invalid-only"):
            first.append(action("revise", source=REVISED))
        edit = action("inspect", command="commit-product")
        if kind.startswith("share") and case != "invalid-only":
            # This reply can arrive only after the shared output. The
            # request itself must already be in flight in the paired case.
            edit["wait"] = "output-available"
        script["right"] = [edit, action("submit")]
    return script


class Journal(control.Record):
    def event(self, role, kind, **fields):
        key = super().event(role, kind, **fields)
        if role == "left" and kind == "output":
            (self.path/"output-available").touch()
        return key


class Deferred(Probes):
    """Delay only delivery to the consumer. A withdrawn ticket stays withdrawn."""
    def launch(self, role, command):
        super().launch(role, command)
        if role == "left":
            self.visible_at = time.monotonic() + DELAY

    def receive(self, timeout):
        if set(self.jobs) == {"left"}:
            wait = self.visible_at - time.monotonic()
            if wait > 0:
                time.sleep(min(timeout, wait))
                if time.monotonic() < self.visible_at:
                    raise queue.Empty
        return super().receive(timeout)


def run(folder, case):
    work = Deferred if case.startswith("inspect") else Probes
    with patch.object(control, "GOAL", GOAL), patch.object(control, "Record", Journal), \
            patch.object(control.task_adapter, "rejected", reject):
        control.exercise(folder, assembly="open", responses=lambda: replies(case),
                         workspaces=work, create=create, revisions=2)


if __name__ == "__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("case", choices=CASES)
    args = parser.parse_args()
    run(args.folder.resolve(), args.case)
