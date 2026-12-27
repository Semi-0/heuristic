"""Exercise an optional return to the author via the ordinary solve endpoint."""
import argparse
import json
import os
from pathlib import Path
from unittest.mock import patch

import agenda_control as control
import signal_control as signals
from note_control import NOTE, action, observed
from open_control import GOAL, create
from task_adapter import require

PROGRAM = """(define notify (plan:seen (data:record :kind "signal-violet" :source "left")))
(define plan (plan:consult-once notify 60000 (plan:team (data:vector "left"))))"""
CASES = ("yield", "revise", "invalid", "reject", "expiry", "busy", "silent")


def responses(case):
    source = PROGRAM
    if case=="expiry":
        source = source.replace("60000","3000")
    if case=="silent":
        source = source.replace("signal-violet","signal-other")
    review = {"yield":action("yield"), "revise":action("revise",source=signals.HANDOFF),
              "invalid":action("inspect",command="probe"),
              "reject":action("revise",source="(define bad 0)"),
              "expiry":dict(action("yield"),wait="verified")}
    commit = action("inspect",command="commit-product")
    probe = action("inspect",command="probe")
    submit = action("submit")
    message = dict(name="violet",to=["architect"],message=NOTE)
    proposed = action("inspect",command="commit-product",signal=message)
    left = [probe,dict(cases=[dict(proposed,observed=observed("left","probe","value=6\n"))]),submit]
    if case=="busy":
        left = [probe,action("signal",**message),commit,submit]
    return dict(architect=[dict(text=source)]+([review[case]] if case in review else []),
                left=left,tool=[commit,submit])


def run(root,case):
    with patch.object(control,"GOAL",GOAL), patch.object(signals,"HOLD",20):
        control.exercise(root,assembly="delegated",responses=lambda:responses(case),
                         workspaces=signals.Held,create=create,revisions=1+int(case=="revise"),
                         slots=1 if case=="busy" else 4)
    audit(root,case)


def audit(root,case):
    events = list(map(json.loads,(root/"events.jsonl").read_text().splitlines()))
    reviews = [e for e in events if e["kind"]=="model_request" and e["purpose"]=="consult"]
    require(len(reviews)==int(case not in ("busy","silent")),"Wrong number of reviews")
    leases = list(map(json.loads,(root/"leases.jsonl").read_text().splitlines()))
    require(not leases[-1]["busy"],"Outstanding lease")
    require(not any(e["role"]=="architect" and e["kind"]=="launched" for e in events),"Author ran a tool")
    if reviews:
        wire = json.loads((root/(reviews[0]["id"]+".json")).read_text())
        require(any(json.loads(item["content"]).get("unverified_message")==NOTE for item in wire[3:]),
                "Addressed progress missing")
        require("value=6" not in json.dumps(wire[3:]),"Private input disclosed")


if __name__=="__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder",type=Path)
    parser.add_argument("case",choices=CASES)
    args = parser.parse_args()
    run(args.folder.resolve(),args.case)
