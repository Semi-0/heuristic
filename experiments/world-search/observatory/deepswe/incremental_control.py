"""Same clients and scripts with three locations for one file. No model or shell tools."""
import argparse
import json
import os
from pathlib import Path
from unittest.mock import patch

import agenda_control as control
from agenda_control import git, repository
from choice_control import Files

GOAL = """The input is in one workspace. Probe locally and share the exit code.
A missing file returns 1. A successful probe returns 0. Only its owner
can commit the product of value and unit in result.txt and submit it."""
OPEN = """;; To change course use revise with (define plan (plan:race "A" "B" (plan:team (data:vector "C")))). Use actual workers. A and B share probes, first exit 0 wins, C takes two misses.
;; left test local input, then use revise to change the team if missing.
(define plan (plan:team (data:vector "left")))"""
RACE = """;; tool and late share one probe each. On two misses try right.
;; Winner may use (define plan (plan:reuse "tool" "late")) to stay assigned.
(define plan (plan:race "tool" "late" (plan:team (data:vector "right"))))"""
REUSE = """;; Continue the selected branch. Commit the product and submit it.
(define plan (plan:reuse "tool" "late"))"""


class Probes(Files):
    def release(self,role):
        # Like Workspaces.release, drain a withdrawn tool before releasing
        # the workspace. Its result has no ticket to resume or publish.
        if role in self.jobs:
            self.emit(role,"release-requested",busy=True)
            code,_,_=self.jobs.pop(role)
            self.emit(role,"arrived",exit=code)
        super().release(role)


def responses(*,hold=False):
    def action(name,**args):
        return dict(text=json.dumps(dict(action=name,**args)))

    probe=action("share",command="probe")
    delivery=[action("inspect",command="commit-product"),action("submit")]
    entrant=[probe,action("revise",source=REUSE),*delivery]
    return dict(architect=[dict(text=OPEN)],left=[probe,action("revise",source=RACE)],
                tool=[dict(probe,wait="verified")] if hold else entrant,
                late=entrant,right=[probe,*delivery])


def run(path,location,*,hold=False):
    if hold and location!="late":
        raise ValueError("Held control puts the input at late")
    def create(folder):
        repository(folder)
        (folder/"inputs").mkdir()
        (folder/"inputs"/location).write_bytes((folder/"value").read_bytes())
        git(folder,"add","inputs")
        git(folder,"commit","-qm","probe location")
        return git(folder,"rev-parse","HEAD").decode().strip()

    with patch.object(control,"GOAL",GOAL):
        control.exercise(path,assembly="incremental",responses=lambda:responses(hold=hold),workspaces=Probes,
                         create=create,revisions=2 if location=="right" else 3)


if __name__=="__main__":
    os.umask(0o077)
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder",type=Path)
    parser.add_argument("location",choices=["tool","late","right"])
    parser.add_argument("--hold",action="store_true",help="Hold tool response until verification")
    args=parser.parse_args()
    run(args.folder.resolve(),args.location,hold=args.hold)
