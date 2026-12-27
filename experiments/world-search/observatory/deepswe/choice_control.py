"""Replay one audited architect response on fresh offline repositories.

Only the ordinary isolated Lain evaluator sees the proposal as code.
The workers are scripted. No model access, correction turn or general shell.
"""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
from unittest.mock import patch

import agenda_control as control
from agenda_control import Local, git, repository
from audit_choice import audit
from author_choice import GOAL, ROLES
from task_adapter import Unverified, require


class Rejected(Exception):
    pass


class OneAuthor(control.Record):
    def event(self,role,kind,**fields):
        uid=super().event(role,kind,**fields)
        if kind=="order":
            decision=fields["decision"]
            if decision["status"]=="invalid":
                raise Rejected("Invalid proposal")
            if self.requests and any(x["role"]=="architect" for x in decision.get("issued",[])):
                raise Rejected("Second author grant")
        return uid


def responses(source,location):
    def action(name,**args):
        return dict(text=json.dumps(dict(action=name,**args)))
    return {"architect":[dict(text=source)],**{
        role:[action("share",command="probe")] + (
            [action("inspect",command="commit-product"),action("submit")]
            if role==location else [action("leave")])
        for role in ROLES}}


class Files(Local):
    def launch(self,role,command):
        require(role in ROLES and role not in self.jobs,"Unexpected probe")
        path=self.ids[role]
        data=path/"inputs"/role
        self.emit(role,"launched")
        if command=="probe":
            try:
                self.jobs[role]=(0,b"value="+data.read_bytes(),b"")
            except FileNotFoundError:
                self.jobs[role]=(1,b"",b"Missing input")
        elif command=="commit-product":
            product=int(data.read_text())*int((path/"unit").read_text())
            (path/"result.txt").write_text(f"{product}\n")
            git(path,"add","result.txt")
            git(path,"commit","-qm","product")
            self.jobs[role]=(0,b"committed="+str(product).encode(),b"")
        else:
            raise ValueError("Unknown fixed operation")


def evaluate(path,location,source):
    require(location in ("tool","late") and source.strip(),"Missing trial input")
    def create(folder):
        repository(folder)
        (folder/"inputs").mkdir()
        (folder/"inputs"/location).write_bytes((folder/"value").read_bytes())
        git(folder,"add","inputs")
        git(folder,"commit","-qm","probe location")
        return git(folder,"rev-parse","HEAD").decode().strip()

    with patch.object(control,"GOAL",GOAL), patch.object(control,"Record",OneAuthor):
        try:
            control.exercise(path,assembly="experiment",responses=lambda:responses(source,location),
                             workspaces=Files,create=create,revisions=1)
        except (Rejected,Unverified) as error:
            (path/"failed.json").write_text(json.dumps(dict(reason=type(error).__name__)))
            raise


def replay(root,path,location):
    record=audit(root)["outcome"]
    require(record["complete"],"No complete answer")
    source=(root/"ddb/response.lain").read_bytes()
    require(sha256(source).hexdigest()==record["sha256"],"Program changed")
    evaluate(path,location,source.decode())


if __name__=="__main__":
    os.umask(0o077)
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("record",type=Path)
    parser.add_argument("folder",type=Path)
    parser.add_argument("location",choices=["tool","late"])
    args=parser.parse_args()
    replay(args.record.resolve(),args.folder.resolve(),args.location)
