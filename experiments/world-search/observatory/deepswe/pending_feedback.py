"""One local planner consultation after a failed candidate, with a sibling tool pending.

Only named actions in temporary workspaces. No model command or benchmark data.
The delay applies only to delivery of the scripted sibling's redundant test output.
"""
import argparse
import os
from pathlib import Path
import time

from checkpoint_flash import LIMIT, goal as original, options, participants, q, require, save, worker
from provider_control import Supply, exercise, health

CASE = 2
ARM = "recovery"
# Seconds between launch and output for the first long tool in the archived SCC run.
DELAY = 722.11


def goal(i):
    return original(i).replace(
        "Left is idle and has no candidate.",
        "Left is independently collecting duplicate regression results and has no candidate. "
        "Its command can take about twelve minutes. It cannot change a patch.").replace(
        "The opening team consists of right alone.", "The opening team consists of left and right.")


def script(i, arm, answer):
    result = participants(i, arm, answer)
    result["architect"][0] = q.action("start", workers={"left":"rest", "right":options(i)["right"]})
    return result


def session(path, meter, deadline, *, answer=None):
    return q.solve(path, meter, deadline, CASE, ARM, delay=DELAY, answer=answer,
                   participants=script, goal=goal, choice=worker.choice,
                   agent=q.control.client("ddb",assembly=ARM))


if __name__ == "__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--dry",type=Path)
    mode.add_argument("--local-flash",type=Path)
    args = parser.parse_args()
    worker.check()
    root = (args.dry or args.local_flash).resolve()
    root.mkdir(mode=0o700)
    worker.own_log(root)
    if args.dry:
        path=root/ARM
        path.mkdir(mode=0o700)
        response=q.action("revise",source='(define plan (plan:team (data:vector "late")))')
        result=session(path,q.dry_meter(LIMIT),time.time()+180,answer=response)
        save(path/"result.json",result)
        require(result["verified"] and result["revisions"]==1,"Scripted review did not reach proof")
    else:
        save(root/"before.json",health())
        store=Supply.create(root/"supply",LIMIT.slots)
        try:
            result=exercise(root,store,ARM,session,limits=LIMIT)
        finally:
            save(root/"after.json",health())
    save(root/"terminal.json",result)
