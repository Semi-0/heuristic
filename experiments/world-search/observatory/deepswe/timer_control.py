"""Exercise an authored timer on a real portfolio with scripted inference."""
import argparse
import json
import os
from pathlib import Path
from threading import Timer
from unittest.mock import patch

import agenda_control as control
from open_control import GOAL, Probes, create, reject

DELAY = 12
ALARM_MS = 1500
POLICY = """(define first-worker (plan:dispatch (data:vector "left")))
(define expired (plan:seen (data:record :source "session" :kind "timer")))
(define continue-left (plan:always :stay))
(define try-right (plan:always (plan:team (data:vector "right"))))
"""
CASES = ("wait", "expand", "early", "keep", "recover")


def program(case):
    if case == "recover":
        return f"""(define current (plan:always (data:vector "left")))
(define slow (plan:seen (data:record :source "session" :kind "timer")))
(define failed (plan:seen (data:record :source "right" :kind "refutation")))
(define repeated (plan:seen (data:record :source "tool" :kind "pruned")))
(define probes (plan:when failed (plan:always (data:vector "tool"))
                                (plan:always (data:vector "right"))))
(define rank (plan:when repeated current (plan:when slow probes current)))
(define plan (plan:after {ALARM_MS} (plan:select rank)))"""
    on_timeout = "continue-left" if case == "keep" else "try-right"
    route = f"(plan:route first-worker (plan:when expired {on_timeout} continue-left))"
    if case != "wait":
        route = f"(plan:after {ALARM_MS} {route})"
    return POLICY + f"(define plan {route})"


def responses(case):
    def work(hold=False):
        first = dict(text=json.dumps(dict(action="inspect", command="commit-product")))
        if hold:
            first["wait"] = "available"
        return [first, dict(text=json.dumps(dict(action="submit")))]
    script = dict(architect=[dict(text=program(case))], left=work(case != "early"), right=work())
    if case == "recover":
        script["tool"] = work()
    return script


def run(path, case):
    timers = []

    class Record(control.Record):
        pruned = False

        def event(self, role, kind, **fields):
            uid = super().event(role, kind, **fields)
            if role == "left" and kind == "model_request" and case != "early" and not timers:
                timer = Timer(30 if case == "recover" else DELAY, (self.path/"available").touch)
                timers.append(timer)
                timer.start()
            if case == "recover":
                # Ensure both speculative branches finish while the same
                # independent request is still in flight.
                if kind == "pruned":
                    self.pruned = True
                elif kind == "order" and self.pruned:
                    (self.path/"available").touch()
            return uid

    try:
        with patch.object(control, "Record", Record), patch.object(control, "GOAL", GOAL):
            if case == "recover":
                with patch.object(control.task_adapter, "rejected", reject):
                    control.exercise(path, assembly="open", responses=lambda:responses(case),
                                     workspaces=Probes, create=lambda root:create(root, ("right", "tool")),
                                     revisions=1)
            else:
                control.exercise(path, assembly="open", responses=lambda:responses(case),
                                 workspaces=Probes, create=create, revisions=1)
    finally:
        for timer in timers:
            timer.cancel()
            timer.join()


if __name__ == "__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("case", choices=CASES)
    args = parser.parse_args()
    run(args.folder.resolve(), args.case)
