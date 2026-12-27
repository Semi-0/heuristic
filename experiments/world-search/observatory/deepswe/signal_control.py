"""Private, scripted exercise of optional worker signals. No provider or grader."""
import argparse
import os
import time
from pathlib import Path
from unittest.mock import patch

import agenda_control as control
import alongside_control as tools
from note_control import action, observed, NOTE
from open_control import DIRECT, GOAL, ROUTE, Probes, create, reject

CASES = {"after":"Report after command", "during":"Report with command",
         "other":"Note to another reader", "ignore":"Keep one worker",
         "revise":"Command, signal and revision", "recover":"Recover on independent branch"}
HOLD = 12.0
HANDOFF = '(define plan (plan:team (data:vector "tool")))'
RECOVER = """(define ready (plan:seen (data:record :kind "signal-violet" :source "left")))
(define failed (plan:seen (data:record :kind "refutation" :source "tool")))
(define first (plan:always (data:vector "left")))
(define other (plan:always (data:vector "tool")))
(define plan (plan:select (plan:when failed first (plan:when ready other first))))"""


class Held(tools.Deferred):
    """Make only the second command on Left take time to reach its consumer."""
    def launch(self,role,command):
        Probes.launch(self,role,command)
        if role=="left":
            self.visible_at = time.monotonic() + (HOLD if command=="commit-product" else 0)


def script(case):
    source = {"ignore":DIRECT,"revise":DIRECT,"recover":RECOVER}.get(case,ROUTE)
    probe = action("inspect",command="probe")
    commit = action("inspect",command="commit-product")
    submit = action("submit")
    signal = dict(name="violet",to=["right" if case=="other" else "tool"],message=NOTE)
    proposed = action("inspect",command="commit-product",signal=signal)
    if case=="revise":
        proposed = action("inspect+revise",command="commit-product",source=HANDOFF,signal=signal)
    # No report until the sender actually receives the private input.
    left = [probe,dict(cases=[dict(commit if case=="after" else proposed,
                                  observed=observed("left","probe","value=6\n"))])]
    if case=="after":
        left.append(dict(cases=[dict(action("signal",**signal),
                                     observed=observed("left","commit-product","committed=42"))]))
    if case in ("ignore","recover"):
        left.append(submit)
    # The same choices apply to every recipient. A missing note costs one probe.
    read = dict(cases=[
        dict(submit,observed=observed("tool","commit-product","committed="+str(result)))
        for result in (42,35)] + [
        dict(commit,observed=observed("tool","probe","value=6\n")),
        dict(commit,observed=dict(worker="left",label="violet",unverified_message=NOTE)),
        probe])
    return dict(architect=[dict(text=source)],left=left,tool=[read]*3)


def run(folder,case):
    with patch.object(control,"GOAL",GOAL), patch.object(control.task_adapter,"rejected",reject):
        control.exercise(folder,assembly=None,responses=lambda:script(case),workspaces=Held,
                         create=lambda p:create(p,("tool",) if case=="recover" else ()),
                         revisions=1+int(case=="revise"))


if __name__=="__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder",type=Path)
    parser.add_argument("case",choices=CASES)
    args = parser.parse_args()
    run(args.folder.resolve(),args.case)
