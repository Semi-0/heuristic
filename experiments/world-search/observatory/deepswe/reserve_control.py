"""Control probe order while the normal portfolio owns all grants and proof.

Both entrants have isolated checkouts and identical actions. The stale
input produces a real committed patch, rejected by the fixture verifier.
"""
import argparse
import json
import os
from pathlib import Path
from unittest.mock import patch

import agenda_control as control
from agenda_control import git, repository
from incremental_control import Probes

PROGRAM = """;; left and right share a probe for their cached inputs.
;; The selected worker commits and submits. Tool has an independent copy.
(define plan (plan:reserve "left" "right" (plan:team (data:vector "tool"))))"""
GOAL = """The caches may be missing or stale. Commit the product of the input
and the unit in result.txt. Probe once and share success on finding the
file. Use the independent verifier to decide whether the product is right."""
MODES=("current","stale","duplicate","missing")


def scripts(first):
    def action(name,**args):
        return dict(text=json.dumps(dict(action=name,**args)))
    def series(role):
        probe=action("share",command="probe")
        if role!=first:
            probe["wait"]="first-shared"
        return [probe,dict(action("inspect",command="commit-product"),wait="both-shared"),
                action("submit")]
    return dict(architect=[dict(text=PROGRAM)],left=series("left"),right=series("right"),
                tool=[action("inspect",command="commit-product"),action("submit")])


class Barrier(control.Record):
    """Make observations deterministic without choosing who gets a turn."""
    def event(self,role,kind,**fields):
        key=super().event(role,kind,**fields)
        if kind=="output" and role in ("left","right"):
            seen=getattr(self,"seen",set())
            seen.add(role)
            self.seen=seen
            (self.path/("both-shared" if len(seen)==2 else "first-shared")).touch()
        return key


def reject(solve,role,candidate,readers):
    solve.remember(candidate.digest,"refutation","candidate",
                   "Public product check failed for patch "+candidate.digest,readers)


def run(folder,first,mode):
    second="right" if first=="left" else "left"
    def create(path):
        repository(path)
        root=path/"inputs"
        root.mkdir()
        (root/first).write_text("6\n" if mode=="current" else "5\n")
        if mode!="missing":
            (root/second).write_text("5\n" if mode=="duplicate" else "6\n")
        (root/"tool").write_text("6\n")
        git(path,"add","inputs")
        git(path,"commit","-qm","cached inputs")
        return git(path,"rev-parse","HEAD").decode().strip()

    with patch.object(control,"GOAL",GOAL), patch.object(control,"Record",Barrier), \
         patch.object(control.task_adapter,"rejected",reject):
        control.exercise(folder,assembly="reserve",responses=lambda:scripts(first),
                         workspaces=Probes,create=create,revisions=1)


if __name__=="__main__":
    os.umask(0o077)
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder",type=Path)
    parser.add_argument("first",choices=["left","right"])
    parser.add_argument("mode",choices=MODES)
    args=parser.parse_args()
    run(args.folder.resolve(),args.first,args.mode)
