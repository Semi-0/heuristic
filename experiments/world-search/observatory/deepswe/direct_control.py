"""Direct opening or full source on the same endpoint. Only fixed local fixture tools."""
import argparse
import json
import os
from pathlib import Path
import queue
import time
from unittest.mock import patch

import agenda_control as control
from open_control import DIRECT, GOAL, REVISED, Probes, create, reject

CASES = {"source":"Lain plan first", "single":"One direct command",
         "two":"Two commands", "four":"Four commands",
         "recover":"Direct work, rejection and revision", "correct":"Truncated opening and correction"}
WORK = {"single":["left"], "two":["left","right"], "four":["left","right","tool","late"],
        "recover":["left"], "correct":["tool"]}
NOTES = {"four":{"late":"Check the product before submission. Δ","right":"Investigate the unit."},
         "recover":{"left":"My hypothesis is that 35 is correct."}}


def reply(action, **fields):
    return dict(text=json.dumps(dict(action=action,**fields)))


def script(case, *, assignments=False):
    submit = reply("submit")
    edit = reply("inspect",command="commit-product")
    if case=="source":
        return dict(architect=[dict(text=DIRECT)],left=[edit,submit])
    names = WORK[case]
    notes = NOTES[case] if assignments else {}
    opening = reply("start",workers={r:"commit-product" if r==names[-1] else "probe" for r in names},
                    **({"notes":notes} if notes else {}))
    if assignments:
        # The scripted transport can only respond when the actual prompt
        # includes exactly this result and this worker's own instruction.
        worker = names[-1]
        result = "35" if case=="recover" else "42"
        seen = dict(worker=worker,command="commit-product",exit=0,stderr="",stdout="committed="+result,
                    unverified_assignment=notes[worker])
        submit = dict(cases=[dict(submit,observed=seen)])
    if case=="recover":
        return dict(architect=[opening],left=[submit,reply("revise",source=REVISED)],right=[edit,reply("submit")])
    first = [opening]
    if case=="correct":
        first.insert(0,dict(reply("start",workers={"left":"probe","right":"probe"}), truncated=True))
    return {"architect":first, names[-1]:[submit]}


class Delayed(Probes):
    """Expose the committed result before the other already launched tool receipts."""
    def launch(self,role,command):
        super().launch(role,command)
        if command=="commit-product":
            self.fast = role
            self.release_at = time.monotonic()+15

    def receive(self,timeout):
        if self.fast in self.jobs:
            result = self.jobs.pop(self.fast)
            self.emit(self.fast,"arrived",exit=result[0])
            return self.fast,result
        if time.monotonic()<self.release_at:
            time.sleep(min(timeout,.01))
            raise queue.Empty
        return super().receive(timeout)


def run(folder,case, *, assignments=False):
    if assignments and case not in NOTES:
        raise ValueError("No assignment fixture for this case")
    stale = ("left",) if case=="recover" else ()
    with patch.object(control,"GOAL",GOAL), patch.object(control.task_adapter,"rejected",reject):
        control.exercise(folder,assembly=None,responses=lambda:script(case,assignments=assignments),
                         workspaces=Delayed if case in ("two","four") else Probes,
                         create=lambda target:create(target,stale),revisions=int(case in ("source","recover")))


if __name__=="__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder",type=Path)
    parser.add_argument("case",choices=CASES)
    parser.add_argument("--assignments",action="store_true",help="Require private instructions in four or recover")
    args = parser.parse_args()
    run(args.folder.resolve(),args.case,assignments=args.assignments)
