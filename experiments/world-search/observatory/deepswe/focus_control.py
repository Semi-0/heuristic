"""Offline replacement at full capacity through the OpenSession endpoint."""
import argparse
import json
import os
from pathlib import Path
from threading import Timer
from unittest.mock import patch

import agenda_control as control
from open_control import GOAL, Probes, create, reject

CASES = ("switch", "keep", "again", "independent", "recover")
DELAY = 6
WAKE_MS = 1500


def slots(case):
    return 2 if case in ("independent", "recover") else 1


def program(case):
    if case == "again":
        return f"""(define expired (plan:seen (data:record :source "session" :kind "timer")))
(define released (plan:seen (data:record :source "left" :kind "retired")))
(define use-left (plan:always (data:vector "left")))
(define pause-left (plan:when expired (plan:always (data:vector)) use-left))
(define plan (plan:after {WAKE_MS} (plan:focus (plan:when released use-left pause-left))))"""
    if case == "recover":
        return """(define failed (plan:seen (data:record :source "right" :kind "refutation")))
(define duplicate (plan:seen (data:record :source "tool" :kind "pruned")))
(define initial-team (plan:always (data:vector "left" "right")))
(define inspect-peers (plan:always (data:vector "tool" "late")))
(define choose (plan:when failed inspect-peers initial-team))
(define plan (plan:focus (plan:when duplicate (plan:always (data:vector "late")) choose)))"""
    paired = case == "independent"
    first = '"left" "right"' if paired else '"left"'
    next_team = '"right" "tool"' if paired else '"right"'
    kind = "select" if case == "keep" else "focus"
    rank = ('(plan:when (plan:seen (data:record :source "tool" :kind "refutation")) '
            '(plan:always (data:vector "right")) rank-team)') if paired else "rank-team"
    return f"""(define expired (plan:seen (data:record :source "session" :kind "timer")))
(define initial-team (plan:always (data:vector {first})))
(define later-team (plan:always (data:vector {next_team})))
(define rank-team (plan:when expired later-team initial-team))
(define plan (plan:after {WAKE_MS} (plan:{kind} {rank})))"""


def script(case):
    def action(kind, **fields):
        return dict(text=json.dumps(dict(action=kind, **fields)))

    def solve(wait=None):
        call = action("inspect", command="commit-product")
        if wait:
            call["wait"] = wait
        return [call, action("submit")]

    stale = dict(action("signal", name="obsolete"), wait="left-return")
    if case == "again":
        return dict(architect=[dict(text=program(case))], left=[stale,*solve()])
    replies = dict(architect=[dict(text=program(case))], left=[stale], right=solve())
    if case == "independent":
        replies["right"] = solve("refused")
        replies["tool"] = solve()
    if case == "recover":
        replies["tool"] = solve("late-started")
        replies["late"] = solve("pruned")
    return replies


def run(folder, case):
    timers = []

    class Record(control.Record):
        def event(self, role, kind, **fields):
            uid = super().event(role, kind, **fields)
            if role == "left" and kind == "model_request":
                timer = Timer(30 if case == "recover" else DELAY, (self.path/"left-return").touch)
                timers.append(timer)
                timer.start()
            if case == "recover" and role == "tool" and kind == "context":
                (self.path/"left-return").touch()
            if kind == "backjump":
                (self.path/"refused").touch()
            if kind == "pruned":
                (self.path/"pruned").touch()
            return uid

    stale = {"independent": ("tool",), "recover": ("right", "tool")}.get(case, ())
    try:
        with patch.object(control, "Record", Record), patch.object(control, "GOAL", GOAL), \
                patch.object(control.task_adapter, "rejected", reject):
            control.exercise(folder, assembly="open", responses=lambda:script(case), revisions=1,
                             workspaces=Probes, slots=slots(case), create=lambda repo:create(repo, stale))
    finally:
        for timer in timers:
            timer.cancel()
            timer.join()


if __name__ == "__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("case", choices=CASES)
    args = parser.parse_args()
    run(args.folder.resolve(), args.case)
