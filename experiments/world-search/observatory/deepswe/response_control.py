"""Private, scripted choices after a transport or validation failure."""
import argparse
import os
from pathlib import Path
from unittest.mock import patch

import agenda_control as control
from alongside_control import BAD
from note_control import action, observed
from open_control import DIRECT, GOAL, Probes, create, reject

CASES = {"plain":"Plain commands", "wrapped":"Complete tool tags",
         "stay":"Repair the response", "handoff":"Change worker",
         "cut":"Cut off before admission", "revise":"Rejected plan", "syntax":"JSON error"}
BROKEN = "Unexpected or unclosed tool tag. Nothing ran. Send a single JSON object without tags."
MALFORMED = "Invalid JSON at line 1, column 2. Nothing ran. Send one complete object."


def envelope(reply):
    return dict(text="\n\n<tool_call>\n"+reply["text"]+"\n</tool_call>")


def transfer(kind):
    return f"""(define missed (plan:seen (data:record :kind "{kind}" :source "left")))
(define plan (plan:select
  (plan:when missed (plan:always (data:vector "right")) (plan:always (data:vector "left")))))"""


def script(case):
    commit = action("inspect",command="commit-product")
    submit = action("submit")
    if case in ("plain","wrapped"):
        opening = action("start",workers={"left":"commit-product"})
        send = envelope if case=="wrapped" else lambda x:x
        return dict(architect=[send(opening)],left=[send(submit)])
    # In each case only a private diagnostic or the author's rule on
    # the public event can move the script beyond the failed action.
    invalid = dict(text="<tool_call>\n"+action("inspect",command="probe")["text"])
    if case in ("stay","syntax"):
        failure = invalid if case=="stay" else dict(text="{")
        error = BROKEN if case=="stay" else MALFORMED
        repair = dict(cases=[dict(envelope(commit), observed=dict(worker="left",error=error))])
        return dict(architect=[dict(text=DIRECT)],left=[failure,repair,submit])
    kind,failure = {"handoff":("invalid-action",invalid),
                    "cut":("cut-action",dict(envelope(commit),truncated=True)),
                    "revise":("rejected-plan",action("revise",source=BAD))}[case]
    checked = dict(cases=[dict(submit,observed=observed("right","commit-product","committed=42"))])
    return dict(architect=[dict(text=transfer(kind))],left=[failure],right=[commit,checked])


def run(folder,case):
    with patch.object(control,"GOAL",GOAL), patch.object(control.task_adapter,"rejected",reject):
        control.exercise(folder,assembly=None,responses=lambda:script(case),workspaces=Probes,
                         create=create,revisions=int(case not in ("plain","wrapped")))


if __name__=="__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder",type=Path)
    parser.add_argument("case",choices=CASES)
    args = parser.parse_args()
    run(args.folder.resolve(),args.case)
