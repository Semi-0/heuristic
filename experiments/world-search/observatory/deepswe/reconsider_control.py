"""Two scripted OpenSession paths. No inference, network or external task."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import time

from audit_worker import History, ledger, load, patch_bytes, regression_notice
from command_control import goal, q, require, save, worker

ARMS = ("event","deadline")


def program(arm):
    require(arm in ARMS,"Unknown trigger")
    source = Path(__file__).with_name("reconsider.lain").read_text()
    return source if arm=="event" else source.replace("plan:delegate-on refuted","plan:delegate")


def script(i,arm,answer):
    # Right and Tool receive the opening grants together. Tool's one reply
    # waits until a replacement has started. Late only acts on the exact
    # message delivered by the session, without access to any other state.
    failed = sha256(patch_bytes(q.CASES[i][2][0][0])).hexdigest()
    good = q.action("inspect+submit",command="blue")
    return dict(architect=[dict(text=program(arm))],
                right=[q.action("inspect+submit",command="amber"),q.action("leave")],
                tool=[dict(q.action("leave"),wait="late-started")],
                late=[dict(cases=[dict(good,observed=regression_notice(failed,"right"))])])


def dry(path,arm):
    path.mkdir(mode=0o700)
    result = q.solve(path,q.dry_meter(worker.LIMIT),time.time()+180,0,arm,delay=0,
                     participants=script,goal=goal,choice=worker.choice,transport="agenda_transport.clj")
    save(path/"result.json",result)
    print(result,flush=True)
    require(result["verified"],"Unverified control")


if __name__=="__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder",type=Path)
    parser.add_argument("arm",choices=ARMS)
    opts = parser.parse_args()
    dry(opts.folder.resolve(),opts.arm)
