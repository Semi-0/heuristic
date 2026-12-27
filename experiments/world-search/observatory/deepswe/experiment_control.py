"""Replay identical agent programs on two disposable repositories.

Only the location of one input changes. The model scripts for both roles
are identical. No live model, arbitrary shell, container or official task.
"""
import argparse
import json
import os
from pathlib import Path

from agenda_control import HERE, Local, exercise, git, repository
from check_grader import require


def responses():
    def action(name, **args):
        return dict(text=json.dumps(dict(action=name,**args)))

    def propose(filename):
        return action("revise",source=(HERE/filename).read_text())

    probes = [action("share",command="probe"), propose("experiment_repair.lain"),
              action("inspect",command="commit-estimate"),action("submit"),action("submit")]
    return {"architect":[dict(text=(HERE/"experiment_open.lain").read_text())],
            "left":probes,"right":probes,
            "tool":[action("share",command="measure-unit"),propose("experiment_reuse.lain"),
                    action("inspect",command="commit-product"),action("submit")],
            "late":[dict(action("leave"),wait="verified")]}


class Probes(Local):
    def launch(self,role,command):
        path=self.ids[role]
        require(role not in self.jobs,"Busy probe")
        if command=="probe" and role in ("left","right"):
            self.emit(role,"launched")
            try:
                data=(path/"inputs"/role).read_bytes()
                self.jobs[role]=(0,b"value="+data,b"")
            except FileNotFoundError:
                self.jobs[role]=(1,b"",b"Missing input")
        elif role=="tool" and command=="measure-unit":
            self.emit(role,"launched")
            self.jobs[role]=(0,b"unit="+(path/"unit").read_bytes(),b"")
        elif command=="commit-estimate" and role in ("left","right"):
            self.emit(role,"launched")
            (path/"result.txt").write_text("41\n")
            git(path,"add","result.txt")
            git(path,"commit","-qm",command)
            self.jobs[role]=(0,b"committed=41",b"")
        else:
            super().launch(role,command)


def run(path,location):
    def create(folder):
        repository(folder)
        (folder/"inputs").mkdir()
        (folder/"inputs"/location).write_bytes((folder/"value").read_bytes())
        git(folder,"add","inputs")
        git(folder,"commit","-qm","probe location")
        return git(folder,"rev-parse","HEAD").decode().strip()

    exercise(path, assembly="experiment", responses=responses, workspaces=Probes,
             create=create, revisions=3)


if __name__=="__main__":
    os.umask(0o077)
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("location",choices=["left","right"])
    args=parser.parse_args()
    run(args.folder.resolve(),args.location)
