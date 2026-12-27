"""Exercise the same Lain decision cursor with fixed observations. No tools or model calls."""
from contextlib import contextmanager
import json
import os
from pathlib import Path
import sys

from task_adapter import BridgeSessions, Journal, OBS, HERE, SolveSession, require
from metered_bridge import session


def library():
    return "\n".join(p.read_text() for p in (OBS/"workspaces.lain",OBS/"workspace_checks.lain",
                                              HERE/"promotion.lain"))


def observations(roles,done=(),running=(),passed=None):
    board = dict(roster=dict(authors=roles,goals=["submission"]*len(roles),ready=[],
                             running=list(running),repair=[],done=list(done),withdrawn=[]))
    if passed is not None:
        require(type(passed) is bool,"Expected an exact check result")
        board["passed"] = int(passed)
    return board


@contextmanager
def cursor(log,roles,address,*,guard=lambda:None):
    with session(BridgeSessions,log,address,4) as channel:
        def send(op,**fields):
            require(op in ("seek","solve","propose","cancel"),"Unexpected operation")
            guard()
            return channel(op,**fields)
        state = send("seek",runner="portfolio",capacity=4,reserve=0)
        log.event("goal","opening",timing=state["opening"])
        solve = SolveSession(send,log.path,log.event,roles,1,"")
        policy = solve.policy(library())
        yield policy
        require(policy.finished and not solve.pending and not solve.active,"Incomplete policy")
        send("cancel")


def exercise(path):
    path.mkdir(mode=0o700)
    roles = ["left","right","tool","late"]
    with cursor(Journal(path),roles,("127.0.0.1",1)) as policy:
        def step(expected,done=(),running=(),passed=None):
            plan = policy.sample(observations(roles,done,running,passed))
            print(json.dumps(plan),flush=True)
            require(plan==expected,"Unexpected proposal")
        step(dict(effect="split",primary=4,units=1,roles=roles))
        step(dict(effect="await"),["other"],roles)
        step(dict(effect="check",id="left",primary=1,units=4),["left","right"])
        # Keep the refused candidate visible. The cursor must skip it.
        step(dict(effect="check",id="right",primary=1,units=4),["left","right"],[],False)
        step(dict(effect="retain",id="right",units=4,release=["left","tool","late"]),
             ["left","right"],[],True)
        step(dict(effect="promote",id="right"),["left","right"])
    print("sealed")


if __name__=="__main__":
    os.umask(0o077)
    exercise(Path(sys.argv[1]).resolve())
