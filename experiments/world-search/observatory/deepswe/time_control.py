"""Use one policy for a slow tool or model with two different solve budgets."""
import argparse
import os
from pathlib import Path
from threading import Timer
from unittest.mock import patch

import agenda_control as control
from open_control import GOAL, Probes, create
from timer_control import responses
from tool_timer_control import CHECK_MS, DELAY, SlowTool

CASES = ("model-short","model-long","tool-short","tool-long","early")
PROGRAM = f"""(define current (plan:always (data:vector "left")))
(define short (network [rows b] (< (data:get (data:get b :clock) :remaining-ms) 120000)))
(define slow-model (network [rows b] (< 1000 (plan:time b "left" :model-ms 0))))
(define slow-tool (network [rows b] (< 500 (plan:time b "left" :tool-ms 0))))
(define check-tool (plan:when slow-tool (plan:always (data:vector "tool")) current))
(define check-wait (plan:when slow-model (plan:always (data:vector "right")) check-tool))
(define plan (plan:after {CHECK_MS} (plan:select (plan:when short check-wait current))))"""


def budget(case):
    return 300 if case.endswith("-long") else 90


def script(case):
    calls = responses("early")
    calls["architect"] = [dict(text=PROGRAM)]
    calls["tool"] = calls["right"]
    if case.startswith("model-"):
        calls["left"][0]["wait"] = "available"
    return calls


def run(folder,case):
    timers = []

    class Record(control.Record):
        def event(self,role,kind,**fields):
            uid = super().event(role,kind,**fields)
            if (case.startswith("model-") and role=="left" and kind=="model_request" and not timers):
                timer = Timer(DELAY, (self.path/"available").touch)
                timers.append(timer)
                timer.start()
            return uid

    try:
        with patch.object(control, "Record", Record), patch.object(control, "GOAL", GOAL):
            control.exercise(folder, assembly="open", responses=lambda:script(case), revisions=1,
                             workspaces=SlowTool if case.startswith("tool-") else Probes,
                             create=create, seconds=budget(case))
    finally:
        for timer in timers:
            timer.cancel()
            timer.join()


if __name__=="__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("case", choices=CASES)
    args = parser.parse_args()
    run(args.folder.resolve(),args.case)
