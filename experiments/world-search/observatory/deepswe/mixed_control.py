"""Run one private scripted opening against the default portfolio. No provider or grader."""
import argparse
import json
import os
from pathlib import Path
from unittest.mock import patch

import agenda_control as control
import alongside_control as tools
from alongside_control import BAD, SELF, Deferred
from open_control import GOAL, REVISED, Probes, create, reject

CASES = {"later":"Plan after the probe", "together":"Plan with the probe",
         "busy":"Tool returns during inference", "invalid":"Commands survive a rejected plan",
         "same":"Wait for the requested workspace", "cut":"Truncated opening and correction"}
BOTH = '(define plan (plan:team (data:vector "left" "right")))'
HOLD = 12.0
NOTE = "Check your private result before acting. Δ"


def replies(case):
    def action(name, **fields):
        return dict(text=json.dumps(dict(action=name,**fields)))
    submit = action("submit")
    if case in ("later","together"):
        start = action("start",workers={"left":"probe"},
                       **({"source":REVISED} if case=="together" else {}))
        script = dict(architect=[start],right=[action("inspect",command="commit-product"),submit])
        if case=="later":
            script["left"] = [action("revise",source=REVISED)]
        return script
    plan = {"invalid":BAD, "busy":BOTH, "same":SELF, "cut":SELF}[case]
    opening = action("start",workers={"left":"commit-product"},source=plan,notes={"left":NOTE})
    seen = dict(worker="left",command="commit-product",exit=0,stdout="committed=42",stderr="",
                unverified_assignment=NOTE)
    if case=="invalid":
        seen["opening_plan_rejected"] = True
    script = dict(architect=[opening],left=[dict(cases=[dict(submit,observed=seen)])])
    if case=="busy":
        script["right"] = [dict(action("leave"),wait="verified")]
    if case=="cut":
        cut = action("start",workers={"right":"probe","tool":"probe"},source=BOTH)
        script["architect"].insert(0,dict(cut,truncated=True))
    return script


def run(folder,case):
    delay = case in ("later","together")
    with patch.object(control,"GOAL",GOAL), patch.object(tools,"DELAY",HOLD), \
         patch.object(control.task_adapter,"rejected",reject):
        control.exercise(folder,assembly=None,responses=lambda:replies(case),
                         workspaces=Deferred if delay else Probes,
                         create=create,revisions=int(case!="invalid"))


if __name__=="__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder",type=Path)
    parser.add_argument("case",choices=CASES)
    args = parser.parse_args()
    run(args.folder.resolve(),args.case)
