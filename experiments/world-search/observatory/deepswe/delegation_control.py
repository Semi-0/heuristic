"""Real timed orders and archive reads with scripted turns and fixed local tools."""
import argparse
import os
from pathlib import Path
from threading import Timer
from unittest.mock import patch

import agenda_control as control
from journal_tree import History
from note_control import action, observed
from open_control import GOAL, Probes, create
from task_adapter import require

POLICY = """(define scout (delegation:job strategy:observations "measure" "left" 10000 "Find and share input"))
(define remember
  (network [known rows b]
    (or known ((plan:seen (data:record :source "left" :kind "trial" :exit 0)) rows b))))
(define review
  (network [expired known b]
    (data:get (data:record
      true (data:vector (delegation:job b "finish" "right" 60000 "Use the shared input"))
      false (data:vector (delegation:job b "recover" "tool" 60000 "Read a fresh copy"))) known)))
(define plan (plan:delegate (data:vector scout) false remember review))"""
NESTED = """(define finish-job (delegation:job strategy:observations "finish" "right" 60000 "Finish the measurement"))
(define keep-value (network [state rows b] state))
(define stop-here (network [expired state b] (data:vector)))
(define plan (plan:recall (data:vector "turn-1")
    (plan:delegate (data:vector finish-job) false keep-value stop-here)))"""
CASES = ("shared", "private", "nested")


def responses(case):
    commit = action("inspect", command="commit-product")
    probe = action("inspect" if case=="private" else "share", command="probe")
    page = action("inspect", output="turn-1", stream="memory", offset=0)
    submit = action("submit")
    finish = dict(cases=[dict(commit, observed=observed("left", "probe", "value=6\n"))])
    if case=="nested":
        return dict(architect=[dict(text=POLICY.replace("10000", "60000"))],
                    left=[probe, action("revise", source=NESTED)], right=[page, finish, submit])
    return dict(architect=[dict(text=POLICY)], left=[probe, dict(commit, wait="available")],
                right=[finish, submit], tool=[page, action("inspect", command="probe"), commit, submit])


def run(root, case):
    timers = []
    class Record(control.Record):
        def event(self, role, kind, **fields):
            uid = super().event(role, kind, **fields)
            if role=="left" and kind=="model_request" and not timers and case!="nested":
                timers.append(Timer(24, (self.path/"available").touch))
                timers[-1].start()
            return uid
    try:
        with patch.object(control, "GOAL", GOAL), patch.object(control, "Record", Record):
            control.exercise(root, assembly="delegated", responses=lambda:responses(case),
                             workspaces=Probes, create=create, revisions=1+int(case=="nested"))
    finally:
        for timer in timers:
            timer.cancel()
            timer.join()
    audit(root, case)


def audit(root, case):
    history = History(root)
    roles = {node.role:key for key,node in history.walk()}
    events = list(history.events.values())
    require(len(history.nodes)==4 and history.nodes[roles["architect"]].parent=="goal"
            and history.nodes[roles["left"]].parent==roles["architect"], "Unexpected delegation")
    worker = "tool" if case=="private" else "right"
    parent = "left" if case=="nested" else "architect"
    require(history.nodes[roles[worker]].parent==roles[parent], "Missing dispatch parent")
    require("value=6" in history.recall(roles["left"], "turn-1"), "Missing measurement")
    pages = [e for e in events if e["kind"]=="page"]
    if case=="private":
        require([e["available"] for e in pages]==[False], "Escaped a private journal")
        try:
            history.recall(roles[worker], "turn-1")
        except KeyError:
            pass
        else:
            raise ValueError("Leaked a sibling observation")
    else:
        require("value=6" in history.recall(roles[worker], "turn-1"), "Missing handoff")
        if case=="nested":
            require([e["available"] for e in pages]==[True]
                    and "value=6" in history.recall(roles[worker], pages[0]["ref"]), "Missing page")
    require([e["role"] for e in events if e["kind"]=="launched"]==
            (["left","tool","tool"] if case=="private" else ["left","right"]), "Unexpected tool")
    if case!="nested":
        cancelled = [lease for e in events if e["kind"]=="order" for lease in e["decision"]["cancel"]]
        retired = [e["lease"] for e in events if e["kind"]=="retired"]
        require(len(cancelled)==1 and cancelled==retired and cancelled[0][1]=="left",
                "Unsettled overdue work")
    require(sum(len(n.events) for _,n in history.walk())==len(events), "Unindexed history")
    print(case, len(events), "events", len(history.memory.entries), "archived entries",
          [(n.role,n.job) for _,n in history.walk()])


if __name__=="__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("case", choices=CASES)
    parser.add_argument("--audit", action="store_true")
    args = parser.parse_args()
    (audit if args.audit else run)(args.folder.resolve(), args.case)
