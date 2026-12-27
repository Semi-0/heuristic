"""Five matched repairs with a simultaneous review, a blocking review or no invitation.

The same Lain program and transport as the delayed control, with live consultation
only on explicit opt-in. The solver receives no Python scheduling callback.
"""
import argparse
from functools import partial
import os
from pathlib import Path
import time

from author_context import LIMIT, goal, live, participants, q, require, save, worker
from overlap_review import program as overlap

ARMS=("during","wait","skip")
# Five distinct permutations. Every arm appears once or twice in each position.
ORDERS=(ARMS,("wait","skip","during"),("skip","during","wait"),
        ("wait","during","skip"),("during","skip","wait"))


def program(arm):
    require(arm in ARMS,"Unknown arm")
    return overlap("serial" if arm=="wait" else "concurrent",invite=arm!="skip")


def scripts(i,arm,answer):
    team=participants(i,"compact",answer)
    team["architect"][0]=dict(text=program(arm))
    return team


session=partial(q.solve,delay=0,participants=scripts,goal=goal,choice=worker.choice)


def control(path,arm):
    path.mkdir(mode=0o700)
    answer=dict(q.action("yield"),delay_ms=18000 if arm=="during" else 0)
    result=session(path,q.dry_meter(LIMIT),time.time()+300,2,arm,answer=answer)
    save(path/"result.json",result)
    print(result,flush=True)
    require(result["verified"] and result["grants"]==(4 if arm=="skip" else 5)
            and result["revisions"]==1,"Unexpected case 3 fallback")


if __name__=="__main__":
    os.umask(0o077)
    parser=argparse.ArgumentParser(description=__doc__)
    args=parser.add_mutually_exclusive_group(required=True)
    args.add_argument("--dry",type=Path)
    args.add_argument("--local-flash",type=Path,metavar="NEW_DIRECTORY")
    parser.add_argument("--arm",choices=ARMS)
    opts=parser.parse_args()
    require(bool(opts.dry)==bool(opts.arm),"Specify --arm for a scripted control only")
    worker.check()
    require(len(q.CASES)==len(worker.SIBLING)==len(ORDERS)==5,"Expected five repairs")
    if opts.dry:
        control(opts.dry.resolve(),opts.arm)
    else:
        live(opts.local_flash.resolve(),session,ORDERS.__getitem__)
