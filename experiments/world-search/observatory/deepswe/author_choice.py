"""One opt-in local planner call. No tools, generated code execution or benchmark.

The planner sees the installed experiment contract and a virtual 24-turn
board. Only its first request uses inference. All later evaluation is offline.
"""
import argparse
from dataclasses import replace
import os
from pathlib import Path
import time
from types import SimpleNamespace
from unittest.mock import patch

from provider_control import LIMITS, Supply, exercise, health, require, save
from effect_port import ObservationWindow
from metered_bridge import session
from pilot import client
from task_adapter import BridgeSessions, Journal, SolveSession, portfolio_source


BUDGET = replace(LIMITS,calls=1)
TURNS = 24
ROLES = ["left","right","tool","late"]
GOAL = """Arrange the work for a small repository repair. Exactly one of the workers named tool
and late has a readable local copy of the input. Its location varies between repositories.
The workers named left and right have no copy. Each worker's first turn shares a local
probe. Exit 0 means that worker found the input. Exit 1 means missing. A worker that
found it can commit the fix and submit it on subsequent turns. A worker with no input
can only leave on a subsequent turn. The objective is a verified fix with minimal delay
and wasted turns. Decide your own team size and allocation policy. The board represents
24 turns including your planning call, with at most four concurrent workers."""


def planner(root,meter,deadline):
    agent=client("ddb",assembly="experiment")
    log=Journal(root)
    def traced(folder,*,environment):
        env=portfolio_source.bind(environment,agent.assembly)
        return BridgeSessions(folder,environment=dict(env,OBS_VIEW_TRACE=str(root/"replay")))

    with session(traced,log,meter.address,BUDGET.slots) as send:
        opened=send("seek",runner="portfolio",capacity=BUDGET.slots,reserve=0)
        log.event("goal","opening",timing=opened["opening"],virtual_turns=TURNS,
                  provider_calls=BUDGET.calls,deadline=deadline)
        port=SolveSession(send,root,log.event,["architect",*ROLES],TURNS,agent.initial,
                          agent.library,counted=True)
        window=ObservationWindow()
        board={"roster":dict(authors=ROLES,goals=["candidate"]*len(ROLES),done=[],repair=[]),
               "refutations":0,"tokens-free":TURNS*BUDGET.context,"tokens-held":0,
               "tokens-spent":0,"calls-free":TURNS,**window.snapshot()}
        start=time.monotonic_ns()
        decision=port.order(["architect"],board)
        require(list(port.pending)==["architect"],"Unexpected initial grant")
        board.update(experiment=window.feedback(decision,start),
                     allocation=dict(capacity=BUDGET.slots,busy_before=0,running_before=[],
                                     draining_before=0,issued=["architect"],idle_after=decision["idle"]))
        uid=log.event("architect","model_request",lease=port.pending["architect"],
                      purpose="author",deadline=int(deadline*1000))
        projection=port.start_author("architect",uid,int(deadline*1000),board=board,
                                     contract=agent.author,goal=GOAL,subject="candidate",
                                     limit=BUDGET.context)
        require(projection["status"]=="ready","No measured turn")
        while time.time()<deadline:
            ready=port.poll()["ready"]
            if not ready:
                time.sleep(.1)
                continue
            receipt,=ready
            require(receipt["status"]=="accepted" and receipt["id"]==uid and
                    not receipt.get("author"),"Missing planner receipt")
            answer=receipt["result"]
            text=answer["text"]
            log.event("architect","model_reply",request=uid,truncated=answer["truncated?"],
                      finish=answer["finish-reason"],usage=answer["usage"],text=text)
            require(send("cancel").get("cancelled"),"Planner scope stayed open")
            result=dict(request=uid,finish=answer["finish-reason"],characters=len(text),
                        complete=bool(text.strip()) and not answer["truncated?"])
            if result["complete"]:
                (root/"response.lain").write_text(text)
            return result
        raise TimeoutError("Missing author reply")


def dry(root):
    from agenda_control import offline
    from swe import bridge_session
    root.mkdir(mode=0o700)
    save(root/"replies.json",dict(architect=[dict(text="offline smoke test")]))
    with patch.object(bridge_session,"bridge",offline):
        result=planner(root,SimpleNamespace(address=("127.0.0.1",1)),time.time()+7200)
    require(result["complete"] and (root/"response.lain").read_text()=="offline smoke test",
            "Wrong diagnostic receipt")
    print("Scripted grant, model receipt and closure verified")


def live(root):
    require(not any(os.environ.get(key) for key in ("OBS_INFERENCE_PORT","OBS_FIXTURE_PORT")),
            "Do not mix provider routes")
    root.mkdir(mode=0o700)
    save(root/"before.json",health())
    store=Supply.create(root/"supply",BUDGET.slots)
    try:
        result=exercise(root,store,"ddb",planner,limits=BUDGET)
    finally:
        save(root/"after.json",health())
    if not result["complete"]:
        raise SystemExit("No complete program. No retry.")


if __name__=="__main__":
    os.umask(0o077)
    parser=argparse.ArgumentParser(description=__doc__)
    mode=parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--dry",type=Path)
    mode.add_argument("--local-author",type=Path)
    args=parser.parse_args()
    if args.dry:
        dry(args.dry.resolve())
    else:
        live(args.local_author.resolve())
